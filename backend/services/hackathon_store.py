import json
import os
import threading
import time
from datetime import datetime, timezone

from services.hackathon_fetcher import compute_status, fetch_all_live_hackathons

CACHE_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "hackathons_cache.json")
CACHE_TTL_SECONDS = 6 * 60 * 60  # 6 hours

CACHE = {"items": [], "updated_at": None, "last_run": None, "error": None}
_lock = threading.Lock()
_refreshing = False

def _now():
    return datetime.now(timezone.utc).isoformat()

def _save():
    try:
        os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(CACHE, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[hackathon_store] save failed: {e}")

def _load():
    try:
        if os.path.exists(CACHE_FILE):
            with open(CACHE_FILE, encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    CACHE.update(data)
                elif isinstance(data, list):
                    CACHE["items"] = data
    except Exception as e:
        print(f"[hackathon_store] load failed: {e}")

def is_stale():
    if not CACHE.get("updated_at"):
        return True
    try:
        last = datetime.fromisoformat(CACHE["updated_at"])
        return (datetime.now(timezone.utc) - last).total_seconds() > CACHE_TTL_SECONDS
    except Exception:
        return True

def is_refreshing():
    return _refreshing

def last_run():
    return CACHE.get("last_run") or {}

def with_status(items):
    out = []
    for h in items or []:
        if isinstance(h, str):
            h = {"title": h}
        elif not isinstance(h, dict):
            continue
        h = dict(h)
        h["status"] = compute_status(h)
        out.append(h)
    return out
def get_live_hackathons():
    return with_status(CACHE.get("items") or [])

def refresh_hackathons(force=False):
    global _refreshing
    if _refreshing and not force:
        return CACHE.get("items") or []
    _refreshing = True
    started = time.time()
    try:
        items = fetch_all_live_hackathons()
        with _lock:
            CACHE["items"] = items
            CACHE["updated_at"] = _now()
            CACHE["error"] = None
            CACHE["last_run"] = {"started_at": _now(), "count": len(items), "duration_sec": round(time.time() - started, 2), "ok": True}
            _save()
        return items
    except Exception as e:
        with _lock:
            CACHE["error"] = str(e)
            CACHE["last_run"] = {"started_at": _now(), "count": 0, "duration_sec": round(time.time() - started, 2), "ok": False, "error": str(e)}
            _save()
        return CACHE.get("items") or []
    finally:
        _refreshing = False

def refresh_in_background(reason="manual"):
    t = threading.Thread(target=refresh_hackathons, kwargs={"force": True}, daemon=True)
    t.start()
    return True