"""
Scheduler - Runs the stock scan every morning at 8 AM Eastern.
"""

import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from .config import settings
from .scanner.engine import run_full_scan

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


def setup_scheduler():
    """Configure the daily scan job."""
    trigger = CronTrigger(
        hour=settings.scan_hour,
        minute=settings.scan_minute,
        timezone=settings.scan_timezone,
    )

    scheduler.add_job(
        run_full_scan,
        trigger=trigger,
        id="daily_scan",
        name="Daily Stock Scan",
        replace_existing=True,
        misfire_grace_time=3600,  # Allow up to 1 hour late
    )

    logger.info(
        f"Scheduled daily scan at {settings.scan_hour}:{settings.scan_minute:02d} "
        f"{settings.scan_timezone}"
    )


def start_scheduler():
    """Start the scheduler."""
    setup_scheduler()
    scheduler.start()
    logger.info("Scheduler started")


def stop_scheduler():
    """Stop the scheduler."""
    scheduler.shutdown()
    logger.info("Scheduler stopped")
