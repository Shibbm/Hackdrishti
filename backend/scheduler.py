"""HOD approval mail: every Wednesday & Friday at 12:00 PM (Asia/Kolkata)."""
import logging

from apscheduler.schedulers.background import BackgroundScheduler

from email_service import get_top5_upcoming, send_hod_mail

log = logging.getLogger("hackdrishti.approval_scheduler")
approval_scheduler = BackgroundScheduler(timezone="Asia/Kolkata")


def hod_mail_job() -> None:
    try:
        r = send_hod_mail(get_top5_upcoming())
        log.info("[approval-cron] HOD mail -> %s", r.get("status"))
    except Exception as e:  # noqa: BLE001
        log.error("[approval-cron] HOD mail failed: %s", e)


def start_approval_scheduler() -> None:
    if approval_scheduler.running:
        return
    approval_scheduler.add_job(hod_mail_job, "cron", day_of_week="wed,fri", hour=12, minute=0,
                               id="hod-approval-mail", max_instances=1, coalesce=True,
                               misfire_grace_time=3600, replace_existing=True)
    approval_scheduler.start()
    for job in approval_scheduler.get_jobs():
        log.info("[approval-cron] %s next run: %s", job.id, job.next_run_time)


def stop_approval_scheduler() -> None:
    if approval_scheduler.running:
        approval_scheduler.shutdown(wait=False)
