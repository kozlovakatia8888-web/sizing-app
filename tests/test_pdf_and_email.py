"""Тесты сервисов PDF и Email (ТЗ п. 6.3)."""
import os
from unittest.mock import patch, MagicMock
from sizing_app.services import email_service, pdf_service

def test_pdf_generation(tmp_path):
    """PDF генерируется и файл существует."""
    path = tmp_path / "report.pdf"
    pdf_service.export_pdf(
        path=str(path),
        project_data={"project_name": "Test"},
        sizing_results=[{"device_model": "M1", "status": "Совместим"}],
        fluid_data={},
        extra_data={}
    )
    assert os.path.exists(path)
    assert os.path.getsize(path) > 0

@patch("smtplib.SMTP")
def test_email_send_mock(mock_smtp):
    """Email отправляется через мок SMTP."""
    mock_server = MagicMock()
    mock_smtp.return_value = mock_server
    
    # Мокаем конфиг
    with patch("sizing_app.config.get", side_effect=lambda s, k, d=None: {
        "smtp_server": "smtp.test.com", "smtp_port": 587,
        "sender": "test@test.com", "password": "1234567890123456",
        "sender_name": "Test", "use_tls": True
    }.get(k, d)):
        ok, msg = email_service.send_report(
            recipient="user@test.com",
            subject="Test",
            body="Test body"
        )
        assert ok is True
        mock_server.login.assert_called_once()
        mock_server.sendmail.assert_called_once()