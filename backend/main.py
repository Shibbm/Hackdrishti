"""
HackDrishti API - FastAPI
Run:  python main.py
Docs: http://localhost:8000/docs
"""
import html
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

from config import check_settings, settings
from database import ensure_indexes, get_db, utcnow
from routes import admin, auth, hackathons, hod, internships, registrations
from services.hackathon_store import is_stale, refresh_in_background
from services.internship_store import ensure_internship_indexes, internships_stale, refresh_internships_in_background
from services.scheduler import start_scheduler, stop_scheduler
from email_service import get_top5_upcoming, send_hod_mail, send_student_mail
from scheduler import start_approval_scheduler, stop_approval_scheduler
from resend_mail import MailError
from security import rate_limit
from fastapi import Depends

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    check_settings()
    get_db()
    ensure_indexes()
    ensure_internship_indexes()
    start_scheduler()
    start_approval_scheduler()
    if is_stale():
        refresh_in_background("startup")
    if internships_stale():
        refresh_internships_in_background("startup")
    yield
    stop_scheduler()
    stop_approval_scheduler()


app = FastAPI(title="HackDrishti API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# The React app reads errors from {"error": "..."}
@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    msgs = []
    for e in exc.errors():
        field = ".".join(str(x) for x in e.get("loc", []) if x != "body")
        msg = str(e.get("msg", "")).replace("Value error, ", "")
        msgs.append(f"{field}: {msg}" if field else msg)
    return JSONResponse({"error": "; ".join(msgs)}, status_code=400)


@app.exception_handler(Exception)
async def server_error(_: Request, exc: Exception):
    logging.exception("Unhandled error")
    return JSONResponse({"error": str(exc) or "Server error"}, status_code=500)


@app.get("/api/health")
def health():
    return {"ok": True, "time": utcnow().isoformat()}


for r in (auth.router, hackathons.router, registrations.router, admin.router, hod.router, *internships.routers):
    app.include_router(r)


# --------------------------------------------------------------------------- #
# HOD approval + student mail flow
# --------------------------------------------------------------------------- #

def _approval_page(title: str, message: str, color: str, status: int = 200) -> HTMLResponse:
    return HTMLResponse(f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HackDrishti</title></head>
<body style="margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#0f172a;font-family:Segoe UI,Roboto,Arial,sans-serif;">
  <div style="background:#ffffff;border-radius:18px;padding:40px 32px;max-width:440px;text-align:center;">
    <div style="font-size:24px;font-weight:900;color:#4f46e5;">HackDrishti</div>
    <h1 style="color:{color};font-size:26px;margin:18px 0 8px;">{title}</h1>
    <p style="color:#374151;font-size:15px;">{message}</p>
  </div>
</body></html>""", status_code=status)


@app.get("/api/approve/{token}", response_class=HTMLResponse)
def approve_and_send(token: str):
    db = get_db()
    doc = db.approval_tokens.find_one_and_delete({"token": token})
    if not doc:
        return _approval_page("Link expired", "This approval link is invalid or was already used.", "#dc2626", 404)
    try:
        r = send_student_mail(doc.get("hackathons", []))
    except Exception as e:  # noqa: BLE001
        logging.exception("Student mail failed")
        db.approval_tokens.insert_one(doc)  # keep the link usable so HOD can retry
        msg = e.message if isinstance(e, MailError) else str(e)
        return _approval_page("Mail failed", f"Could not send mail to students: {html.escape(msg)}", "#dc2626", 500)
    extra = f"<br><b>{html.escape(r['note'])}</b>" if r.get("note") else ""
    return _approval_page("Approved! Mail sent to students.", "The Top 5 hackathons have been sent to all students." + extra, "#16a34a")


def _send_hod_now() -> dict:
    try:
        return send_hod_mail(get_top5_upcoming())
    except MailError as e:
        raise HTTPException(e.status, e.message)


@app.get("/api/test-send-hod", dependencies=[Depends(rate_limit("test-send-hod", 3, 600))])
def test_send_hod():
    return _send_hod_now()


@app.api_route("/api/send-hod", methods=["GET", "POST"], dependencies=[Depends(rate_limit("send-hod", 3, 600))])
def send_hod():
    """Sends the Top 5 approval mail to HOD right now (same mail the Wed/Fri cron sends)."""
    return _send_hod_now()


if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.host, port=settings.port, reload=False)
