from fastapi import APIRouter
from database import get_db, serialize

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
    return {"count": len(items), "hackathons": items, "last_run": run, "stale": is_stale()}

@router.post("/refresh")
def refresh_now():
    items = refresh_hackathons(force=True)
    return {"ok": True, "count": len(items)}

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
    return {"error": "not found"}
