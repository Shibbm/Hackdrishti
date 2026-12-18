"""
HOD approval + student mail flow (sent with the Resend API).

send_hod_mail(hackathons)     -> HOD gets the Top 5 cards + "Allow & Send to Students" button
send_student_mail(hackathons) -> after HOD approves, students get the same Top 5 + Google Form instruction

Env: RESEND_API_KEY, RESEND_FROM, RESEND_OWNER_EMAIL, HOD_EMAIL, STUDENT_EMAILS, GOOGLE_FORM_URL, FRONTEND_URL, BACKEND_URL
"""
import html
import logging
import os
import secrets
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from database import get_db, utcnow
from resend_mail import MailError, env_list, send_mail
from services.hackathon_fetcher import to_date

load_dotenv()
log = logging.getLogger("hackdrishti.approval_mail")

# Production Vercel domain. Old preview/branch URLs (e.g. "...-projects-e38a8381.vercel.app")
# are deleted and give 404 DEPLOYMENT_NOT_FOUND, so they are replaced with this one.
PRODUCTION_FRONTEND_URL = "https://hackdrishti-shivam-singh-chauhans-projects-e38a8381.vercel.app"
_env_frontend = (os.getenv("FRONTEND_URL") or "").strip().rstrip("/")
FRONTEND_URL = (PRODUCTION_FRONTEND_URL if not _env_frontend or "e38a8381.vercel.app" in _env_frontend
                else _env_frontend).rstrip("/")
BACKEND_URL = (os.getenv("BACKEND_URL") or "https://hackdrishti-backend.onrender.com").rstrip("/")
TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")


