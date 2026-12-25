"""Internships API: public list + student applications, Admin picks, HOD approval and tracking."""
import re
import threading
from typing import Literal

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError

from config import settings
from database import get_db, oid, serialize, utcnow
from routes.registrations import RegistrationIn
from security import rate_limit, require_admin, require_hod
from services.email_service import notify_hod_internships, send_selection_digest
from services.internship_fetcher import compute_status
from services.internship_store import (
    SNAPSHOT_FIELDS, approved_internships, domain_counts, filter_internships, find_internship, internships_stale,
    is_refreshing, last_internship_run, live_internships, refresh_internships, refresh_internships_in_background,
    top5_internships,
)

public = APIRouter(prefix="/api/internships", tags=["internships"])
admin = APIRouter(prefix="/api/admin", tags=["admin-internships"], dependencies=[Depends(require_admin)])
hod = APIRouter(prefix="/api/hod", tags=["hod-internships"], dependencies=[Depends(require_hod)])
routers = (public, admin, hod)


# --------------------------------------------------------------------------- #
# Public
# --------------------------------------------------------------------------- #

@public.get("")
def list_internships(domain: str = "", mode: str = "", search: str = "", location: str = "", status: str = "",
                     stipend_min: int = Query(0, ge=0)):
    run = last_internship_run()
    if internships_stale(run):
        refresh_internships_in_background("on-demand")
    live = live_internships()
    items = filter_internships(live, domain, mode, stipend_min, search, location, status)
    return serialize({"count": len(items), "total": len(live), "domains": domain_counts(live), "sources": run.get("report", {}),
                      "fetchedAt": run.get("fetchedAt"), "refreshing": is_refreshing(), "internships": items})


@public.get("/top5")
def top5():
    items, approved = top5_internships()
    return serialize({"count": len(items), "approved": approved, "internships": items})


@public.get("/refresh", dependencies=[Depends(rate_limit("internship-refresh", 3, 600))])
def refresh():
    return serialize(refresh_internships("manual"))


class ApplicationIn(RegistrationIn):
    """Same compulsory student fields as the hackathon form."""
    hackathonId: str = "-"      # not used for internships
    internshipId: str


@public.post("/apply", status_code=201, dependencies=[Depends(rate_limit("internship-apply", 60, 600))])
def apply(body: ApplicationIn):
    """Saves who applied to which internship, for the HOD tracking table."""
    email, dom = body.collegeEmail.lower(), settings.college_email_domain
    if dom and not email.endswith("@" + dom):
        raise HTTPException(400, f"Use your college email (@{dom})")
    i = find_internship(body.internshipId)
    if not i:
        raise HTTPException(404, "Internship not found")
    if compute_status(i.get("apply_by")) == "closed":
        raise HTTPException(400, "Applications for this internship are closed")
    doc = {
        "fullName": re.sub(r"\s+", " ", body.fullName), "rollNo": body.rollNo.upper(), "branch": body.branch,
        "section": body.section.upper(), "collegeEmail": email,
        "internship": {"internshipId": i["_id"], **{k: i.get(k) for k in
                       ("externalId", "title", "company", "domain", "source", "apply_link", "apply_by")}},
        "createdAt": utcnow(),
    }
    try:
        get_db().internship_applications.insert_one(doc)
    except DuplicateKeyError as e:
        raise HTTPException(409, "This roll number is already saved for this internship") from e
    return serialize(doc)


# --------------------------------------------------------------------------- #
# Admin
# --------------------------------------------------------------------------- #

class SelectIn(BaseModel):
    ids: list[str]
    note: str | None = None


@admin.post("/select-internships", status_code=201)
def select_internships(body: SelectIn):
    """Admin picks up to 5 -> HOD. A new list replaces the previous one that is still waiting."""
    ids = list(dict.fromkeys(body.ids))
    if not 1 <= len(ids) <= 5:
        raise HTTPException(400, "Select between 1 and 5 internships")
    found = [find_internship(i) for i in ids]
    if not all(f and f.get("active") and compute_status(f.get("apply_by")) != "closed" for f in found):
        raise HTTPException(400, "Some selected internships are no longer live. Refresh and select again.")
    db, now, batch = get_db(), utcnow(), ObjectId()
    docs = [{**{k: f.get(k) for k in SNAPSHOT_FIELDS}, "internshipId": f["_id"], "batchId": batch, "rank": n,
             "adminNote": body.note, "status": "pending", "sendCount": 0, "createdAt": now, "updatedAt": now}
            for n, f in enumerate(found, 1)]
    db.internship_selections.update_many({"status": "pending"}, {"$set": {"status": "superseded", "updatedAt": now}})
    db.internship_selections.insert_many(docs)
    threading.Thread(target=notify_hod_internships, args=(docs,), daemon=True).start()
    return serialize({"count": len(docs), "internships": docs})


def _selections():
    return serialize(list(get_db().internship_selections.find().sort([("createdAt", -1), ("rank", 1)]).limit(100)))


@admin.get("/internship-selections")
def admin_selections():
    return _selections()


# --------------------------------------------------------------------------- #
# HOD
# --------------------------------------------------------------------------- #

class DecisionIn(BaseModel):
    ids: list[str]
    action: Literal["approve", "reject"]
    note: str | None = None


@hod.get("/internship-selections")
def hod_selections():
    return _selections()


@hod.post("/approve-internships")
def approve_internships(body: DecisionIn):
    """ids: row ids of the HOD table, or internship ids. Approved ones go into the Monday & Thursday mail."""
    db, now = get_db(), utcnow()
    oids = [o for o in map(oid, body.ids) if o]
    allowed = ["pending", "rejected"] if body.action == "approve" else ["pending", "approved"]
    rows = list(db.internship_selections.find({
        "status": {"$in": allowed},
        "$or": [{"_id": {"$in": oids}}, {"internshipId": {"$in": oids}}, {"externalId": {"$in": body.ids}}],
    }).sort("createdAt", -1))
    if not rows:
        raise HTTPException(404, f"No internship waiting to {body.action}")
    batch = rows[0]["batchId"]          # the same internship may also be in an older list
    rows = [r for r in rows if r["batchId"] == batch]
    status = "approved" if body.action == "approve" else "rejected"
    db.internship_selections.update_many({"_id": {"$in": [r["_id"] for r in rows]}},
                                         {"$set": {"status": status, "hodNote": body.note, "decidedAt": now, "updatedAt": now}})
    if status == "approved":            # the mail carries one list: the newest approved one
        db.internship_selections.update_many({"status": "approved", "batchId": {"$ne": batch}},
                                             {"$set": {"status": "superseded", "updatedAt": now}})
    return {"ok": True, "status": status, "count": len(rows)}


@hod.post("/internships/test-mail")
def internships_test_mail():
    """Sends the student mail right now, with the approved hackathons and internships."""
    if not approved_internships():
        raise HTTPException(400, "Approve at least one internship first")
    sel = get_db().selections.find_one({"status": "approved"}, sort=[("approvedAt", -1)])
    try:
        return serialize(send_selection_digest(sel or {"_id": None, "hackathons": []}, "test"))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"Mail failed: {e}") from e


@hod.get("/internship-applications")
def applications(q: str = ""):
    flt: dict = {}
    if q:
        rx = {"$regex": re.escape(q), "$options": "i"}
        flt["$or"] = [{"fullName": rx}, {"rollNo": rx}, {"internship.title": rx}, {"internship.company": rx}]
    return serialize(list(get_db().internship_applications.find(flt).sort("createdAt", -1).limit(1000)))
