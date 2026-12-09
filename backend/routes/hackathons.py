from fastapi import APIRouter, Query
from services.hackathon_store import get_live_hackathons, is_stale, last_run, refresh_hackathons, refresh_in_background, with_status

router = APIRouter()

@router.get("/live")
def live(
    search: str = Query(default=None),
    mode: str = Query(default=None),
    status: str = Query(default=None),
    limit: int = Query(default=None),
):
    # store se list aati hai
    items = get_live_hackathons(search=search, mode=mode, status=status, limit=limit)

    # counts list se hi bana lo
    counts = {"live": 0, "upcoming": 0, "ended": 0, "total": len(items)}
    for it in items:
        s = it.get("status", "live")
        if s in counts:
            counts[s] += 1

    return {
        "data": items,
        "counts": counts,
        "last_run": last_run(),
        "is_stale": is_stale(),
    }

@router.get("/all")
def list_all(search: str = Query(default=None), mode: str = Query(default=None)):
    items = get_live_hackathons(search=search, mode=mode)
    return {"data": items, "total": len(items)}

@router.post("/refresh")
def refresh():
    return refresh_in_background()
