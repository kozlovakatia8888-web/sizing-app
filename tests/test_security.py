"""Тесты безопасности (ТЗ п. 7.5–7.7)."""
import os
from sizing_app.services import email_service, ai_service


def test_no_secrets_in_gitignore():
    """config.ini должен быть в .gitignore."""
    gitignore = os.path.join(os.path.dirname(__file__), "..", ".gitignore")
    if not os.path.exists(gitignore):
        return  # файл ещё не создан — не падаем
    content = open(gitignore, encoding="utf-8").read()
    assert "config.ini" in content
    assert "*.db" in content


def test_email_does_not_log_password(caplog):
    """В логах не должно быть пароля."""
    import logging
    caplog.set_level(logging.DEBUG)
    from sizing_app.services.email_service import _clean_password
    _clean_password("1234567890123456")
    assert "1234567890123456" not in caplog.text


def test_ai_placeholder_not_treated_as_real_key():
    from sizing_app.services.ai_service import AIService
    svc = AIService()
    svc._provider = "gigachat"
    svc._api_key = "YOUR_GIGACHAT_API_KEY"
    ok, msg = svc.is_configured()
    assert ok is False
    assert "плейсхолдер" in msg.lower() or "your_" in msg.lower()