def _esc(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def _fmt(d) -> str:
    d = to_date(d)
    return d.astimezone(ZoneInfo(TIMEZONE)).strftime("%d %b %Y") if d else ""


def _date_text(h: dict) -> str:
    start, end = _fmt(h.get("startDate")), _fmt(h.get("deadline"))
    if start and end:
        return f"{start} - {end}"
    return end or start or "Not announced"


def _details_url(h: dict) -> str:
    hid = h.get("_id") or h.get("externalId")
    return f"{FRONTEND_URL}/hackathon/{hid}" if hid else FRONTEND_URL


def _button(url: str, label: str, color: str = "#4f46e5", big: bool = False) -> str:
    pad, size = ("16px 34px", "18px") if big else ("10px 18px", "14px")
    return (f'<a href="{_esc(url)}" style="display:inline-block;background:{color};color:#ffffff;text-decoration:none;'
            f'font-weight:800;padding:{pad};border-radius:12px;font-size:{size};">{_esc(label)}</a>')


def _cards(hackathons: list[dict]) -> str:
    rows = []
    for i, h in enumerate(hackathons, 1):
        rows.append(f"""
      <tr><td style="padding:0 0 16px 0;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff;border:1px solid #e5e7eb;border-radius:14px;">
          <tr><td style="padding:18px 20px;">
            <div style="font-size:12px;color:#6366f1;font-weight:700;letter-spacing:.06em;text-transform:uppercase;">#{i} · {_esc(h.get('source'))}</div>
            <div style="font-size:18px;font-weight:800;color:#111827;margin:6px 0 10px;">{_esc(h.get('title'))}</div>
            <table cellpadding="0" cellspacing="0" style="font-size:14px;color:#374151;line-height:1.7;">
              <tr><td style="padding-right:10px;color:#6b7280;">Date</td><td><b>{_esc(_date_text(h))}</b></td></tr>
              <tr><td style="padding-right:10px;color:#6b7280;">Prize</td><td><b>{_esc(h.get('prize') or 'See website')}</b></td></tr>
              <tr><td style="padding-right:10px;color:#6b7280;">Mode</td><td>{_esc(h.get('mode') or '-')}</td></tr>
            </table>
            <div style="margin-top:14px;">{_button(_details_url(h), 'View Details →')}</div>
          </td></tr>
        </table>
      </td></tr>""")
    return "".join(rows)


def _layout(subtitle: str, body: str) -> str:
    return f"""<!doctype html><html><body style="margin:0;background:#f3f4f6;font-family:Segoe UI,Roboto,Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6;padding:24px 12px;"><tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;">
      <tr><td style="background-color:#4f46e5;background:linear-gradient(135deg,#4f46e5,#9333ea);border-radius:16px;padding:28px 24px;color:#ffffff;">
        <div style="font-size:26px;font-weight:900;">HackDrishti</div>
        <div style="font-size:15px;opacity:.9;margin-top:4px;">{_esc(subtitle)}</div>
      </td></tr>
      <tr><td style="height:18px;"></td></tr>
      {body}
    </table>
  </td></tr></table></body></html>"""


def _text_list(hackathons: list[dict]) -> str:
    return "\n\n".join(
        f"{i}. {h.get('title')} ({h.get('source')})\n   Date: {_date_text(h)} | Prize: {h.get('prize') or 'See website'} | "
        f"Mode: {h.get('mode') or '-'}\n   View Details: {_details_url(h)}"
        for i, h in enumerate(hackathons, 1))


def _hod_emails() -> list[str]:
    to = env_list("HOD_EMAIL")
    if not to:
        raise MailError("HOD_EMAIL env set nahi hai. Render > Environment me HOD_EMAIL daalo.")
    return to


def _student_emails() -> list[str]:
    to = env_list("STUDENT_EMAILS")
    if not to:
        raise MailError("STUDENT_EMAILS env set nahi hai. Render > Environment me comma se alag emails daalo.")
    return to


def _google_form_url() -> str:
    url = os.getenv("GOOGLE_FORM_URL", "").strip()
    if not url:
        raise MailError("GOOGLE_FORM_URL env set nahi hai. Render > Environment me Google Form ka link daalo.")
    return url


def _send(to: list[str], subject: str, html_body: str, text_body: str) -> dict:
    """Sends through Resend (RESEND_API_KEY, RESEND_FROM). See resend_mail.send_mail."""
    return send_mail(to, subject, html_body, text_body)


def _result(r: dict, count: int) -> dict:
    out = {"status": "sent", "to": r["to"], "count": count, "messageId": r["id"]}
    if r.get("note"):
        out["note"] = r["note"]
    return out


def _log(typ: str, to: list[str], subject: str, count: int, status: str, error: str | None = None) -> None:
    try:
        get_db().mail_logs.insert_one({"type": typ, "to": to, "subject": subject, "hackathonCount": count,
                                       "status": status, "error": error, "createdAt": utcnow()})
    except Exception as e:  # noqa: BLE001
        log.warning("mail log failed: %s", e)


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #

def send_hod_mail(hackathons: list[dict]) -> dict:
    """Mails the Top 5 to HOD with an 'Allow & Send to Students' button that hits /api/approve/{token}."""
    hackathons = hackathons[:5]
    if not hackathons:
        return {"status": "skipped", "reason": "No Live Hackathons Found"}
    to = _hod_emails()
    token = secrets.token_urlsafe(32)
    get_db().approval_tokens.insert_one({"token": token, "hackathons": hackathons, "createdAt": utcnow()})
    approve_url = f"{BACKEND_URL}/api/approve/{token}"

    subject = f"HackDrishti: Approve Top {len(hackathons)} Hackathons for students"
    body = _cards(hackathons) + f"""
      <tr><td align="center" style="padding:10px 0 6px;">{_button(approve_url, 'Allow & Send to Students', '#16a34a', big=True)}</td></tr>
      <tr><td align="center" style="font-size:12px;color:#6b7280;padding:8px 0;">Clicking the button sends these hackathons to all students.</td></tr>"""
    text = _text_list(hackathons) + f"\n\nAllow & Send to Students: {approve_url}"
    try:
        r = _send(to, subject, _layout(f"Top {len(hackathons)} Hackathons · Waiting for HOD approval", body), text)
    except Exception as e:
        _log("hod-approval", to, subject, len(hackathons), "failed", str(e))
        get_db().approval_tokens.delete_one({"token": token})
        raise
    _log("hod-approval", r["to"], subject, len(hackathons), "sent")
    return _result(r, len(hackathons))


def send_student_mail(hackathons: list[dict]) -> dict:
    """Mails the approved Top 5 to STUDENT_EMAILS with the compulsory Google Form instruction."""
    hackathons = hackathons[:5]
    if not hackathons:
        return {"status": "skipped", "reason": "No Live Hackathons Found"}
    to, form_url = _student_emails(), _google_form_url()
    subject = f"HackDrishti: Top {len(hackathons)} Hackathons (Approved by HOD)"
    instruction = """
      <tr><td style="padding:0 0 16px 0;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background:#fef3c7;border:1px solid #f59e0b;border-radius:14px;">
          <tr><td style="padding:16px 20px;font-size:15px;color:#78350f;line-height:1.6;">
            <b>Important:</b> HackDrishti pe Register karo, fir Google Form bharna <b>COMPULSORY</b> hai, tabhi registration complete hoga.
          </td></tr>
        </table>
      </td></tr>"""
    body = instruction + _cards(hackathons) + f"""
      <tr><td align="center" style="padding:10px 0 6px;">
        {_button(FRONTEND_URL, 'Register on HackDrishti')}&nbsp;&nbsp;{_button(form_url, 'Fill Google Form (Compulsory)', '#16a34a')}
      </td></tr>"""
    text = ("HackDrishti pe Register karo, fir Google Form bharna COMPULSORY hai, tabhi registration complete hoga.\n\n"
            + _text_list(hackathons)
            + f"\n\nRegister on HackDrishti: {FRONTEND_URL}\nGoogle Form (Compulsory): {form_url}")
    try:
        r = _send(to, subject, _layout(f"Top {len(hackathons)} Hackathons · Approved by HOD", body), text)
    except Exception as e:
        _log("student-approved", to, subject, len(hackathons), "failed", str(e))
        raise
    _log("student-approved", r["to"], subject, len(hackathons), "sent")
    return _result(r, len(hackathons))


def get_top5_upcoming() -> list[dict]:
    """Top 5 from the DB: upcoming first (nearest deadline), then other live ones if fewer than 5."""
    from services.hackathon_store import get_live_hackathons
    live = get_live_hackathons()["hackathons"]
    upcoming = [h for h in live if h.get("status") == "upcoming"]
    rest = [h for h in live if h.get("status") != "upcoming"]
    return (upcoming + rest)[:5]
