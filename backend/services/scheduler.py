"""APScheduler jobs: 6-hourly live refresh + Monday & Thursday 10:00 AM Top-5 mail."""
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from config import settings
from services.email_service import send_scheduled_digest
from services.hackathon_store import refresh_hackathons
from services.internship_store import refresh_internships

log = logging.getLogger("hackdrishti.scheduler")
scheduler = BackgroundScheduler(timezone=settings.timezone)


def _refresh_job():
    try:
        refresh_hackathons("cron")
    except Exception as e:  # noqa: BLE001
        log.error("[cron] refresh failed: %s", e)


def _internship_job():
    try:
        refresh_internships("cron")
    except Exception as e:  # noqa: BLE001
        log.error("[cron] internship refresh failed: %s", e)


def _mail_job():
    try:
        send_scheduled_digest()
    except Exception as e:  # noqa: BLE001
        log.error("[cron] digest failed: %s", e)


def start_scheduler() -> None:
    scheduler.add_job(_refresh_job, IntervalTrigger(hours=settings.refresh_hours), id="hackathon-refresh",
                      max_instances=1, coalesce=True, replace_existing=True)
    scheduler.add_job(_internship_job, IntervalTrigger(hours=settings.refresh_hours), id="internship-refresh",
                      max_instances=1, coalesce=True, replace_existing=True)
    scheduler.add_job(_mail_job, CronTrigger(day_of_week=settings.mail_days, hour=settings.mail_hour,
                                             minute=settings.mail_minute, timezone=settings.timezone),
                      id="top5-digest", max_instances=1, coalesce=True, misfire_grace_time=3600, replace_existing=True)
    scheduler.start()
    for job in scheduler.get_jobs():
        log.info("[cron] %s next run: %s", job.id, job.next_run_time)


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
