"""All settings come from environment variables (.env)."""
import os

from dotenv import load_dotenv

load_dotenv()


def _list(v: str | None) -> list[str]:
    return [s.strip() for s in (v or "").split(",") if s.strip()]


class Settings:
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
    mongo_uri = os.getenv("MONGODB_URI", "")
    mongo_db = os.getenv("MONGODB_DB", "hackdrishti")

    admin_key = os.getenv("ADMIN_KEY", "")
    hod_key = os.getenv("HOD_KEY", "")
    hod_email = os.getenv("HOD_EMAIL", "")
    student_emails = _list(os.getenv("STUDENT_EMAILS"))
    college_email_domain = os.getenv("COLLEGE_EMAIL_DOMAIN", "").lower().strip()

    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_port = int(os.getenv("SMTP_PORT", "465"))
    smtp_use_ssl = os.getenv("SMTP_USE_SSL", "true").lower() == "true"
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "")
    mail_from = os.getenv("MAIL_FROM") or os.getenv("SMTP_USER", "")

    timezone = os.getenv("TIMEZONE", "Asia/Kolkata")
    refresh_hours = int(os.getenv("REFRESH_HOURS", "6"))
    mail_days = os.getenv("MAIL_DAYS", "mon,thu")          # Monday & Thursday
    mail_hour = int(os.getenv("MAIL_HOUR", "10"))           # 10:00 AM
    mail_minute = int(os.getenv("MAIL_MINUTE", "0"))


settings = Settings()


def check_settings() -> None:
    missing = [k for k, v in {
        "MONGODB_URI": settings.mongo_uri, "ADMIN_KEY": settings.admin_key, "HOD_KEY": settings.hod_key,
        "HOD_EMAIL": settings.hod_email, "STUDENT_EMAILS": settings.student_emails,
    }.items() if not v]
    if missing:
        raise SystemExit(f"Missing required env vars: {', '.join(missing)} (copy .env.example to .env)")
    if not os.getenv("RESEND_API_KEY") and not (settings.smtp_host and settings.smtp_user and settings.smtp_pass):
        print("[config] RESEND_API_KEY not set: emails will fail until you configure it.")
