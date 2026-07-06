from __future__ import annotations

from typing import Any

from src.core.logging_config import configure_logging


def configure_logger(settings: Any) -> None:
    configure_logging(settings)
