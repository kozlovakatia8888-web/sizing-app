"""Тесты отправки email (ТЗ п. 3.10)."""
import pytest
from unittest.mock import MagicMock, patch
from sizing_app.services import email_service


def _cfg_get_side_effect(section, key, fallback=None):
    cfg = {
        ("email", "smtp_server"): "smtp.test.com",
        ("email", "smtp_port"): 587,
        ("email", "sender"): "test@test.com",
        ("email", "sender_name"): "Test",
        ("email", "password"): "1234567890123456",
        ("email", "use_tls"): True,
    }
    return cfg.get((section, key), fallback)


@patch("smtplib.SMTP")
def test_send_report_success(mock_smtp, monkeypatch):
    mock_server = MagicMock()
    mock_smtp.return_value = mock_server
    monkeypatch.setattr(
        "sizing_app.services.email_service.config.get",
        _cfg_get_side_effect,
    )

    ok, msg = email_service.send_report(
        recipient="user@test.com",
        subject="Test",
        body="Body",
    )
    assert ok is True
    mock_server.login.assert_called_once()
    mock_server.sendmail.assert_called_once()
    mock_server.quit.assert_called_once()


def test_invalid_recipient(monkeypatch):
    monkeypatch.setattr(
        "sizing_app.services.email_service.config.get",
        _cfg_get_side_effect,
    )
    ok, msg = email_service.send_report(
        recipient="not-an-email", subject="T", body="B",
    )
    assert ok is False
    assert "не похож на email" in msg


def test_missing_config(monkeypatch):
    monkeypatch.setattr(
        "sizing_app.services.email_service.config.get",
        lambda *a, **kw: "",
    )
    ok, msg = email_service.send_report(
        recipient="user@test.com", subject="T", body="B",
    )
    assert ok is False
    assert "SMTP" in msg