"""Чтение и валидация конфигурации приложения.

Секреты (пароль SMTP, api_key) должны находиться только в config.ini,
который НЕ хранится в Git. В репозитории лежит config.example.ini
с плейсхолдерами (ТЗ п. 2.10, 5.3, 7.5).
"""

import configparser
import logging
import os

log = logging.getLogger(__name__)

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.ini")
EXAMPLE_PATH = os.path.join(os.path.dirname(__file__), "config.example.ini")

# Обязательные секции (без них приложение не работает)
REQUIRED_SECTIONS = ("database",)

# interpolation=None — чтобы значения с % (например, в API-ключах)
# не интерпретировались как подстановки.
_config = configparser.ConfigParser(interpolation=None)

_loaded_from: str | None = None
if os.path.exists(CONFIG_PATH):
    _config.read(CONFIG_PATH, encoding="utf-8")
    _loaded_from = CONFIG_PATH
elif os.path.exists(EXAMPLE_PATH):
    _config.read(EXAMPLE_PATH, encoding="utf-8")
    _loaded_from = EXAMPLE_PATH
    log.warning(
        "config.ini не найден, используется config.example.ini. "
        "Создайте config.ini и заполните секции [email] и [ai]."
    )


# ============================================================
# ЧТЕНИЕ ПАРАМЕТРОВ
# ============================================================

def get(section: str, key: str, fallback=None):
    try:
        value = _config.get(section, key)
    except (configparser.NoSectionError, configparser.NoOptionError):
        return fallback
    if isinstance(value, str):
        return value.strip()
    return value


def get_int(section: str, key: str, fallback: int = 0) -> int:
    if not _config.has_option(section, key):
        return fallback
    try:
        return _config.getint(section, key)
    except ValueError:
        log.warning(
            "config.ini: [%s].%s = %r не является целым числом, "
            "использую %r",
            section, key, _config.get(section, key), fallback,
        )
        return fallback


def get_bool(section: str, key: str, fallback: bool = False) -> bool:
    if not _config.has_option(section, key):
        return fallback
    try:
        return _config.getboolean(section, key)
    except ValueError:
        log.warning(
            "config.ini: [%s].%s = %r не является булевым значением, "
            "использую %r",
            section, key, _config.get(section, key), fallback,
        )
        return fallback


def get_float(section: str, key: str, fallback: float = 0.0) -> float:
    if not _config.has_option(section, key):
        return fallback
    try:
        return _config.getfloat(section, key)
    except ValueError:
        log.warning(
            "config.ini: [%s].%s = %r не является числом, использую %r",
            section, key, _config.get(section, key), fallback,
        )
        return fallback


# ============================================================
# ВАЛИДАЦИЯ
# ============================================================

def _is_placeholder(value: str) -> bool:
    """Признак незаполненного плейсхолдера из config.example.ini."""
    if not value:
        return True
    lowered = value.lower()
    return any(
        token in lowered
        for token in ("your_", "your-", "example", "change_me", "заполни")
    )


def _validate_email_section() -> list[str]:
    issues: list[str] = []
    server = get("email", "smtp_server", "")
    port = get_int("email", "smtp_port", 0)
    sender = get("email", "sender", "")
    password = get("email", "password", "")

    if not server:
        issues.append("[email].smtp_server не задан")
    if not (0 < port < 65536):
        issues.append(
            f"[email].smtp_port = {port} вне диапазона 1..65535"
        )
    if _is_placeholder(sender):
        issues.append(
            "[email].sender не заполнен — оставлен плейсхолдер "
            "из config.example.ini"
        )
    elif "@" not in sender:
        issues.append(
            f"[email].sender = {sender!r} не похож на email"
        )
    if _is_placeholder(password):
        issues.append(
            "[email].password не заполнен — отправка почты "
            "будет недоступна"
        )
    return issues


def _validate_ai_section() -> list[str]:
    issues: list[str] = []
    provider = get("ai", "provider", "none") or "none"
    api_key = get("ai", "api_key", "")
    temperature = get_float("ai", "temperature", 0.3)

    if provider == "none":
        # Валидное состояние: ИИ отключён намеренно.
        return issues

    if provider == "gigachat":
        if _is_placeholder(api_key):
            issues.append(
                "[ai].api_key не заполнен — ИИ-помощник недоступен. "
                "Ключ: https://developers.sber.ru/"
                "portal/products/gigachat"
            )
    else:
        issues.append(
            f"[ai].provider = {provider!r} не поддерживается "
            f"(ожидается 'gigachat' или 'none')"
        )

    if not 0.0 <= temperature <= 2.0:
        issues.append(
            f"[ai].temperature = {temperature} вне диапазона 0.0..2.0"
        )
    return issues


def validate_config() -> tuple[list[str], list[str]]:
    """Проверяет конфигурацию.

    Возвращает (errors, warnings):
      errors   — приложение не сможет работать корректно;
      warnings — отдельные функции (email/ИИ) не будут доступны,
                 но приложение запускается (критерий приёмки № 13 ТЗ).
    """
    errors: list[str] = []
    warnings: list[str] = []

    if _loaded_from is None:
        errors.append(
            "Не найден ни config.ini, ни config.example.ini. "
            f"Ожидался файл: {CONFIG_PATH}"
        )
        return errors, warnings

    # --- обязательные секции ---
    for section in REQUIRED_SECTIONS:
        if not _config.has_section(section):
            errors.append(
                f"В config.ini отсутствует секция [{section}]"
            )

    if _config.has_section("database"):
        db_path = get("database", "path", "")
        if not db_path:
            errors.append(
                "[database].path не задан — куда сохранять базу данных?"
            )

    # --- [email] ---
    if _config.has_section("email"):
        warnings.extend(_validate_email_section())
    else:
        warnings.append(
            "Секция [email] не найдена — отправка отчётов недоступна."
        )

    # --- [ai] ---
    if _config.has_section("ai"):
        warnings.extend(_validate_ai_section())
    else:
        warnings.append(
            "Секция [ai] не найдена — ИИ-помощник недоступен."
        )

    return errors, warnings


# ============================================================
# СОХРАНЕНИЕ
# ============================================================

def save() -> None:
    """Сохраняет текущий _config в config.ini.

    Не создаёт файл, если его изначально не было, — чтобы случайно
    не записать плейсхолдеры из config.example.ini в рабочий файл.
    """
    if _loaded_from != CONFIG_PATH:
        raise RuntimeError(
            "Нельзя сохранить конфигурацию: config.ini не существует. "
            "Создайте его на основе config.example.ini."
        )
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        _config.write(f)
    log.info("Конфигурация сохранена: %s", CONFIG_PATH)