"""
Sends every HackDrishti email through the Resend API (https://resend.com). No SMTP.

Env:
  RESEND_API_KEY      required. Resend > API Keys
  RESEND_FROM         sender on your verified domain, e.g. "HackDrishti <mail@yourdomain.com>".
                      Not set -> sends from onboarding@resend.dev, which Resend only delivers
                      to the Resend account owner, so mail goes only to RESEND_OWNER_EMAIL.
  RESEND_OWNER_EMAIL  the email your Resend account was created with (used when RESEND_FROM is not set)
"""
import logging
import os

import resend
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger("hackdrishti.resend")

DEFAULT_FROM = "HackDrishti <onboarding@resend.dev>"
MSG_BAD_KEY = "RESEND_API_KEY galat hai, Resend > API Keys se nayi banao"
MSG_OWNER_ONLY = "Domain verify nahi hai, isliye sirf owner ko gaya"


class MailError(Exception):
    """Mail could not be sent. `message` is safe to show to the user."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def resend_enabled() -> bool:
    return bool(os.getenv("RESEND_API_KEY", "").strip())


def env_list(name: str) -> list[str]:
    return [s.strip() for s in os.getenv(name, "").split(",") if s.strip()]


def send_mail(to: list[str], subject: str, html_body: str, text_body: str) -> dict:
    """
    Sends one email. Returns {"id", "to", "from", "ownerOnly", "note"}.
    Raises MailError with a clear message (bad key, missing env, Resend refusal).
    """
    api_key = os.getenv("RESEND_API_KEY", "").strip()
    if not api_key:
        raise MailError(MSG_BAD_KEY, 401)

    sender = os.getenv("RESEND_FROM", "").strip()
    owner_only = not sender
    note = None
    if owner_only:
        owner = os.getenv("RESEND_OWNER_EMAIL", "").strip()
        if not owner:
            raise MailError("RESEND_FROM set nahi hai, isliye mail sirf Resend account owner ko ja sakta hai. "
                            "Render me RESEND_OWNER_EMAIL (jis email se Resend account banaya) daalo, "
                            "ya domain verify karke RESEND_FROM daalo.")
        sender, to, note = DEFAULT_FROM, [owner], MSG_OWNER_ONLY
    to = [t for t in to if t]
    if not to:
        raise MailError("Koi recipient nahi hai. HOD_EMAIL / STUDENT_EMAILS env check karo.")

    resend.api_key = api_key
    try:
        r = resend.Emails.send({"from": sender, "to": list(to), "subject": subject, "html": html_body, "text": text_body})
    except (resend.exceptions.InvalidApiKeyError, resend.exceptions.MissingApiKeyError) as e:
        log.warning("[resend] bad api key: %s", e)
        raise MailError(MSG_BAD_KEY, 401) from e
    except resend.exceptions.RateLimitError as e:
        raise MailError("Thoda ruk ke try karo, bahut baar try kar liya", 429) from e
    except resend.exceptions.ResendError as e:
        text = str(e)
        low = text.lower()
        if "testing emails" in low or "verify a domain" in low or "domain is not verified" in low:
            raise MailError("Domain verify nahi hai. RESEND_FROM hata do (tab mail sirf owner ko jayega) "
                            "ya Resend > Domains me domain verify karo. Resend: " + text, 403) from e
        if "api key" in low or str(getattr(e, "code", "")) in ("401", "403") and "domain" not in low:
            raise MailError(MSG_BAD_KEY, 401) from e
        raise MailError(f"Resend ne mail reject kiya: {text}", 502) from e
    return {"id": (r or {}).get("id", ""), "to": list(to), "from": sender, "ownerOnly": owner_only, "note": note}


def send_via_resend(to: list[str], subject: str, html_body: str, text_body: str) -> str:
    """Same as send_mail, returns only the Resend email id."""
    return send_mail(to, subject, html_body, text_body)["id"]
