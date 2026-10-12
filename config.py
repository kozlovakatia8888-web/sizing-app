import configparser
import os

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.ini")

_config = configparser.ConfigParser()
_config.read(CONFIG_PATH, encoding="utf-8")


def get(section: str, key: str, fallback=None):
    try:
        value = _config.get(section, key)
    except (configparser.NoSectionError, configparser.NoOptionError):
        return fallback
    # Убираем хвостовые/ведущие пробелы, если это строка
    if isinstance(value, str):
        return value.strip()
    return value


def get_int(section: str, key: str, fallback=0):
    try:
        return _config.getint(section, key)
    except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
        return fallback


def get_bool(section: str, key: str, fallback=False):
    try:
        return _config.getboolean(section, key)
    except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
        return fallback


def save():
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        _config.write(f)