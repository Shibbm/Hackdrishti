"""Syncs live scraped hackathons into MongoDB and serves them with fresh status."""
import logging
import re
import threading
from datetime import timedelta
 
from pymongo import UpdateOne
 
from config import settings
from database import get_db, utcnow
from services.hackathon_fetcher import compute_status, fetch_all_live_hackathons
 
log = logging.getLogger("hackdrishti.store")
_lock = threading.Lock()
 
 
def refresh_hackathons(trigger: str = "manual") -> dict:
    """
    Scrapes all sources and syncs MongoDB:
      - upserts every live hackathon
      - for sources that succeeded, removes hackathons they no longer list
      - for sources that failed, keeps their last REAL data (still filtered by deadline on read)
    Only one refresh runs at a time.
    """
    with _lock:
        db = get_db()
        started = utcnow()
        result = fetch_all_live_hackathons()
        items, report = result["hackathons"], result["report"]
        if items:
            db.hackathons.bulk_write([
                UpdateOne(
                    {"source": h["source"], "externalId": h["externalId"]},
                    {"$set": {**h, "lastSeenAt": started, "updatedAt": started}, "$setOnInsert": {"createdAt": started}},
                    upsert=True,
                ) for h in items
            ], ordered=False)
        ok_sources = [s for s, r in report.items() if r["ok"]]
        if ok_sources:
            db.hackathons.delete_many({"source": {"$in": ok_sources}, "lastSeenAt": {"$lt": started}})
        run = {"trigger": trigger, "startedAt": started, "finishedAt": utcnow(), "total": len(items), "report": report}
        db.fetch_runs.insert_one(run)
        log.info("[store] refresh (%s) done: %d live hackathons", trigger, len(items))
        return run
 
 
def refresh_in_background(trigger: str) -> None:
    def _run():
        try:
            refresh_hackathons(trigger)
        except Exception as e:  # noqa: BLE001
            log.error("[store] background refresh failed: %s", e)
    threading.Thread(target=_run, daemon=True).start()
 
 
def is_refreshing() -> bool:
    return _lock.locked()
 
 
def last_run() -> dict | None:
    return get_db().fetch_runs.find_one(sort=[("finishedAt", -1)])
 
 
def is_stale() -> bool:
    run = last_run()
    return not run or utcnow() - run["finishedAt"] > timedelta(hours=settings.refresh_hours)
 
 
def with_status(doc: dict, now=None) -> dict:
    status, soon = compute_status(doc, now)
    return {**doc, "status": "ongoing" if status == "unknown" else status, "endingSoon": soon, "_ended": status == "ended"}
 
 
def get_live_hackathons(status: str | None = None, source: str | None = None,
                        mode: str | None = None, q: str | None = None) -> dict:
    now = utcnow()
    flt: dict = {"$or": [{"deadline": {"$gte": now}}, {"deadline": None}]}
    if source:
        flt["source"] = source
    if mode:
        flt["mode"] = mode
    if q:
        flt["title"] = {"$regex": re.escape(q), "$options": "i"}
 
    docs = [with_status(d, now) for d in get_db().hackathons.find(flt).sort("deadline", 1)]
    live = [d for d in docs if not d.pop("_ended")]
    counts = {
        "all": len(live),
        "ongoing": sum(d["status"] == "ongoing" for d in live),
        "upcoming": sum(d["status"] == "upcoming" for d in live),
        "endingSoon": sum(bool(d["endingSoon"]) for d in live),
    }
    if status == "ongoing":
        live = [d for d in live if d["status"] == "ongoing"]
    elif status == "upcoming":
        live = [d for d in live if d["status"] == "upcoming"]
    elif status == "endingSoon":
        live = [d for d in live if d["endingSoon"]]
    return {"hackathons": live, "counts": counts}
 
 
def get_all_hackathons(status: str | None = None, source: str | None = None,
                       mode: str | None = None, q: str | None = None) -> dict:
    """Same as get_live_hackathons (kept for the /api/hackathons/all route)."""
    return get_live_hackathons(status, source, mode, q)
 