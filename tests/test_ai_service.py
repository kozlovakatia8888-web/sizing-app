"""Тесты ИИ-сервиса (моки GigaChat)."""
import pytest
from unittest.mock import MagicMock, patch
from sizing_app.services.ai_service import AIService


def test_not_configured_without_key(monkeypatch):
    monkeypatch.setattr(
        "sizing_app.services.ai_service.config.get",
        lambda s, k, d=None: {
            "provider": "gigachat", "api_key": "", "model": "GigaChat-2",
        }.get(k, d),
    )
    svc = AIService()
    ok, msg = svc.is_configured()
    assert ok is False
    assert "api_key" in msg


def test_placeholder_key_detected(monkeypatch):
    monkeypatch.setattr(
        "sizing_app.services.ai_service.config.get",
        lambda s, k, d=None: {
            "provider": "gigachat",
            "api_key": "YOUR_GIGACHAT_API_KEY",
            "model": "GigaChat-2",
        }.get(k, d),
    )
    svc = AIService()
    ok, msg = svc.is_configured()
    assert ok is False
    assert "плейсхолдер" in msg.lower() or "your_" in msg.lower()


@patch("gigachat.GigaChat")
def test_ask_returns_answer(mock_gigachat, monkeypatch):
    monkeypatch.setattr(
        "sizing_app.services.ai_service.config.get",
        lambda s, k, d=None: {
            "provider": "gigachat",
            "api_key": "real-key",
            "model": "GigaChat-2",
            "temperature": "0.3",
            "max_tokens": 2048,
        }.get(k, d),
    )
    mock_client = MagicMock()
    mock_client.chat.return_value = MagicMock(
        choices=[MagicMock(message=MagicMock(content="Ответ ИИ"))]
    )
    mock_gigachat.return_value = mock_client

    svc = AIService()
    ok, answer = svc.ask("Вопрос", system="Промпт")
    assert ok is True
    assert answer == "Ответ ИИ"


def test_ask_failure_returns_error(monkeypatch):
    monkeypatch.setattr(
        "sizing_app.services.ai_service.config.get",
        lambda s, k, d=None: {
            "provider": "gigachat", "api_key": "real",
            "model": "GigaChat-2", "temperature": "0.3",
        }.get(k, d),
    )
    svc = AIService()
    svc._client = MagicMock()
    svc._client.chat.side_effect = RuntimeError("timeout")

    ok, answer = svc.ask("Вопрос")
    assert ok is False
    assert "timeout" in answer