"""Тесты конфигурации (ТЗ п. 5.3)."""
import pytest
from sizing_app import config


def test_get_int_returns_fallback_on_bad_value(monkeypatch):
    monkeypatch.setattr(
        config._config, "get", lambda s, k: "not-a-number"
    )
    assert config.get_int("email", "smtp_port", 587) == 587


def test_get_bool_returns_fallback_on_bad_value(monkeypatch):
    monkeypatch.setattr(
        config._config, "get", lambda s, k: "maybe"
    )
    assert config.get_bool("email", "use_tls", True) is True


def test_validate_config_returns_warnings_when_no_ai(monkeypatch):
    monkeypatch.setattr(
        config, "get", lambda s, k, d=None: {
            ("database", "path"): "sizing.db",
            ("ai", "provider"): "none",
        }.get((s, k), d)
    )
    errors, warnings = config.validate_config()
    assert errors == []
    assert any("ai" in w.lower() or "ИИ" in w for w in warnings)


def test_validate_config_errors_when_no_database(monkeypatch):
    monkeypatch.setattr(
        config, "get", lambda s, k, d=None: {
            ("database", "path"): "",
        }.get((s, k), d)
    )
    monkeypatch.setattr(
        config._config, "has_section", lambda s: s == "database"
    )
    errors, _ = config.validate_config()
    assert any("path" in e for e in errors)