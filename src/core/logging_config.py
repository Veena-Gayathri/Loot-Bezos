from __future__ import annotations

import logging
import sys
import time
from contextvars import ContextVar
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import Request, Response
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint


request_id_context: ContextVar[str] = ContextVar("request_id", default="-")


def _get_setting(settings: Any, key: str, default: Any) -> Any:
    if isinstance(settings, dict):
        return settings.get(key, default)

    return getattr(settings, key, default)


def _get_logging_setting(settings: Any, key: str, default: Any) -> Any:
    logging_settings = _get_setting(settings, "logging", {})
    return _get_setting(logging_settings, key, default)


def _inject_request_id(record: dict[str, Any]) -> None:
    record["extra"]["request_id"] = request_id_context.get()


class _InterceptHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        try:
            level: str | int = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        logger.opt(depth=6, exception=record.exc_info).log(level, record.getMessage())


def configure_logging(settings: Any) -> None:
    log_file = Path(_get_logging_setting(settings, "file", "logs/lootbezos.log"))
    log_level = str(_get_logging_setting(settings, "level", "INFO")).upper()
    log_format = str(_get_logging_setting(settings, "format", "json")).lower()
    rotation = _get_logging_setting(settings, "rotation", "10 MB")
    retention = _get_logging_setting(settings, "retention", "30 days")
    serialize = log_format == "json"

    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger.remove()
    logger.configure(patcher=_inject_request_id)

    formatted_log = (
        "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | request_id={extra[request_id]} | "
        "{name}:{function}:{line} | {message}"
    )

    logger.add(
        sys.stderr,
        level=log_level,
        format=formatted_log,
        serialize=serialize,
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )
    logger.add(
        log_file,
        level=log_level,
        format=formatted_log,
        serialize=serialize,
        rotation=rotation,
        retention=retention,
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )

    logging.basicConfig(handlers=[_InterceptHandler()], level=log_level, force=True)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid4()))
        token = request_id_context.set(request_id)
        started_at = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception:
            latency_ms = (time.perf_counter() - started_at) * 1000
            logger.exception(
                "API request failed",
                method=request.method,
                path=request.url.path,
                latency_ms=round(latency_ms, 2),
            )
            raise
        else:
            latency_ms = (time.perf_counter() - started_at) * 1000
            response.headers["X-Request-ID"] = request_id
            logger.info(
                "API request completed",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                latency_ms=round(latency_ms, 2),
            )
            return response
        finally:
            request_id_context.reset(token)
