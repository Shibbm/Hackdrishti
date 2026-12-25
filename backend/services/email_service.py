"""HTML emails sent with the Resend API, plus the Top-5 digest logic."""
import html
import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from config import settings
from database import get_db, utcnow
from resend_mail import send_mail
from services.hackathon_fetcher import to_date

log = logging.getLogger("hackdrishti.email")
IMG_TAG = "img"  # HTML image tag used in the email cards
# Live frontend for the "Register your participation" link in student and HOD mails.
PORTAL_URL = "https://hackdrishti-shivam-singh-chauhans-projects-e38a8381.vercel.app"


def _esc(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def fmt_date(d) -> str:
    d = to_date(d)
    if not d:
        return "Not announced"
    return d.astimezone(ZoneInfo(settings.timezone)).strftime("%d %b %Y, %I:%M %p")


# --------------------------------------------------------------------------- #
# Templates
# --------------------------------------------------------------------------- #

def _section(number: int, label: str) -> str:
    return (f'<tr><td style="padding:4px 0 12px;font-size:18px;font-weight:800;color:#111827;">'
            f'<span style="color:#6366f1;">Section {number}:</span> {_esc(label)}</td></tr>')


def _internship_cards(internships: list[dict]) -> str:
    cards = []
    for i, n in enumerate(internships, 1):
        by = to_date(n.get("apply_by"))
        cards.append(f"""
    <tr><td style="padding:0 0 18px 0;">
      <table width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff;border:1px solid #e5e7eb;border-radius:14px;overflow:hidden;">
        <tr><td style="padding:18px 20px;">
          <div style="font-size:12px;color:#6366f1;font-weight:700;letter-spacing:.06em;text-transform:uppercase;">#{i} · {_esc(n.get('domain'))} · {_esc(n.get('source'))}</div>
          <div style="font-size:19px;font-weight:800;color:#111827;margin:6px 0 2px;">{_esc(n.get('title'))}</div>
          <div style="font-size:14px;color:#374151;margin:0 0 10px;">{_esc(n.get('company'))}</div>
          <table cellpadding="0" cellspacing="0" style="font-size:14px;color:#374151;line-height:1.7;">
            <tr><td style="padding-right:10px;color:#6b7280;">Stipend</td><td><b>{_esc(n.get('stipend'))}</b></td></tr>
            <tr><td style="padding-right:10px;color:#6b7280;">Duration</td><td>{_esc(n.get('duration'))}</td></tr>
            <tr><td style="padding-right:10px;color:#6b7280;">Apply By</td><td><b style="color:#dc2626;">{_esc(fmt_date(by) if by else 'Until filled')}</b></td></tr>
            <tr><td style="padding-right:10px;color:#6b7280;">Location</td><td>{_esc(n.get('work_mode'))} · {_esc(n.get('location'))}</td></tr>
          </table>
          <div style="margin-top:16px;">
            <a href="{_esc(n.get('apply_link'))}" style="display:inline-block;background:#16a34a;color:#ffffff;text-decoration:none;font-weight:700;padding:10px 18px;border-radius:10px;font-size:14px;">Apply Now &rarr;</a>
          </div>
          <div style="font-size:11px;color:#9ca3af;margin-top:8px;word-break:break-all;">{_esc(n.get('apply_link'))}</div>
        </td></tr>
      </table>
    </td></tr>""")
    return "".join(cards)


def build_top5_html(hackathons: list[dict], is_test: bool = False, internships: list[dict] | None = None,
                    status_text: str = "Approved by HOD") -> str:
    cards = []
    for i, h in enumerate(hackathons, 1):
        loc = f" · {_esc(h.get('location'))}" if h.get("location") and h.get("location") != "Online" else ""
        img = (f'<tr><td><{IMG_TAG} src="{_esc(h["image"])}" alt="" width="600" '
               f'style="display:block;width:100%;max-height:180px;object-fit:cover;"></td></tr>') if h.get("image") else ""
        org = (f'<tr><td style="padding-right:10px;color:#6b7280;">Organizer</td><td>{_esc(h["organizer"])}</td></tr>'
               if h.get("organizer") else "")
        cards.append(f"""
    <tr><td style="padding:0 0 18px 0;">
      <table width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff;border:1px solid #e5e7eb;border-radius:14px;overflow:hidden;">
        {img}
        <tr><td style="padding:18px 20px;">
          <div style="font-size:12px;color:#6366f1;font-weight:700;letter-spacing:.06em;text-transform:uppercase;">#{i} · {_esc(h.get('source'))}</div>
          <div style="font-size:19px;font-weight:800;color:#111827;margin:6px 0 10px;">{_esc(h.get('title'))}</div>
          <table cellpadding="0" cellspacing="0" style="font-size:14px;color:#374151;line-height:1.7;">
            {org}
            <tr><td style="padding-right:10px;color:#6b7280;">Prize</td><td><b>{_esc(h.get('prize') or 'See website')}</b></td></tr>
            <tr><td style="padding-right:10px;color:#6b7280;">Deadline</td><td><b style="color:#dc2626;">{_esc(fmt_date(h.get('deadline')))}</b></td></tr>
            <tr><td style="padding-right:10px;color:#6b7280;">Mode</td><td>{_esc(h.get('mode') or '-')}{loc}</td></tr>
          </table>
          <div style="margin-top:16px;">
            <a href="{_esc(h.get('sourceUrl'))}" style="display:inline-block;background:#4f46e5;color:#ffffff;text-decoration:none;font-weight:700;padding:10px 18px;border-radius:10px;font-size:14px;">Visit Official Website &rarr;</a>
          </div>
          <div style="font-size:11px;color:#9ca3af;margin-top:8px;word-break:break-all;">{_esc(h.get('sourceUrl'))}</div>
        </td></tr>
      </table>
    </td></tr>""")
    badge = ('<div style="margin-top:10px;display:inline-block;background:#fbbf24;color:#111;font-size:12px;'
             'font-weight:700;padding:3px 10px;border-radius:999px;">TEST MAIL</div>') if is_test else ""
    body = "".join(cards)
    title = f"Top {len(hackathons)} Live Hackathons"
    sources = "Devpost, DoraHacks, Unstop, HackerEarth, MLH and Devfolio"
    if internships:
        inner = _section(2 if hackathons else 1, f"Top {len(internships)} Internships") + _internship_cards(internships)
        body = (_section(1, f"Top {len(hackathons)} Hackathons") + body if hackathons else "") + inner
        title = (f"{title} + " if hackathons else "") + f"Top {len(internships)} Internships"
        sources = "the official hackathon and internship sources"
    return f"""<!doctype html><html><body style="margin:0;background:#f3f4f6;font-family:Segoe UI,Roboto,Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6;padding:24px 12px;"><tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;">
      <tr><td style="background-color:#4f46e5;background:linear-gradient(135deg,#4f46e5,#9333ea);border-radius:16px;padding:28px 24px;color:#ffffff;">
        <div style="font-size:26px;font-weight:900;">HackDrishti</div>
        <div style="font-size:15px;opacity:.9;margin-top:4px;">{title} · {_esc(status_text)}</div>
        {badge}
      </td></tr>
      <tr><td style="height:18px;"></td></tr>
      {body}
      <tr><td align="center" style="padding:6px 0 4px;">
        <a href="{_esc(PORTAL_URL)}" style="color:#4f46e5;font-weight:700;font-size:14px;">Register your participation on the HackDrishti portal</a>
      </td></tr>
      <tr><td align="center" style="font-size:11px;color:#9ca3af;padding:10px 0;">Data fetched live from {sources}. Always confirm details on the official website.</td></tr>
    </table>
  </td></tr></table></body></html>"""


def build_top5_text(hackathons: list[dict], internships: list[dict] | None = None) -> str:
    lines = []
    if internships and hackathons:
        lines.append(f"SECTION 1: TOP {len(hackathons)} HACKATHONS")
    for i, h in enumerate(hackathons, 1):
        lines.append(f"{i}. {h.get('title')} ({h.get('source')})\n"
                     f"   Prize: {h.get('prize') or 'See website'} | Deadline: {fmt_date(h.get('deadline'))} | "
                     f"{h.get('mode') or ''} {h.get('location') or ''}\n   {h.get('sourceUrl')}")
    if internships:
        lines.append(f"SECTION {2 if hackathons else 1}: TOP {len(internships)} INTERNSHIPS")
    for i, n in enumerate(internships or [], 1):
        lines.append(f"{i}. {n.get('title')} at {n.get('company')} ({n.get('source')})\n"
                     f"   Stipend: {n.get('stipend')} | Apply by: {fmt_date(n.get('apply_by')) if n.get('apply_by') else 'Until filled'} | "
                     f"{n.get('work_mode')} {n.get('location')}\n   {n.get('apply_link')}")
    return "\n\n".join(lines)


# --------------------------------------------------------------------------- #
# Sender (Resend API only, no SMTP)
# --------------------------------------------------------------------------- #

def send_email(to: list[str], subject: str, html_body: str, text_body: str) -> str:
    """Sends through Resend (RESEND_API_KEY / RESEND_FROM). Returns the Resend email id."""
    return send_mail(to, subject, html_body, text_body)["id"]


def _log(selection_id, typ, to, subject, count, status, message_id=None, error=None):
    get_db().mail_logs.insert_one({
        "selection": selection_id, "type": typ, "to": to, "subject": subject, "hackathonCount": count,
        "status": status, "messageId": message_id, "error": error, "createdAt": utcnow(),
    })


# --------------------------------------------------------------------------- #
# Digest (Top 5 -> students)
# --------------------------------------------------------------------------- #

def send_selection_digest(selection: dict, typ: str = "scheduled", to: list[str] | None = None) -> dict:
    """
    Sends the Top-5 mail to STUDENT_EMAILS: section 1 hackathons, section 2 HOD-approved internships.
    Hackathons and internships whose last date has passed are dropped.
    """
    from services.internship_store import approved_internships
    to = to or settings.student_emails
    now = datetime.now(timezone.utc)
    live = [h for h in selection.get("hackathons", []) if not to_date(h.get("deadline")) or to_date(h.get("deadline")) >= now]
    interns = approved_internships()
    is_test = typ == "test"
    subject = f"{'[TEST] ' if is_test else ''}HackDrishti: Top {len(live)} Live Hackathons for you"
    if interns:
        subject = (f"{'[TEST] ' if is_test else ''}HackDrishti: " + (f"Top {len(live)} Hackathons + " if live else "")
                   + f"Top {len(interns)} Internships for you")

    if not live and not interns:
        _log(selection["_id"], typ, to, subject, 0, "skipped", error="All selected hackathons have ended")
        return {"status": "skipped", "reason": "All selected hackathons have ended. Ask Admin to send a new Top 5."}
    if not to:
        raise RuntimeError("STUDENT_EMAILS is empty")
    try:
        mid = send_email(to, subject, build_top5_html(live, is_test, interns), build_top5_text(live, interns))
    except Exception as e:
        _log(selection["_id"], typ, to, subject, len(live), "failed", error=str(e))
        raise
    _log(selection["_id"], typ, to, subject, len(live), "sent", message_id=mid)
    if not is_test:
        get_db().selections.update_one({"_id": selection["_id"]}, {"$set": {"lastSentAt": utcnow()}, "$inc": {"sendCount": 1}})
        get_db().internship_selections.update_many({"_id": {"$in": [n["_id"] for n in interns]}},
                                                   {"$set": {"lastSentAt": utcnow()}, "$inc": {"sendCount": 1}})
    return {"status": "sent", "to": to, "count": len(live), "internshipCount": len(interns), "messageId": mid}


def send_scheduled_digest() -> dict:
    """Called by APScheduler every Monday & Thursday at 10:00 AM."""
    sel = get_db().selections.find_one({"status": "approved"}, sort=[("approvedAt", -1)])
    if not sel:
        from services.internship_store import approved_internships
        if approved_internships():      # no approved hackathons, but the internships can still go out
            sel = {"_id": None, "hackathons": []}
    if not sel:
        log.info("[digest] no approved selection, nothing to send")
        return {"status": "skipped", "reason": "No approved selection"}
    r = send_selection_digest(sel, "scheduled")
    log.info("[digest] scheduled send -> %s", r["status"])
    return r


def notify_hod(selection: dict) -> None:
    if not settings.hod_email:
        return
    hs = selection.get("hackathons", [])
    subject = f"HackDrishti: New Top {len(hs)} waiting for your approval"
    body = (f'<div style="font-family:Segoe UI,Arial,sans-serif"><p>Admin has sent a new Top {len(hs)} list for approval.</p>'
            f'<p><a href="{_esc(settings.frontend_url)}/hod" style="background:#4f46e5;color:#fff;padding:10px 16px;'
            f'border-radius:8px;text-decoration:none;font-weight:700">Open HOD Panel</a></p></div>' + build_top5_html(hs))
    try:
        mid = send_email([settings.hod_email], subject, body, build_top5_text(hs))
        _log(selection["_id"], "hod-notify", [settings.hod_email], subject, len(hs), "sent", message_id=mid)
    except Exception as e:  # noqa: BLE001
        log.warning("[digest] HOD notify failed: %s", e)
        _log(selection["_id"], "hod-notify", [settings.hod_email], subject, len(hs), "failed", error=str(e))


def notify_hod_internships(internships: list[dict]) -> None:
    """Tells the HOD that the Admin sent internships for approval."""
    if not settings.hod_email:
        return
    subject = f"HackDrishti: {len(internships)} internships waiting for your approval"
    body = (f'<div style="font-family:Segoe UI,Arial,sans-serif"><p>Admin has sent {len(internships)} internships for approval.</p>'
            f'<p><a href="{_esc(settings.frontend_url)}/hod" style="background:#4f46e5;color:#fff;padding:10px 16px;'
            f'border-radius:8px;text-decoration:none;font-weight:700">Open HOD Panel</a></p></div>'
            + build_top5_html([], False, internships, "Waiting for HOD approval"))
    try:
        mid = send_email([settings.hod_email], subject, body, build_top5_text([], internships))
        _log(None, "hod-notify", [settings.hod_email], subject, 0, "sent", message_id=mid)
    except Exception as e:  # noqa: BLE001
        log.warning("[digest] HOD internship notify failed: %s", e)
        _log(None, "hod-notify", [settings.hod_email], subject, 0, "failed", error=str(e))
