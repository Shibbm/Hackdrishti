from fastapi import APIRouter
from typing import Any
from services.hackathon_service import get_cached_hackathons, refresh_hackathons, _set_cache, _cache
import time

router = APIRouter(prefix="/api/hackathons")

@router.get("/live")
def live():
    data = get_cached_hackathons()

    # data kabhi list hota hai, kabhi dict - dono handle kar liya
    if isinstance(data, dict):
        items = data.get("items", []) or data.get("hackathons", []) or []
        counts = data.get("counts", {})
        last_refresh = data.get("last_refresh")
    else:
        items = data or []
        counts = {"total": len(items)}
        last_refresh = None

    return {
        "items": items,
        "counts": counts,
        "total": len(items),
        "last_refresh": last_refresh,
        "cached": True
    }

@router.get("/all")
def list_all():
    data = get_cached_hackathons()
    if isinstance(data, dict):
        return data.get("items", []) or data.get("hackathons", []) or []
    return data or []

@router.post("/refresh")
def refresh():
    refresh_hackathons(force=True)
    return {"ok": True, "refreshed_at": time.time()}
