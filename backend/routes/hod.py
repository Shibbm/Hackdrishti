import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from config import settings
from database import get_db, oid, serialize, utcnow
from security import require_hod
from services.email_service import send_selection_digest

router = APIRouter(prefix="/api/hod", tags=["hod"], dependencies=[Depends(require_hod)])


class NoteIn(BaseModel):
    note: str | None = None
    reason: str | None = None


def _get_selection(selection_id: str) -> dict:
    _id = oid(selection_id)
    sel = get_db().selections.find_one({"_id": _id}) if _id else None
    if not sel:
        raise HTTPException(404, "Selection not found")
    return sel


@router.get("/selections")
def selections(status: str | None = None):
    q = {"status": status} if status else {}
    return serialize(list(get_db().selections.find(q).sort("createdAt", -1).limit(50)))


@router.get("/config")
def config():
    return {"studentEmails": settings.student_emails, "hodEmail": settings.hod_email,
            "mailDays": settings.mail_days, "mailHour": settings.mail_hour, "timezone": settings.timezone}


@router.post("/selections/{selection_id}/approve")
def approve(selection_id: str, body: NoteIn | None = None):
    """Approve & Schedule: mail goes every Monday & Thursday at 10:00 AM."""
    sel = _get_selection(selection_id)
    if sel["status"] != "pending":
        raise HTTPException(400, f"Selection is already {sel['status']}")
    db, now = get_db(), utcnow()
    db.selections.update_many({"status": "approved"}, {"$set": {"status": "superseded", "updatedAt": now}})
    update = {"status": "approved", "approvedAt": now, "updatedAt": now, "hodNote": body.note if body else None,
              "schedule": {"days": ["Monday", "Thursday"], "time": f"{settings.mail_hour:02d}:{settings.mail_minute:02d}",
                           "timezone": settings.timezone}}
    db.selections.update_one({"_id": sel["_id"]}, {"$set": update})
    return serialize({**sel, **update})


@router.post("/selections/{selection_id}/reject")
def reject(selection_id: str, body: NoteIn | None = None):
    sel = _get_selection(selection_id)
    if sel["status"] != "pending":
        raise HTTPException(400, f"Selection is already {sel['status']}")
    now = utcnow()
    update = {"status": "rejected", "rejectedAt": now, "updatedAt": now, "hodNote": body.reason if body else None}
    get_db().selections.update_one({"_id": sel["_id"]}, {"$set": update})
    return serialize({**sel, **update})


@router.post("/selections/{selection_id}/test-mail")
def test_mail(selection_id: str):
    """'Send Test Mail Now' -> sends immediately to STUDENT_EMAILS."""
    sel = _get_selection(selection_id)
    try:
        return serialize(send_selection_digest(sel, "test"))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"Mail failed: {e}") from e


@router.get("/registrations")
def registrations(branch: str | None = None, section: str | None = None, q: str | None = None):
    """Tracking: Name | Roll No. | Branch | Section | Hackathon | Date"""
    flt: dict = {}
    if branch:
        flt["branch"] = branch
    if section:
        flt["section"] = section.upper()
    if q:
        rx = {"$regex": re.escape(q), "$options": "i"}
        flt["$or"] = [{"fullName": rx}, {"rollNo": rx}, {"hackathon.title": rx}]
    return serialize(list(get_db().registrations.find(flt).sort("createdAt", -1).limit(1000)))


@router.get("/mail-logs")
def mail_logs():
    return serialize(list(get_db().mail_logs.find().sort("createdAt", -1).limit(50)))
