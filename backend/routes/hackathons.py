from fastapi import APIRouter, Depends, HTTPException
 
from database import get_db, oid, serialize
from security import rate_limit
from services.hackathon_store import (get_live_hackathons, is_stale, last_run, refresh_hackathons,
                                      refresh_in_background, with_status)
 
router = APIRouter(prefix="/api/hackathons", tags=["hackathons"])
 
 
@router.get("/live")
def live(status: str | None = None, source: str | None = None, mode: str | None = None, q: str | None = None):
    """
    Always real scraped data. ?status=ongoing|upcoming|endingSoon &source= &mode= &q=
    If data is older than 6h it is refreshed (first run waits for real data).
    """
    if is_stale():
        if get_db().hackathons.count_documents({}, limit=1) == 0:
            refresh_hackathons("on-demand")
        else:
            refresh_in_background("on-demand")
    data = get_live_hackathons(status, source, mode, q)
    run = last_run() or {}
    return serialize({
        "fetchedAt": run.get("finishedAt"),
        "sources": run.get("report", {}),
        "counts": data["counts"],
        "total": len(data["hackathons"]),
        "message": None if data["hackathons"] else "No Live Hackathons Found",
        "hackathons": data["hackathons"],
    })
 
 
@router.post("/refresh", dependencies=[Depends(rate_limit("refresh", 3, 300))])
def refresh():
    run = refresh_hackathons("manual")
    return serialize({"fetchedAt": run["finishedAt"], "total": run["total"], "sources": run["report"]})
 
 
@router.get("/status")
def status():
    return serialize(last_run())
 
 
@router.get("/all")
def list_all(status: str | None = None, source: str | None = None, mode: str | None = None, q: str | None = None):
    """Plain list of live hackathons (same data as /live, without the extra info)."""
    return serialize(get_live_hackathons(status, source, mode, q)["hackathons"])
 
 
# Keep this route LAST: "/{hackathon_id}" would otherwise catch /live, /all, /status
@router.get("/{hackathon_id}")
def detail(hackathon_id: str):
    _id = oid(hackathon_id)
    doc = get_db().hackathons.find_one({"_id": _id}) if _id else None
    if not doc:
        raise HTTPException(404, "Hackathon not found or no longer live")
    doc = with_status(doc)
    doc.pop("_ended", None)
    return serialize(doc)
 
