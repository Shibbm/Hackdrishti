import threading

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from database import get_db, oid, serialize, utcnow
from security import require_admin
from services.email_service import notify_hod
from services.hackathon_lookup import resolve_hackathon

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])

SNAPSHOT_FIELDS = ["externalId", "source", "title", "organizer", "prize", "startDate", "deadline", "mode",
                   "location", "sourceUrl", "image", "themes", "participants", "description"]


class SelectionIn(BaseModel):
    hackathonIds: list[str]
    note: str | None = None


@router.get("/selections")
def selections():
    return serialize(list(get_db().selections.find().sort("createdAt", -1).limit(50)))


@router.post("/selections", status_code=201)
def send_to_hod(body: SelectionIn):
    """Admin picks Top 5 -> Send to HOD."""
    ids = list(dict.fromkeys(body.hackathonIds))
    if not 1 <= len(ids) <= 5:
        raise HTTPException(400, "Select between 1 and 5 hackathons")
    oids = [oid(i) for i in ids]
    if not all(oids):
        # Live list ids are externalIds (e.g. "unstop-1844747"); resolve them to Mongo docs.
        resolved = [resolve_hackathon(i) for i in ids]
        oids = [d["_id"] if d else None for d in resolved]
    if not all(oids):
        raise HTTPException(400, "Invalid hackathon id")

    db = get_db()
    now = utcnow()
    docs = {d["_id"]: d for d in db.hackathons.find(
        {"_id": {"$in": oids}, "$or": [{"deadline": {"$gte": now}}, {"deadline": None}]})}
    if len(docs) != len(oids):
        raise HTTPException(400, "Some selected hackathons are no longer live. Refresh and select again.")

    snapshot = [{**{k: docs[o].get(k) for k in SNAPSHOT_FIELDS}, "hackathonId": o} for o in oids]
    db.selections.update_many({"status": "pending"}, {"$set": {"status": "superseded", "updatedAt": now}})
    sel = {
        "hackathons": snapshot, "adminNote": body.note, "status": "pending",
        "schedule": {"days": ["Monday", "Thursday"], "time": "10:00", "timezone": "Asia/Kolkata"},
        "sendCount": 0, "createdAt": now, "updatedAt": now,
    }
    sel["_id"] = db.selections.insert_one(sel).inserted_id
    threading.Thread(target=notify_hod, args=(sel,), daemon=True).start()
    return serialize(sel)
