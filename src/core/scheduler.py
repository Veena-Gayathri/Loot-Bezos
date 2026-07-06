from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger


TrackingJob = Callable[[], Awaitable[None]]


class TrackingScheduler:
    def __init__(self, tracking_job: TrackingJob, interval_seconds: int) -> None:
        self._tracking_job = tracking_job
        self._interval_seconds = interval_seconds
        self._scheduler: AsyncIOScheduler | None = None

    def start(self) -> None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            logger.error(
                "Tracking scheduler was not started",
                reason="no_running_asyncio_event_loop",
                interval_seconds=self._interval_seconds,
            )
            return

        if self._scheduler is not None:
            logger.info(
                "Tracking scheduler already running",
                interval_seconds=self._interval_seconds,
                job_id="price_tracking_job",
            )
            return

        self._scheduler = AsyncIOScheduler(event_loop=loop)
        self._scheduler.add_job(
            self._run_tracking_job,
            trigger=IntervalTrigger(seconds=self._interval_seconds),
            id="price_tracking_job",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        self._scheduler.start()
        logger.info(
            "Tracking scheduler started",
            interval_seconds=self._interval_seconds,
            job_id="price_tracking_job",
        )

    def shutdown(self) -> None:
        if self._scheduler is not None and self._scheduler.running:
            self._scheduler.shutdown()
            logger.info("Tracking scheduler stopped", job_id="price_tracking_job")

    async def _run_tracking_job(self) -> None:
        logger.info("Scheduled tracking job started", job_id="price_tracking_job")

        try:
            await self._tracking_job()
        except Exception:
            logger.exception("Scheduled tracking job failed", job_id="price_tracking_job")
        else:
            logger.info("Scheduled tracking job finished", job_id="price_tracking_job")
