"""Точка входа приложения «Расчёт расходомеров»."""

import logging
import sys
import tkinter as tk
from tkinter import messagebox

from sizing_app import config
from sizing_app.data.database import init_db
from sizing_app.ui.main_window import MainWindow


log = logging.getLogger("sizing_app")


# ============================================================
# ЛОГИРОВАНИЕ
# ============================================================

def setup_logging() -> None:
    """Единая настройка логирования.

    Уровень INFO; предупреждения config-валидатора и окружения
    попадают в лог, а также в stderr (для запуска из консоли).
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stderr)],
    )


# ============================================================
# ПРОВЕРКИ ОКРУЖЕНИЯ
# ============================================================

def check_environment() -> list[str]:
    """Проверки окружения перед запуском.

    Возвращает список предупреждений (не блокируют запуск).
    """
    warnings: list[str] = []

    # --- reportlab и шрифт для кириллицы ---
    # Импорт pdf_service делаем здесь, а не на уровне модуля:
    # если reportlab не установлен, приложение всё равно должно
    # запуститься (ТЗ п. 3.8 — PDF опционален на этапе запуска).
    try:
        from sizing_app.services import pdf_service
    except ImportError as exc:
        warnings.append(
            f"PDF-экспорт недоступен: {exc}. "
            "Установите: pip install reportlab"
        )
    else:
        try:
            if not pdf_service.is_cyrillic_supported():
                warnings.append(
                    "Кириллический шрифт для PDF не найден. "
                    "PDF-отчёты могут содержать квадратики. "
                    "Установите Arial (Windows) или положите "
                    "DejaVuSans.ttf в assets/fonts/"
                )
        except Exception as exc:
            warnings.append(
                f"Не удалось проверить шрифт для PDF: {exc}"
            )

    # --- ai_service: проверяем, что модуль импортируется ---
    # Если gigachat не установлен, ai_service всё равно импортируется
    # (проверка библиотеки внутри is_configured), но на всякий случай
    # ловим ошибки импорта.
    try:
        from sizing_app.services import ai_service  # noqa: F401
    except ImportError as exc:
        warnings.append(
            f"ИИ-помощник недоступен: {exc}"
        )

    return warnings


# ============================================================
# ОБРАБОТКА КОНФИГУРАЦИИ
# ============================================================

def apply_config_validation() -> bool:
    """Проверяет config.ini.

    Возвращает True, если можно продолжать запуск.
    При критичных ошибках показывает диалог и возвращает False.
    """
    errors, warnings = config.validate_config()

    for w in warnings:
        log.warning("Конфигурация: %s", w)

    if not errors:
        return True

    log.error("Критические ошибки конфигурации:")
    for e in errors:
        log.error("  • %s", e)

    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "Ошибка конфигурации",
        "Приложение не может запуститься.\n\n"
        + "\n".join(f"• {e}" for e in errors)
        + "\n\nПроверьте файл config.ini (шаблон — config.example.ini).",
    )
    root.destroy()
    return False


# ============================================================
# ТОЧКА ВХОДА
# ============================================================

def main() -> int:
    setup_logging()

    # 1. Конфигурация — до всего остального.
    if not apply_config_validation():
        return 1

    # 2. Окружение (reportlab, шрифт, gigachat).
    for w in check_environment():
        log.warning("Окружение: %s", w)

    # 3. База данных.
    try:
        init_db()
    except Exception as exc:
        log.exception("Не удалось инициализировать базу данных")
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Ошибка базы данных",
            f"Не удалось открыть базу данных.\n\n{exc}\n\n"
            "Проверьте [database].path в config.ini.",
        )
        root.destroy()
        return 2

    # 4. Запуск UI.
    root = tk.Tk()
    try:
        MainWindow(root)
        root.mainloop()
    except Exception:
        log.exception("Необработанная ошибка в главном окне")
        raise
    finally:
        # Закрываем соединение с БД текущего потока.
        try:
            from sizing_app.data.database import close as close_db
            close_db()
        except Exception:
            pass

    return 0


if __name__ == "__main__":
    sys.exit(main())