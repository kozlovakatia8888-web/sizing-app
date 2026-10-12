"""Точка входа приложения"""
import os
import sys
import tkinter as tk

from sizing_app.data.database import init_db
from sizing_app.services import pdf_service
from sizing_app.ui.main_window import MainWindow


def check_environment():
    """Проверки окружения перед запуском"""
    try:
        import reportlab  # noqa: F401
    except ImportError:
        print("[WARN] Не установлен reportlab: PDF-экспорт недоступен.\n"
              "       Установите: pip install reportlab")

    # Проверка шрифта для кириллицы
    if not pdf_service.is_cyrillic_supported():
        print("[WARN] Кириллический шрифт не найден.\n"
              "       PDF-отчёты могут содержать квадратики.\n"
              "       Установите Arial (Windows) или положите DejaVuSans.ttf в assets/fonts/")


def main():
    check_environment()

    # Инициализация БД
    init_db()

    # Запуск UI
    root = tk.Tk()
    app = MainWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()