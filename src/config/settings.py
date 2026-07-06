from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class TrackingSettings(BaseModel):
    interval_seconds: int = Field(gt=0)
    concurrency: int = Field(gt=0)


class HTTPSettings(BaseModel):
    timeout_seconds: float = Field(gt=0)
    retries: int = Field(ge=0)


class DatabaseSettings(BaseModel):
    path: Path


class LoggingSettings(BaseModel):
    level: str
    format: str
    file: Path
    rotation: str
    retention: str


class EmailSMTPSettings(BaseModel):
    host: str
    port: int = Field(gt=0, le=65535)
    username: str
    password: str
    use_tls: bool
    from_address: str


class EmailSettings(BaseModel):
    enabled: bool = False
    recipient: str
    template_dir: Path = Path("templates/email")
    smtp: EmailSMTPSettings


class APISettings(BaseModel):
    host: str
    port: int = Field(gt=0, le=65535)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_nested_delimiter="__",
        env_prefix="LOOTBEZOS_",
        extra="ignore",
    )

    tracking: TrackingSettings
    http: HTTPSettings
    database: DatabaseSettings
    logging: LoggingSettings
    email: EmailSettings
    api: APISettings


def load_settings(config_path: str | Path = "config.yaml") -> Settings:
    path = Path(config_path)
    config_data: dict[str, Any] = {}

    if path.exists():
        with path.open("r", encoding="utf-8") as config_file:
            config_data = yaml.safe_load(config_file) or {}

    return Settings(**_resolve_environment_placeholders(config_data))


def _resolve_environment_placeholders(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _resolve_environment_placeholders(item) for key, item in value.items()}

    if isinstance(value, list):
        return [_resolve_environment_placeholders(item) for item in value]

    if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
        return os.getenv(value[2:-1], value)

    return value
