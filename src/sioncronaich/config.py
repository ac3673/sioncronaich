"""Configuration for the sioncronaich server."""

from __future__ import annotations

import logging
import logging.config
import os
import socket
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class HostEmailSettings(BaseModel):
    """Per-host email setting overrides loaded from the YAML config file.

    Only fields that are *explicitly* set will override the global defaults;
    omitting a field leaves the global value in place.
    """

    model_config = ConfigDict(extra="ignore")

    alert_email: str | None = None
    alert_cooldown_minutes: int | None = None
    smtp_host: str | None = None
    smtp_port: int | None = None
    smtp_from: str | None = None
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_starttls: bool | None = None
    smtp_ssl: bool | None = None
    smtp_timeout: float | None = None


def _default_domain() -> str:
    fqdn = socket.getfqdn()
    _, _, domain = fqdn.partition(".")
    return domain or fqdn


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SIONCRONAICH_",
        env_ignore_empty=True,
        extra="ignore",
    )

    db: Path | None = None

    failures_only: bool = False
    root_path: str = "/sioncronaich"

    alert_email: str | None = None
    alert_cooldown_minutes: int = 60

    smtp_host: str = "localhost"
    smtp_port: int = 25
    smtp_from: str = Field(default_factory=lambda: f"sioncronaich@{_default_domain()}")
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_starttls: bool = False
    smtp_ssl: bool = False
    smtp_timeout: float = 10.0

    # Per-host email overrides (YAML only; keyed by hostname).
    hosts: dict[str, HostEmailSettings] = Field(default_factory=dict)


def settings_for_host(settings: Settings, hostname: str) -> Settings:
    """Return a copy of *settings* with per-host email overrides applied for *hostname*.

    If *hostname* is not listed in ``settings.hosts``, *settings* itself is returned
    unchanged (no copy is made).  Only fields explicitly present in the host block
    replace the global values; everything else is inherited as-is.
    """
    overrides = settings.hosts.get(hostname)
    if overrides is None:
        return settings
    return settings.model_copy(update=overrides.model_dump(exclude_unset=True))


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ValueError(
            f"YAML config at {path} must be a mapping at the top level, "
            f"got {type(data).__name__}"
        )
    return data


def load_settings() -> Settings:
    """Build a Settings instance, optionally seeded from the YAML file at
    ``SIONCRONAICH_CONFIG_FILE``; env vars fill the rest."""
    yaml_data: dict[str, Any] = {}

    yaml_path = os.environ.get("SIONCRONAICH_CONFIG_FILE")
    if yaml_path:
        path = Path(yaml_path)
        if not path.is_file():
            raise FileNotFoundError(
                f"SIONCRONAICH_CONFIG_FILE points to a non-existent file: {path}"
            )
        yaml_data = _load_yaml(path)

    return Settings(**yaml_data)


def configure_logging() -> None:
    """Configure logging from ``LOG_CONFIG`` (a YAML dictConfig), or a sane default."""
    log_config_path = os.environ.get("LOG_CONFIG")

    if log_config_path:
        path = Path(log_config_path)
        if not path.is_file():
            raise FileNotFoundError(f"LOG_CONFIG points to a non-existent file: {path}")
        with path.open(encoding="utf-8") as fh:
            config = yaml.safe_load(fh)
        logging.config.dictConfig(config)
    else:
        logging.basicConfig(
            format="%(asctime)s %(levelname)-8s %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
            level=logging.INFO,
        )
