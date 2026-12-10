"""
Resolve a hackathon id coming from the frontend to a MongoDB document.

The live list (/live) is served from the in-memory cache and its items only carry
`externalId` (e.g. "unstop-1844747"), not a Mongo `_id`. Registration and the
Admin "Send to HOD" flow need a Mongo document, so this helper:
  1. accepts a Mongo ObjectId (old behaviour),
  2. else finds the document by externalId,
  3. else takes the item from the live cache and upserts it into db.hackathons.
"""
from pymongo import ReturnDocument

from database import get_db, oid, utcnow
from services.hackathon_fetcher import to_date
from services.hackathon_store import get_live_hackathons

FIELDS = ["externalId", "source", "title", "organizer", "prize", "startDate", "deadline", "mode",
          "location", "sourceUrl", "image", "themes", "participants", "description", "endingSoon"]


def _live_items():
    data = get_live_hackathons()
    while isinstance(data, dict):
        data = data.get("hackathons", [])
    return [h for h in (data or []) if isinstance(h, dict)]


def resolve_hackathon(hackathon_id: str):
    db = get_db()
    hid = str(hackathon_id or "").strip()
    if not hid:
        return None
    _id = oid(hid)
    if _id:
        doc = db.hackathons.find_one({"_id": _id})
        if doc:
            return doc
    doc = db.hackathons.find_one({"externalId": hid})
    live = next((h for h in _live_items() if str(h.get("externalId")) == hid), None)
    if not live:
        return doc
    data = {k: live.get(k) for k in FIELDS}
    data["startDate"] = to_date(live.get("startDate"))
    data["deadline"] = to_date(live.get("deadline"))
    data["updatedAt"] = utcnow()
    return db.hackathons.find_one_and_update(
        {"source": data.get("source"), "externalId": hid},
        {"$set": data, "$setOnInsert": {"createdAt": utcnow()}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
