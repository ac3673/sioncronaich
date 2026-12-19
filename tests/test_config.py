"""Tests for sioncronaich configuration (env vars + optional YAML file)."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from sioncronaich.config import (
    HostEmailSettings,
    Settings,
    configure_logging,
    load_settings,
    settings_for_host,
)


@pytest.fixture(autouse=True)
def _clear_discovery_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SIONCRONAICH_CONFIG_FILE", raising=False)


class TestDefaults:
    def test_db_defaults_to_none(self) -> None:
        assert load_settings().db is None

    def test_failures_only_defaults_to_false(self) -> None:
        assert load_settings().failures_only is False

    def test_root_path_default(self) -> None:
        assert load_settings().root_path == "/sioncronaich"

    def test_alert_cooldown_default(self) -> None:
        assert load_settings().alert_cooldown_minutes == 60

    def test_smtp_host_default(self) -> None:
        assert load_settings().smtp_host == "localhost"

    def test_smtp_from_resolves_hostname(self) -> None:
        assert load_settings().smtp_from.startswith("sioncronaich@")

    def test_alert_email_default_is_none(self) -> None:
        assert load_settings().alert_email is None


class TestEnvOverrides:
    def test_db_from_env(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("SIONCRONAICH_DB", str(tmp_path / "jobs.db"))
        assert load_settings().db == tmp_path / "jobs.db"

    def test_empty_env_var_falls_through_to_default(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("SIONCRONAICH_DB", "")
        assert load_settings().db is None

    def test_root_path_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("SIONCRONAICH_ROOT_PATH", "/monitoring")
        assert load_settings().root_path == "/monitoring"

    @pytest.mark.parametrize("value", ["1", "true", "yes", "TRUE", "YES", "True"])
    def test_failures_only_truthy(self, monkeypatch: pytest.MonkeyPatch, value: str) -> None:
        monkeypatch.setenv("SIONCRONAICH_FAILURES_ONLY", value)
        assert load_settings().failures_only is True

    @pytest.mark.parametrize("value", ["0", "false", "FALSE", "no"])
    def test_failures_only_falsy(self, monkeypatch: pytest.MonkeyPatch, value: str) -> None:
        monkeypatch.setenv("SIONCRONAICH_FAILURES_ONLY", value)
        assert load_settings().failures_only is False

    def test_smtp_port_coerced_from_string(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("SIONCRONAICH_SMTP_PORT", "587")
        assert load_settings().smtp_port == 587


# ---------------------------------------------------------------------------
# YAML config file
# ---------------------------------------------------------------------------


class TestYamlConfig:
    def _write(self, tmp_path: Path, body: str) -> Path:
        yaml_file = tmp_path / "config.yaml"
        yaml_file.write_text(body, encoding="utf-8")
        return yaml_file

    def test_loads_db_from_yaml(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        yaml_file = self._write(tmp_path, f"db: {tmp_path / 'jobs.db'}\n")
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        assert load_settings().db == tmp_path / "jobs.db"

    def test_loads_failures_only_from_yaml(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        yaml_file = self._write(tmp_path, "failures_only: true\n")
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        assert load_settings().failures_only is True

    def test_native_yaml_bool(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        yaml_file = self._write(tmp_path, "smtp_starttls: true\n")
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        assert load_settings().smtp_starttls is True

    def test_loads_smtp_settings_from_yaml(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        yaml_file = self._write(
            tmp_path,
            "smtp_host: mail.example.com\nsmtp_port: 587\nsmtp_from: bot@example.com\n",
        )
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        s = load_settings()
        assert s.smtp_host == "mail.example.com"
        assert s.smtp_port == 587
        assert s.smtp_from == "bot@example.com"

    def test_yaml_overrides_env(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        yaml_file = self._write(tmp_path, "root_path: /from-yaml\n")
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        monkeypatch.setenv("SIONCRONAICH_ROOT_PATH", "/from-env")
        assert load_settings().root_path == "/from-yaml"

    def test_env_fills_fields_absent_from_yaml(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        yaml_file = self._write(tmp_path, "root_path: /from-yaml\n")
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        monkeypatch.setenv("SIONCRONAICH_SMTP_HOST", "mail.env.example")
        s = load_settings()
        assert s.root_path == "/from-yaml"
        assert s.smtp_host == "mail.env.example"

    def test_missing_file_raises(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(tmp_path / "nonexistent.yaml"))
        with pytest.raises(FileNotFoundError, match="SIONCRONAICH_CONFIG_FILE"):
            load_settings()

    def test_empty_yaml_uses_defaults(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        yaml_file = self._write(tmp_path, "{}\n")
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        s = load_settings()
        assert s.db is None
        assert s.failures_only is False

    def test_unknown_yaml_keys_ignored(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        yaml_file = self._write(tmp_path, "root_path: /ok\nunknown_future_option: 42\n")
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        assert load_settings().root_path == "/ok"

    def test_non_mapping_yaml_raises(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        yaml_file = self._write(tmp_path, "- one\n- two\n")
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        with pytest.raises(ValueError, match="mapping at the top level"):
            load_settings()


class TestSettingsModel:
    def test_smtp_from_default_resolves_to_hostname(self) -> None:
        assert Settings().smtp_from.startswith("sioncronaich@")

    def test_smtp_from_explicit_value_preserved(self) -> None:
        assert Settings(smtp_from="alerts@foo").smtp_from == "alerts@foo"


# ---------------------------------------------------------------------------
# Per-host email overrides
# ---------------------------------------------------------------------------


class TestHostEmailSettings:
    def test_all_fields_optional(self) -> None:
        h = HostEmailSettings()
        assert h.alert_email is None
        assert h.smtp_host is None

    def test_explicit_field_set(self) -> None:
        h = HostEmailSettings(alert_email="ops@host.example", smtp_port=587)
        assert h.alert_email == "ops@host.example"
        assert h.smtp_port == 587

    def test_unknown_keys_ignored(self) -> None:
        h = HostEmailSettings(**{"alert_email": "a@b.com", "nonexistent": "x"})
        assert h.alert_email == "a@b.com"

    def test_exclude_unset_only_returns_explicit_fields(self) -> None:
        h = HostEmailSettings(smtp_host="mail.host.example")
        dumped = h.model_dump(exclude_unset=True)
        assert dumped == {"smtp_host": "mail.host.example"}


class TestSettingsForHost:
    def _base_settings(self, **kwargs) -> Settings:
        return Settings(
            alert_email="global@example.com",
            smtp_host="global.smtp",
            smtp_port=25,
            **kwargs,
        )

    def test_returns_same_object_when_host_absent(self) -> None:
        s = self._base_settings()
        assert settings_for_host(s, "unknown-host") is s

    def test_host_overrides_alert_email(self) -> None:
        s = self._base_settings(
            hosts={"web01": HostEmailSettings(alert_email="web01-ops@example.com")}
        )
        result = settings_for_host(s, "web01")
        assert result.alert_email == "web01-ops@example.com"

    def test_host_override_does_not_mutate_original(self) -> None:
        s = self._base_settings(
            hosts={"web01": HostEmailSettings(alert_email="web01-ops@example.com")}
        )
        settings_for_host(s, "web01")
        assert s.alert_email == "global@example.com"

    def test_non_overridden_fields_inherited_from_global(self) -> None:
        s = self._base_settings(
            hosts={"web01": HostEmailSettings(alert_email="web01-ops@example.com")}
        )
        result = settings_for_host(s, "web01")
        assert result.smtp_host == "global.smtp"
        assert result.smtp_port == 25

    def test_multiple_fields_overridden(self) -> None:
        s = self._base_settings(
            hosts={
                "db01": HostEmailSettings(
                    alert_email="db-ops@example.com",
                    smtp_host="smtp.db.example",
                    smtp_port=587,
                )
            }
        )
        result = settings_for_host(s, "db01")
        assert result.alert_email == "db-ops@example.com"
        assert result.smtp_host == "smtp.db.example"
        assert result.smtp_port == 587

    def test_different_hosts_get_their_own_overrides(self) -> None:
        s = self._base_settings(
            hosts={
                "host-a": HostEmailSettings(alert_email="a@example.com"),
                "host-b": HostEmailSettings(alert_email="b@example.com"),
            }
        )
        assert settings_for_host(s, "host-a").alert_email == "a@example.com"
        assert settings_for_host(s, "host-b").alert_email == "b@example.com"


class TestYamlHostOverrides:
    """YAML-level integration: hosts block parsed correctly by load_settings."""

    def _write(self, tmp_path, body: str):
        p = tmp_path / "config.yaml"
        p.write_text(body, encoding="utf-8")
        return p

    def test_loads_host_alert_email_from_yaml(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ) -> None:
        yaml_file = self._write(
            tmp_path,
            "alert_email: global@example.com\nhosts:\n  web01:\n    alert_email: web01@example.com\n",
        )
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        s = load_settings()
        assert s.hosts["web01"].alert_email == "web01@example.com"

    def test_host_override_resolved_via_settings_for_host(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ) -> None:
        yaml_file = self._write(
            tmp_path,
            (
                "alert_email: global@example.com\n"
                "smtp_host: global.smtp\n"
                "hosts:\n"
                "  cron-host:\n"
                "    alert_email: cron@example.com\n"
                "    smtp_host: cron.smtp\n"
            ),
        )
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        s = load_settings()
        result = settings_for_host(s, "cron-host")
        assert result.alert_email == "cron@example.com"
        assert result.smtp_host == "cron.smtp"

    def test_unknown_host_falls_back_to_global(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path
    ) -> None:
        yaml_file = self._write(
            tmp_path,
            "alert_email: global@example.com\nhosts:\n  web01:\n    alert_email: web01@example.com\n",
        )
        monkeypatch.setenv("SIONCRONAICH_CONFIG_FILE", str(yaml_file))
        s = load_settings()
        result = settings_for_host(s, "other-host")
        assert result.alert_email == "global@example.com"


class TestConfigureLogging:
    def test_falls_back_to_basicconfig_when_env_unset(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("LOG_CONFIG", raising=False)
        configure_logging()
        assert logging.getLogger().level != logging.NOTSET

    def test_loads_yaml_config_from_env(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        config_file = tmp_path / "logging.yaml"
        config_file.write_text(
            "version: 1\ndisable_existing_loggers: false\n",
            encoding="utf-8",
        )
        monkeypatch.setenv("LOG_CONFIG", str(config_file))
        configure_logging()

    def test_raises_if_log_config_file_missing(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setenv("LOG_CONFIG", str(tmp_path / "nonexistent.yaml"))
        with pytest.raises(FileNotFoundError, match="LOG_CONFIG"):
            configure_logging()
