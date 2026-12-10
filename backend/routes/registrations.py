import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator
from pymongo.errors import DuplicateKeyError

from config import settings
from database import get_db, oid, serialize, utcnow
from security import rate_limit
from services.hackathon_fetcher import to_date
from services.hackathon_lookup import resolve_hackathon

router = APIRouter(prefix="/api/registrations", tags=["registrations"])


class RegistrationIn(BaseModel):
    fullName: str = Field(min_length=1, max_length=100)
    rollNo: str = Field(min_length=1, max_length=30)
    branch: str = Field(min_length=1, max_length=60)
    section: str = Field(min_length=1, max_length=10)
    collegeEmail: EmailStr
    hackathonId: str = Field(min_length=1)

    @field_validator("fullName", "rollNo", "branch", "section", "hackathonId", mode="before")
    @classmethod
    def strip(cls, v):
        v = str(v or "").strip()
        if not v:
            raise ValueError("is compulsory")
        return v



@router.post("", status_code=201, dependencies=[Depends(rate_limit("register", 30, 600))])
def register(body: RegistrationIn):
    email = body.collegeEmail.lower()
    dom = settings.college_email_domain
    if dom and not email.endswith("@" + dom):
        raise HTTPException(400, f"Use your college email (@{dom})")
    _id = oid(body.hackathonId)
    db = get_db()
    h = db.hackathons.find_one({"_id": _id}) if _id else None
    if not h:
        # Live list ids are externalIds (e.g. "unstop-1844747"); resolve those too.
        h = resolve_hackathon(body.hackathonId)
    if not h:
        raise HTTPException(404, "Hackathon not found or no longer live")
    dl = to_date(h.get("deadline"))
    if dl and dl < utcnow():
        raise HTTPException(400, "This hackathon has ended")

    now = utcnow()
    doc = {
        "fullName": re.sub(r"\s+", " ", body.fullName),
        "rollNo": body.rollNo.upper(),
        "branch": body.branch,
        "section": body.section.upper(),
        "collegeEmail": email,
        "hackathon": {"hackathonId": h["_id"], "externalId": h["externalId"], "source": h["source"],
                      "title": h["title"], "sourceUrl": h["sourceUrl"], "deadline": h.get("deadline")},
        "createdAt": now, "updatedAt": now,
    }
    try:
        doc["_id"] = db.registrations.insert_one(doc).inserted_id
    except DuplicateKeyError as e:
        raise HTTPException(409, "This roll number is already registered for this hackathon") from e
    return serialize(doc)
