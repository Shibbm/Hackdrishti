import os
import re
import threading
from datetime import datetime, timezone, timedelta
from pymongo import MongoClient

_mongo = None
_last_run = None

def _get_db():
    global _mongo
    if _mongo is None:
        uri = os.getenv("MONGODB_URI")
        if not uri:
            raise RuntimeError("MONGODB_URI not set")
        _mongo = MongoClient(uri)
    db_name = os.getenv("MONGODB_DB") or "hackdrishti"
    return _mongo[db_name]

def _clean(v):
    if isinstance(v, str):
        v = v.strip()
        return v or None
    return v

def _public(d: dict) -> dict:
    d = dict(d)
    d["id"] = str(d.pop("_id"))
    d.pop("source_key", None)
    return d

def _normalize_date(v):
    if v is None:
        return None
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    if isinstance(v, str):
        s = v.strip()
        if not s:
            return None
        try:
            if s.endswith("Z"):
                s = s[:-1] + "+00:00"
            dt = datetime.fromisoformat(s)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            return None
    return None

def utcnow():
    return datetime.now(timezone.utc)

def compute_status(h: dict) -> str:
    now = utcnow()
    start = _normalize_date(h.get("start_date"))
    end = _normalize_date(h.get("deadline") or h.get("end_date"))
    if end is not None and now > end:
        return "ended"
    if start is not None and now < start:
        return "upcoming"
    if end is None and start is not None and start < now - timedelta(days=30):
        return "ended"
    if end is None and start is None:
        return "ended"
    return "live"

def with_status(h: dict) -> dict:
    h = dict(h)
    h["status"] = compute_status(h)
    for k in ["start_date", "deadline", "end_date", "updated_at"]:
        if isinstance(h.get(k), datetime):
            h[k] = h[k].isoformat()
    return h

def is_stale(max_age_minutes: int = 60) -> bool:
    global _last_run
    if _last_run is None:
        return True
    try:
        return (utcnow() - _last_run) > timedelta(minutes=max_age_minutes)
    except Exception:
        return True

def last_run():
    global _last_run
    if _last_run is None:
        return None
    return _last_run.isoformat()

def refresh_hackathons(fetcher=None):
    global _last_run
    db = _get_db()
    started = utcnow()
    try:
        cutoff_2026 = datetime(2026, 1, 1, tzinfo=timezone.utc)
        db.hackathons.delete_many({
            "$or": [
                {"deadline": {"$lt": started}},
                {"end_date": {"$lt": started}},
                {"deadline": None, "start_date": {"$lt": cutoff_2026}},
                {"deadline": None, "end_date": {"$lt": cutoff_2026}},
            ]
        })
    except Exception:
        pass
    if fetcher is None:
        _last_run = utcnow()
        return {"refreshed": 0, "skipped": True}
    try:
        items = fetcher() or []
    except Exception:
        return {"refreshed": 0, "error": "fetcher failed"}
    count = 0
    for raw in items:
        if not isinstance(raw, dict):
            continue
        title = _clean(raw.get("title"))
        if not title:
            continue
        doc = {
            "title": title,
            "organizer": _clean(raw.get("organizer")),
            "description": _clean(raw.get("description")),
            "url": _clean(raw.get("url")),
            "location": _clean(raw.get("location")) or "Online",
            "mode": _clean(raw.get("mode")) or "Online",
            "prize": _clean(raw.get("prize")),
            "start_date": _normalize_date(raw.get("start_date")),
            "deadline": _normalize_date(raw.get("deadline") or raw.get("end_date")),
            "end_date": _normalize_date(raw.get("end_date")),
            "tags": raw.get("tags") or [],
            "source": _clean(raw.get("source")) or "manual",
            "updated_at": utcnow(),
        }
        doc["status"] = compute_status(doc)
        if doc["status"] == "ended":
            continue
        key = (doc["title"].lower() + "|" + (doc["url"] or "")).strip()
        db.hackathons.update_one(
            {"source_key": key},
            {"$set": {**doc, "source_key": key}},
            upsert=True,
        )
        count += 1
    _last_run = utcnow()
    return {"refreshed": count}

def refresh_in_background(fetcher=None):
    def _run():
        try:
            refresh_hackathons(fetcher)
        except Exception:
            pass
    t = threading.Thread(target=_run, daemon=True)
    t.start()
    return {"started": True}

# --- FINAL FIX: Ab ye 0 ho ya 4 ya 10 arguments, sab le lega ---
def get_live_hackathons(*args, **kwargs):
    db = _get_db()
    # kwargs se filter nikaalo - chahe kuch bhi aaye, crash nahi hoga
    search = kwargs.get("search") or kwargs.get("q") or kwargs.get("query")
    mode = kwargs.get("mode")
    status_filter = kwargs.get("status")
    limit = kwargs.get("limit")

    # agar args me bhi kuch aaya ho to usko bhi handle kar lo
    if args and not search and isinstance(args[0], str):
        search = args[0]

    query = {}
    if mode and mode != "all":
        query["mode"] = {"$regex": str(mode), "$options": "i"}
    if search:
        query["$or"] = [
            {"title": {"$regex": str(search), "$options": "i"}},
            {"organizer": {"$regex": str(search), "$options": "i"}},
            {"description": {"$regex": str(search), "$options": "i"}},
        ]

    docs = list(db.hackathons.find(query).sort("deadline", 1))
    out = []
    for d in docs:
        d = with_status(d)
        if status_filter and status_filter != "all" and d.get("status") != status_filter:
            continue
        out.append(_public(d))

    if limit:
        try:
            out = out[:int(limit)]
        except Exception:
            pass
    return out

def get_all_hackathons(*args, **kwargs):
    return get_live_hackathons(*args, **kwargs)
        
