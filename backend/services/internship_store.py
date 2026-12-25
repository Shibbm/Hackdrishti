"""
Internships in MongoDB: refresh, live list with filters, Top 5, Admin/HOD picks.

A source that answered replaces its own old rows. A source that failed keeps its last
real rows (until apply_by passes or they get too old), so one blocked site never empties the page.
"""
import logging
import re
import threading
from datetime import timedelta

from pymongo import ASCENDING, DESCENDING, UpdateOne

from config import settings
from database import get_db, oid, utcnow
from services.internship_fetcher import DOMAINS, compute_status, dedupe_key, fetch_all_internships, summary

log = logging.getLogger("hackdrishti.internships")

KEEP_DAYS = 14                 # rows of a failing source are shown for at most this long
SNAPSHOT_FIELDS = ["externalId", "title", "company", "domain", "location", "work_mode", "stipend", "duration", "apply_by",
                   "skills", "eligibility", "apply_link", "source", "posted_date", "opens_on"]
_refresh_lock = threading.Lock()


def ensure_internship_indexes() -> None:
    db = get_db()
    db.internships.create_index([("externalId", ASCENDING)], unique=True)
    db.internships.create_index([("active", ASCENDING), ("apply_by", ASCENDING)])
    db.internship_runs.create_index([("fetchedAt", DESCENDING)])
    db.internship_selections.create_index([("status", ASCENDING), ("createdAt", DESCENDING)])
    db.internship_applications.create_index([("rollNo", ASCENDING), ("internship.externalId", ASCENDING)], unique=True)


# --------------------------------------------------------------------------- #
# Refresh
# --------------------------------------------------------------------------- #

def refresh_internships(reason: str = "manual") -> dict:
    """Scrapes every source and saves the result. Only one refresh runs at a time."""
    if not _refresh_lock.acquire(blocking=False):
        return {"status": "running", "count": 0, "message": "A refresh is already running"}
    try:
        result = fetch_all_internships()
        db, now = get_db(), utcnow()
        ops = [UpdateOne({"externalId": i["externalId"]},
                         {"$set": {**{k: v for k, v in i.items() if k != "status"}, "active": True, "lastSeenAt": now},
                          "$setOnInsert": {"createdAt": now}}, upsert=True)
               for i in result["internships"]]
        if ops:
            db.internships.bulk_write(ops, ordered=False)
        answered = [name for name, r in result["report"].items() if r["ok"]]
        db.internships.update_many({"source": {"$in": answered}, "lastSeenAt": {"$lt": now}}, {"$set": {"active": False}})
        db.internships.update_many({"lastSeenAt": {"$lt": now - timedelta(days=KEEP_DAYS)}}, {"$set": {"active": False}})
        text = summary(result["internships"])
        db.internship_runs.insert_one({"reason": reason, "fetchedAt": now, "count": len(ops), "report": result["report"]})
        log.info("[internships] %s: %s", reason, text)
        return {"status": "ok", "count": len(ops), "message": text, "sources": result["report"], "fetchedAt": now}
    finally:
        _refresh_lock.release()


def is_refreshing() -> bool:
    return _refresh_lock.locked()


def last_internship_run() -> dict:
    return get_db().internship_runs.find_one(sort=[("fetchedAt", DESCENDING)]) or {}


def internships_stale(run: dict | None = None) -> bool:
    run = last_internship_run() if run is None else run
    if not run:
        return True
    # A run that brought nothing is tried again after 10 minutes, not after 6 hours.
    wait = timedelta(hours=settings.refresh_hours) if run.get("count") else timedelta(minutes=10)
    return run["fetchedAt"] < utcnow() - wait


def refresh_internships_in_background(reason: str) -> None:
    def job():
        try:
            refresh_internships(reason)
        except Exception:  # noqa: BLE001
            log.exception("[internships] %s refresh failed", reason)

    if not is_refreshing():
        threading.Thread(target=job, daemon=True).start()


# --------------------------------------------------------------------------- #
# Live list
# --------------------------------------------------------------------------- #

def live_internships() -> list[dict]:
    """Active internships whose apply_by has not passed. Closing soonest first, then newest posted."""
    now = utcnow()
    out, seen = [], set()
    for i in get_db().internships.find({"active": True, "$or": [{"apply_by": None}, {"apply_by": {"$gte": now}}]}):
        key = dedupe_key(i)
        if key in seen:
            continue
        seen.add(key)
        i["status"] = compute_status(i.get("apply_by"), i.get("opens_on"), now)
        out.append(i)
    out.sort(key=lambda i: (i["apply_by"] is None, i["apply_by"].timestamp() if i["apply_by"] else 0,
                            -i["posted_date"].timestamp() if i.get("posted_date") else 0))
    return out


def filter_internships(items: list[dict], domain: str = "", mode: str = "", stipend_min: int = 0, search: str = "",
                       location: str = "", status: str = "") -> list[dict]:
    words = [w for w in re.split(r"\s+", search.lower().strip()) if w]
    place = location.lower().strip()

    def ok(i: dict) -> bool:
        if domain and i["domain"].lower() != domain.lower():
            return False
        if mode and i["work_mode"].lower() != mode.lower():
            return False
        if status and i["status"] != status:
            return False
        if stipend_min > 0 and (i.get("stipend_monthly") or 0) < stipend_min:
            return False
        if place and place not in f"{i['location']} {i['work_mode']}".lower():
            return False
        text = " ".join([i["title"], i["company"], i["domain"], i["location"], i["source"], *i.get("skills", [])]).lower()
        return all(w in text for w in words)

    return [i for i in items if ok(i)]


def domain_counts(items: list[dict]) -> dict[str, int]:
    return {d: sum(i["domain"] == d for i in items) for d in DOMAINS}


def find_internship(value: str) -> dict | None:
    """By Mongo _id or externalId."""
    _id = oid(value)
    return get_db().internships.find_one({"_id": _id} if _id else {"externalId": value})


# --------------------------------------------------------------------------- #
# Admin picks -> HOD decision -> mail
# --------------------------------------------------------------------------- #

def approved_internships(limit: int = 5) -> list[dict]:
    """HOD-approved picks that can still be applied to."""
    now = utcnow()
    rows = get_db().internship_selections.find({"status": "approved"}).sort([("createdAt", DESCENDING), ("rank", ASCENDING)])
    return [r for r in rows if compute_status(r.get("apply_by"), r.get("opens_on"), now) != "closed"][:limit]


def top5_internships() -> tuple[list[dict], bool]:
    """(approved picks, True), or before HOD approves anything: (5 live ones, different companies, False)."""
    picks = approved_internships()
    if picks:
        now = utcnow()
        return [{**p, "status": compute_status(p.get("apply_by"), p.get("opens_on"), now)} for p in picks], True
    out, firms = [], set()
    for i in sorted(live_internships(), key=lambda i: -(i.get("stipend_monthly") or 0)):
        if i["status"] != "upcoming" and i["company"] not in firms:
            firms.add(i["company"])
            out.append(i)
        if len(out) == 5:
            break
    return out, False
