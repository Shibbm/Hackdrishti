from fastapi import APIRouter
import threading

from bson import ObjectId
from pymongo import UpdateOne
from database import get_db, serialize, utcnow
from services.hackathon_fetcher import to_date

from services.hackathon_store import (
    get_live_hackathons,
    refresh_hackathons,
    is_stale,
    refresh_in_background,
    last_run,
)

router = APIRouter()

@router.get("/live")
def live_hackathons():
    if is_stale():
        if get_db() is None:
            refresh_in_background("on-demand")
    items = get_live_hackathons()
    run = last_run() or {}
    _save_history_in_background(items, run)
    return {"count": len(items), "hackathons": items, "last_run": run, "stale": is_stale()}

@router.post("/refresh")
def refresh_now():
    result = refresh_hackathons(force=True)
    return {"ok": result.get("status") == "ok", "count": result.get("count", 0)}

@router.get("/status")
def status():
    return {"stale": is_stale(), "last_run": last_run() or {}, "count": len(get_live_hackathons())}

@router.get("/")
def all_hackathons():
    items = get_live_hackathons()
    return {"count": len(items), "hackathons": items}

@router.get("/{hackathon_id}")
def one_hackathon(hackathon_id: str):
    for h in get_live_hackathons():
        if not isinstance(h, dict):
            continue
        # agar nested hai to andar wali list check karo
        if "hackathons" in h and isinstance(h["hackathons"], list):
            for inner in h["hackathons"]:
                if not isinstance(inner, dict):
                    continue
                if str(inner.get("id")) == str(hackathon_id) or str(inner.get("slug")) == str(hackathon_id) or str(inner.get("externalId")) == str(hackathon_id):
                    return inner
            continue
        if str(h.get("id")) == str(hackathon_id) or str(h.get("slug")) == str(hackathon_id) or str(h.get("externalId")) == str(hackathon_id):
            return h
    # Fallback: get_live_hackathons() returns a dict ({count, hackathons: [...]}),
    # so look inside it, then in MongoDB history (saved/registered hackathons).
    found = _find_saved_hackathon(hackathon_id)
    if found:
        return found
    return {"error": "not found"}


def _find_saved_hackathon(hackathon_id: str):
    hid = str(hackathon_id)
    data = get_live_hackathons()
    while isinstance(data, dict):
        data = data.get("hackathons", [])
    for h in data or []:
        if isinstance(h, dict) and hid in (str(h.get("externalId")), str(h.get("id")), str(h.get("slug")), str(h.get("_id"))):
            return serialize(h)
    try:
        db = get_db()
        if db is not None:
            query = {"externalId": hid}
            if ObjectId.is_valid(hid):
                query = {"$or": [{"externalId": hid}, {"_id": ObjectId(hid)}]}
            doc = db.hackathons.find_one(query)
            if doc:
                return serialize(doc)
    except Exception as e:  # noqa: BLE001
        print(f"[hackathons] saved lookup failed: {e}")
    return None


# --------------------------------------------------------------------------- #
# History: save each live list into MongoDB once per scrape run, so the detail
# route can still answer for a hackathon after it drops out of the live list.
# --------------------------------------------------------------------------- #
_saved_run = {"value": None}


def _save_history_in_background(items, run):
    key = str(run)
    if _saved_run["value"] == key:
        return
    _saved_run["value"] = key
    threading.Thread(target=_save_history, args=(items,), daemon=True).start()


def _save_history(items):
    try:
        db = get_db()
        if db is None:
            return
        data = items
        while isinstance(data, dict):
            data = data.get("hackathons", [])
        ops = []
        for h in data or []:
            if not isinstance(h, dict) or not h.get("externalId"):
                continue
            doc = {k: v for k, v in h.items() if k != "_id"}
            doc["startDate"] = to_date(h.get("startDate"))
            doc["deadline"] = to_date(h.get("deadline"))
            doc["updatedAt"] = utcnow()
            ops.append(UpdateOne({"source": h.get("source"), "externalId": h["externalId"]},
                                 {"$set": doc, "$setOnInsert": {"createdAt": utcnow()}}, upsert=True))
        if ops:
            db.hackathons.bulk_write(ops, ordered=False)
    except Exception as e:  # noqa: BLE001
        _saved_run["value"] = None
        print(f"[hackathons] history save failed: {e}")
