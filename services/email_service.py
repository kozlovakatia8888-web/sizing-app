"""Сервис отправки email с вложением (ТЗ п. 3.10)."""

import os
import re
import smtplib
import ssl
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from sizing_app import config


# Простая проверка формата адреса — не RFC-полная,
# но отсекает явный мусор и опечатки вроде "user@".
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _clean_password(pwd: str) -> str:
    """Gmail app password приходит с пробелами, убираем их."""
    return "".join(pwd.split()) if pwd else ""


def _validate_recipient(recipient: str) -> str | None:
    """Возвращает текст ошибки или None, если адрес похож на email."""
    if not recipient or not recipient.strip():
        return "Не задан адрес получателя."
    if not _EMAIL_RE.match(recipient.strip()):
        return (
            f"Адрес «{recipient}» не похож на email.\n"
            "Ожидается формат: user@example.com"
        )
    return None


def is_configured() -> tuple[bool, str]:
    """Проверяет настройки SMTP. Возвращает (готовность, сообщение)."""
    server = config.get("email", "smtp_server", "") or ""
    sender = config.get("email", "sender", "") or ""
    password = _clean_password(
        config.get("email", "password", "") or ""
    )

    if not server or not sender or not password:
        return False, (
            "Не заданы параметры SMTP.\n"
            "Откройте config.ini и заполните секцию [email]:\n"
            "  smtp_server, smtp_port, sender, password"
        )
    if "your_" in sender.lower() or "your_" in password.lower():
        return False, (
            "В config.ini остались плейсхолдеры из "
            "config.example.ini.\nЗаполните [email].sender и "
            "[email].password реальными значениями."
        )
    if not _EMAIL_RE.match(sender):
        return False, (
            f"[email].sender = {sender!r} не похож на email."
        )
    return True, "SMTP настроен"


def _build_message(
    sender: str,
    sender_name: str,
    recipient: str,
    subject: str,
    body: str,
    attachment_path: str | None,
) -> MIMEMultipart:
    msg = MIMEMultipart()
    msg["From"] = f"{sender_name} <{sender}>" if sender_name else sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    if attachment_path and os.path.exists(attachment_path):
        with open(attachment_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
            encoders.encode_base64(part)
            filename = os.path.basename(attachment_path)
            part.add_header(
                "Content-Disposition",
                f'attachment; filename="{filename}"',
            )
            msg.attach(part)

    return msg


def _try_send(
    server_addr: str,
    port: int,
    use_tls: bool,
    sender: str,
    password: str,
    recipient: str,
    message_str: str,
) -> tuple[bool, str]:
    """Одна попытка соединения + отправки.

    Гарантирует закрытие соединения в finally (ТЗ п. 3.10).
    """
    server = None
    try:
        if port == 465:
            context = ssl.create_default_context()
            server = smtplib.SMTP_SSL(
                server_addr, port, timeout=20, context=context
            )
        else:
            server = smtplib.SMTP(server_addr, port, timeout=20)
            server.set_debuglevel(1)
            server.ehlo()
            if use_tls:
                context = ssl.create_default_context()
                server.starttls(context=context)
                server.ehlo()

        server.login(sender, password)
        server.sendmail(sender, [recipient], message_str)
        return True, "OK"

    except smtplib.SMTPAuthenticationError as e:
        return False, (
            "Ошибка аутентификации SMTP (неверный логин или пароль).\n"
            "Проверьте:\n"
            "• включена двухфакторная аутентификация в Google;\n"
            "• создан «пароль приложения» (16 символов без пробелов);\n"
            "• [email].password в config.ini — без пробелов.\n\n"
            f"Подробности: {e}"
        )
    except (smtplib.SMTPException, OSError) as e:
        return False, f"Порт {port}: {e}"
    finally:
        if server is not None:
            try:
                server.quit()
            except Exception:
                # Сервер мог уже закрыть соединение — это не ошибка.
                try:
                    server.close()
                except Exception:
                    pass


def send_report(
    recipient: str,
    subject: str,
    body: str,
    attachment_path: str | None = None,
) -> tuple[bool, str]:
    """Отправляет email с вложением. Возвращает (успех, сообщение).

    ВНИМАНИЕ: синхронная функция, может блокировать до ~40 секунд.
    Из Tkinter вызывайте через поток + queue (см. main_window._on_email).
    """
    # 1. Конфигурация
    ok, cfg_msg = is_configured()
    if not ok:
        return False, cfg_msg

    # 2. Адрес получателя (ТЗ п. 3.10)
    rcpt_err = _validate_recipient(recipient)
    if rcpt_err:
        return False, rcpt_err
    recipient = recipient.strip()

    server_addr = config.get("email", "smtp_server", "")
    port = config.get_int("email", "smtp_port", 587)
    sender = config.get("email", "sender", "")
    sender_name = config.get(
        "email", "sender_name", "Приложение «Расчёт расходомеров»"
    ) or ""
    password = _clean_password(
        config.get("email", "password", "") or ""
    )
    use_tls = config.get_bool("email", "use_tls", True)

    # 3. Предупреждение про «короткий» пароль только для Gmail —
    #    у других провайдеров длина пароля может быть любой.
    if "gmail" in server_addr.lower() and len(password) != 16:
        return False, (
            f"Пароль приложения Gmail содержит {len(password)} "
            f"символов, ожидается 16.\n"
            "Проверьте, что в config.ini нет пробелов в пароле "
            "и что используется именно пароль приложения:\n"
            "https://myaccount.google.com/apppasswords"
        )

    # 4. Формируем письмо
    try:
        msg = _build_message(
            sender, sender_name, recipient,
            subject, body, attachment_path,
        )
    except OSError as e:
        return False, f"Не удалось прочитать вложение: {e}"

    message_str = msg.as_string()

    # 5. Попытка 1: указанный порт
    ok, reason = _try_send(
        server_addr, port, use_tls, sender, password,
        recipient, message_str,
    )
    if ok:
        return True, f"Отчёт отправлен на {recipient}"

    # Если ошибка аутентификации — fallback бессмысленен
    if reason.startswith("Ошибка аутентификации"):
        return False, reason

    # 6. Fallback: 465/SSL (только если порт другой)
    if port != 465:
        ok2, reason2 = _try_send(
            server_addr, 465, False, sender, password,
            recipient, message_str,
        )
        if ok2:
            return True, (
                f"Отчёт отправлен на {recipient} (через порт 465/SSL)"
            )
        if reason2.startswith("Ошибка аутентификации"):
            return False, reason2
        fallback_err = f"Порт 465 (SSL): {reason2}"
    else:
        fallback_err = "Fallback не выполнялся (уже использован 465)."

    return False, (
        "Не удалось подключиться к SMTP-серверу.\n\n"
        f"• Порт {port}: {reason}\n"
        f"• {fallback_err}\n\n"
        "Возможные причины:\n"
        "• блокировка порта 587/465 антивирусом или корпоративной сетью;\n"
        "• VPN или прокси;\n"
        "• неверный [email].smtp_server в config.ini.\n\n"
        "Попробуйте отключить VPN, разрешить python.exe в брандмауэре\n"
        "или указать smtp_port = 465."
    )