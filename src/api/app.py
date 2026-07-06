from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from src.api.routes import router
from src.config.settings import Settings, load_settings
from src.core.logging_config import RequestLoggingMiddleware, configure_logging
from src.core.scheduler import TrackingScheduler
from src.database.session import Database, create_database, get_session
from src.services.background_tracker import BackgroundPriceTracker
from src.services.email import EmailAlertService, EmailSender, SMTPConfig


def create_app(
    settings: Settings | None = None,
    routers: Sequence[APIRouter] | None = None,
) -> FastAPI:
    database: Database | None = None
    scheduler: TrackingScheduler | None = None

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        nonlocal database, scheduler

        resolved_settings = settings or load_settings()
        configure_logging(resolved_settings)
        logger_context = {
            "database_path": str(resolved_settings.database.path),
            "tracking_interval_seconds": resolved_settings.tracking.interval_seconds,
            "tracking_concurrency": resolved_settings.tracking.concurrency,
            "email_enabled": resolved_settings.email.enabled,
        }

        logger.info("LootBezos startup started", **logger_context)
        database = create_database(str(resolved_settings.database.path))

        await database.create_tables()
        await database.validate_tables()
        app.dependency_overrides[get_session] = database.get_session
        logger.info("Database initialized", database_path=str(resolved_settings.database.path))

        email_sender = EmailSender(
            smtp_config=SMTPConfig(
                host=resolved_settings.email.smtp.host,
                port=resolved_settings.email.smtp.port,
                username=resolved_settings.email.smtp.username,
                password=resolved_settings.email.smtp.password,
                use_tls=resolved_settings.email.smtp.use_tls,
                from_address=resolved_settings.email.smtp.from_address,
            ),
            template_dir=resolved_settings.email.template_dir,
        )
        email_alert_service = EmailAlertService(
            sender=email_sender,
            recipient=resolved_settings.email.recipient,
            enabled=resolved_settings.email.enabled,
        )
        tracker = BackgroundPriceTracker(
            session_maker=database.session_maker,
            timeout_seconds=resolved_settings.http.timeout_seconds,
            email_alert_service=email_alert_service,
        )
        scheduler = TrackingScheduler(
            tracking_job=tracker.run_once,
            interval_seconds=resolved_settings.tracking.interval_seconds,
        )
        scheduler.start()
        logger.info("LootBezos startup completed", **logger_context)

        try:
            yield
        finally:
            logger.info("LootBezos shutdown started")
            if scheduler is not None:
                scheduler.shutdown()

            app.dependency_overrides.pop(get_session, None)

            if database is not None:
                await database.dispose()
                logger.info("Database disposed")

            logger.info("LootBezos shutdown completed")

    app = FastAPI(title="LootBezos", lifespan=lifespan)

    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=(),
        allow_credentials=False,
        allow_methods=("GET", "POST", "DELETE"),
        allow_headers=("Authorization", "Content-Type"),
    )

    for api_router in routers or (router,):
        app.include_router(api_router)

    return app


app = create_app()
