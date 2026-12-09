import os
from datetime import datetime, timezone, timedelta
from pymongo import MongoClient
from dotenv import load_dotenv
import traceback

load_dotenv()

_mongo = None

def _get_db():
    global _mongo
    if _mongo is None:
        uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")
        if not uri:
            raise RuntimeError("MONGODB_URI not set")
        _mongo = MongoClient(uri)
    db_name = os.getenv("MONGODB_DB") or os.getenv("MONGO_DB") or "hackdrishti"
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
    end = _normalize_date(h.get("deadline")) or _normalize_date(h.get("end_date"))
    # Deadline / End date nahi hai to start_date se decide karo
    # Agar start_date bhi nahi hai, to Live mat mano - Unknown rakho
    if end is not None and now > end:
        return "ended"
    if start is not None and now < start:
        return "upcoming"
    # Deadline None + Start_date purana (30 din se zyada purana) = ended
    if end is None and start is not None and now > start + timedelta(days=30):
        return "ended"
    # Dono hi None hai = purana data, ended mano
    if end is None and start is None:
        return "ended"
    return "live"

def refresh_hackathons(fetcher=None):
    db = _get_db()
    started = utcnow()

    # --- 2026 FIX: Purana kachra pehle saaf karo ---
    # 1. Jinka deadline beet gaya
    # 2. Jinki start_date 2026 se pehle hai aur deadline nahi hai
    try:
        cutoff_2026 = datetime(2026, 1, 1, tzinfo=timezone.utc)
        db.hackathons.delete_many({
            "$or": [
                {"deadline": {"$lt": started}},
                {"end_date": {"$lt": started}},
                {"deadline": None, "start_date": {"$lt": cutoff_2026}},
                {"deadline": None, "end_date": None, "start_date": None},
                {"start_date": {"$lt": datetime(2025, 1, 1, tzinfo=timezone.utc)}},
            ]
        })
    except Exception:
        traceback.print_exc()

    if fetcher is None:
        from services.hackathon_fetcher import fetch_all_hackathons
        fetcher = fetch_all_hackathons

    try:
        items, errors, ok_sources = fetcher()
    except Exception:
        traceback.print_exc()
        return {"inserted": 0, "updated": 0, "deleted": 0, "errors": ["fetcher failed"], "sources_ok": []}

    inserted = updated = deleted = 0
    seen_keys = set()
    failed_sources = set()

    for e in (errors or []):
        try:
            failed_sources.add(e.get("source"))
        except Exception:
            pass

    for it in items or []:
        try:
            title = _clean(it.get("title"))
            if not title:
                continue
            url = _clean(it.get("url")) or ""
            source = _clean(it.get("source")) or "unknown"
            key = (source.lower() + "|" + (url or title).lower())
            seen_keys.add(key)
            start = _normalize_date(it.get("start_date"))
            end = _normalize_date(it.get("deadline")) or _normalize_date(it.get("end_date"))

            doc = {
                "title": title,
                "description": _clean(it.get("description")) or "",
                "url": url,
                "source": source,
                "source_key": key,
                "start_date": start,
                "deadline": end,
                "end_date": end,
                "mode": _clean(it.get("mode")) or "Online",
                "location": _clean(it.get("location")) or "Online",
                "prize": _clean(it.get("prize")) or "",
                "tags": it.get("tags") or [],
                "participants": it.get("participants") or "",
                "organizer": _clean(it.get("organizer")) or "",
                "status": compute_status({"start_date": start, "deadline": end}),
                "is_live": compute_status({"start_date": start, "deadline": end}) in ("live", "upcoming"),
                "fetched_at": started,
                "updated_at": started,
            }
            existing = db.hackathons.find_one({"source_key": key})
            if existing:
                db.hackathons.update_one({"_id": existing["_id"]}, {"$set": doc})
                updated += 1
            else:
                doc["created_at"] = started
                db.hackathons.insert_one(doc)
                inserted += 1
        except Exception:
            traceback.print_exc()

    # Sirf un sources ka purana data delete karo jo is baar success hue
    try:
        for key in list(db.hackathons.distinct("source_key")):
            src = key.split("|", 1)[0] if "|" in key else ""
            if src in failed_sources:
                continue
            if key not in seen_keys:
                res = db.hackathons.delete_one({"source_key": key})
                deleted += res.deleted_count
    except Exception:
        traceback.print_exc()

    return {
        "inserted": inserted,
        "updated": updated,
        "deleted": deleted,
        "errors": errors or [],
        "sources_ok": ok_sources or [],
        "refreshed_at": started.isoformat(),
    }

def get_live_hackathons(limit: int = 200):
    db = _get_db()
    now = utcnow()
    # --- 2026 FIX: Deadline None wale kabhi Live nahi ---
    # Sirf wo jinka deadline aage hai YA start_date aage hai
    query = {"$or": [
        {"deadline": {"$gte": now}},
        {"end_date": {"$gte": now}},
        {"start_date": {"$gte": now}},
    ]}
    docs = list(db.hackathons.find(query).sort("deadline", 1).limit(limit))
    return [_public(d) for d in docs]

def get_all_hackathons(limit: int = 500):
    db = _get_db()
    now = utcnow()
    docs = list(db.hackathons.find({}).sort("deadline", 1).limit(limit))
    out = []
    for d in docs:
        p = _public(d)
        p["status"] = compute_status(d)
        p["is_live"] = p["status"] in ("live", "upcoming")
        out.append(p)
    return out

def get_hackathon_by_id(hid: str):
    from bson import ObjectId
    db = _get_db()
    try:
        doc = db.hackathons.find_one({"_id": ObjectId(hid)})
    except Exception:
        return None
    if not doc:
        return None
    p = _public(doc)
    p["status"] = compute_status(doc)
    return p
