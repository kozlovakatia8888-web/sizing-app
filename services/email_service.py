"""Сервис отправки email с вложением"""
import os
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

from sizing_app import config


def _clean_password(pwd: str) -> str:
    """Gmail app password приходит с пробелами, убираем их."""
    return "".join(pwd.split()) if pwd else ""


def send_report(
    recipient: str,
    subject: str,
    body: str,
    attachment_path: str = None,
) -> tuple[bool, str]:
    """
    Отправляет email с вложением.
    Возвращает (успех, сообщение).
    """
    server_addr = config.get("email", "smtp_server", "") or ""
    port = config.get_int("email", "smtp_port", 587)
    sender = config.get("email", "sender", "") or ""
    sender_name = config.get("email", "sender_name", "Sizing App") or "Sizing App"
    password = _clean_password(config.get("email", "password", "") or "")
    use_tls = config.get_bool("email", "use_tls", True)

    # ---- Валидация ----
    if not server_addr or not sender or not password:
        return False, (
            "Не заданы параметры SMTP.\n"
            "Откройте config.ini и заполните:\n"
            "  smtp_server, sender, password"
        )

    if len(password) != 16:
        return False, (
            f"Пароль приложения содержит {len(password)} символов, ожидается 16.\n"
            "Скорее всего, в config.ini остались пробелы в пароле.\n"
            "Проверьте строку password: должно быть 16 символов без пробелов.\n\n"
            "Как создать пароль приложения Gmail:\n"
            "https://myaccount.google.com/apppasswords"
        )

    # ---- Формируем письмо ----
    msg = MIMEMultipart()
    msg["From"] = f"{sender_name} <{sender}>"
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    if attachment_path and os.path.exists(attachment_path):
        with open(attachment_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
            encoders.encode_base64(part)
            filename = os.path.basename(attachment_path)
            part.add_header("Content-Disposition",
                            f'attachment; filename="{filename}"')
            msg.attach(part)

    # ---- Отправка ----
    # Сначала пытаемся через выбранный порт/TLS
    errors = []

    # Попытка 1: указанный порт (по умолчанию 587 + STARTTLS)
    try:
        if port == 465:
            context = ssl.create_default_context()
            server = smtplib.SMTP_SSL(server_addr, 465, timeout=20, context=context)
        else:
            server = smtplib.SMTP(server_addr, port, timeout=20)
            server.ehlo()
            if use_tls:
                server.starttls(context=ssl.create_default_context())
                server.ehlo()

        server.login(sender, password)
        server.sendmail(sender, [recipient], msg.as_string())
        server.quit()
        return True, f"Отчёт отправлен на {recipient}"
    except smtplib.SMTPAuthenticationError as e:
        return False, (
            "Ошибка аутентификации SMTP (неверный логин/пароль).\n\n"
            "Проверьте:\n"
            "• включена двухфакторная аутентификация в Google;\n"
            "• создан пароль приложения (16 символов без пробелов);\n"
            "• пароль в config.ini — без пробелов.\n\n"
            f"Подробности: {e}"
        )
    except (smtplib.SMTPException, OSError) as e:
        errors.append(f"Порт {port} ({'STARTTLS' if use_tls else 'plain'}): {e}")

    # Попытка 2 (fallback): 465 SSL
    if port != 465:
        try:
            context = ssl.create_default_context()
            server = smtplib.SMTP_SSL(server_addr, 465, timeout=20, context=context)
            server.login(sender, password)
            server.sendmail(sender, [recipient], msg.as_string())
            server.quit()
            return True, f"Отчёт отправлен на {recipient} (через порт 465/SSL)"
        except smtplib.SMTPAuthenticationError as e:
            return False, (
                "Ошибка аутентификации SMTP (неверный логин/пароль).\n\n"
                "Проверьте пароль приложения Gmail.\n"
                f"Подробности: {e}"
            )
        except Exception as e:
            errors.append(f"Порт 465 (SSL): {e}")

    # Обе попытки провалились
    err_text = "\n".join(f"• {e}" for e in errors)
    return False, (
        "Не удалось подключиться к SMTP-серверу.\n\n"
        f"{err_text}\n\n"
        "Возможные причины:\n"
        "• блокировка порта 587/465 антивирусом или корпоративной сетью;\n"
        "• прокси/файрвол;\n"
        "• VPN.\n\n"
        "Попробуйте: отключить VPN, разрешить python.exe в брандмауэре,\n"
        "или сменить smtp_port в config.ini на 465."
    )