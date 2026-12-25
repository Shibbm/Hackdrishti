import json
import os
import threading
from datetime import datetime, timezone

from services.hackathon_fetcher import fetch_all_live_hackathons

CACHE_FILE = os.path.join("data", "hackathons_cache.json")
CACHE = {}
_lock = threading.Lock()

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

def _save():
    try:
        os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(CACHE, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[hackathon_store] save failed: {e}")

def _is_stale():
    try:
        last = CACHE.get("fetchedAt") or CACHE.get("last_run")
        if not last:
            return True
        dt = datetime.fromisoformat(str(last).replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - dt).total_seconds() > 3600
    except Exception:
        return True

def compute_status(h):
    try:
        end = h.get("endDate") or h.get("end_date") or h.get("deadline")
        if not end:
            return "live"
        dt = datetime.fromisoformat(str(end).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return "live" if dt > datetime.now(timezone.utc) else "ended"
    except Exception:
        return "live"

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

def refresh_hackathons(reason="", force=False):
    """Fetch every source now. `reason` and `force` are accepted for the callers
    (scheduler, POST /refresh); a refresh always runs, whatever they are."""
    global CACHE
    try:
        result = fetch_all_live_hackathons()
        if isinstance(result, dict):
            items = result.get("hackathons", [])
        elif isinstance(result, list):
            items = result
        else:
            items = []

        items = with_status(items)
        with _lock:
            CACHE["items"] = items
            CACHE["fetchedAt"] = datetime.now(timezone.utc).isoformat()
            CACHE["last_run"] = CACHE["fetchedAt"]
        _save()
        return {"status": "ok", "count": len(items)}
    except Exception as e:
        print(f"[hackathon_store] refresh failed: {e}")
        return {"status": "error", "error": str(e)}

def get_live_hackathons():
    items = CACHE.get("items", [])
    if not items or _is_stale():
        try:
            refresh_hackathons()
            items = CACHE.get("items", [])
        except Exception as e:
            print(f"[hackathon_store] get_live failed: {e}")
    return {
        "count": len(items or []),
        "hackathons": with_status(items or []),
        "last_run": CACHE.get("last_run") or CACHE.get("fetchedAt"),
        "stale": _is_stale(),
    }

_load()
def last_run():
    return CACHE.get("last_run") or {}

def refresh_in_background(reason=""):
    t = threading.Thread(target=refresh_hackathons, daemon=True)
    t.start()
    return t
def is_stale():
    last = CACHE.get("last_run") or {}
    if not last:
        return True
    return False