"""Sends email through the Resend API (https://resend.com). Needs RESEND_API_KEY."""
import os

import resend
from dotenv import load_dotenv

load_dotenv()

RESEND_FROM = os.getenv("RESEND_FROM") or "HackDrishti <onboarding@resend.dev>"


def resend_enabled() -> bool:
    return bool(os.getenv("RESEND_API_KEY"))


def send_via_resend(to: list[str], subject: str, html_body: str, text_body: str) -> str:
    """Sends one email and returns the Resend email id."""
    api_key = os.getenv("RESEND_API_KEY")
    if not api_key:
        raise RuntimeError("RESEND_API_KEY is not set")
    if not to:
        raise RuntimeError("No recipients")
    resend.api_key = api_key
    r = resend.Emails.send({"from": RESEND_FROM, "to": list(to), "subject": subject, "html": html_body, "text": text_body})
    return (r or {}).get("id", "")
