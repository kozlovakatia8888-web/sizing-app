"""Базовый класс страницы"""
import tkinter as tk
from sizing_app.ui import styles

class BasePage(tk.Frame):
    def __init__(self, parent, main_window):
        super().__init__(parent, bg=styles.BG)
        self.main = main_window
        self.build()

    def build(self):
        """Переопределяется в потомках"""
        pass

    def on_show(self):
        """Вызывается, когда страница становится активной"""
        pass

    def clear(self):
        """Очистка полей (для нового проекта)"""
        pass

    # -------- утилиты --------
    def title(self, text):
        tk.Label(self, text=text, font=styles.FONT_TITLE,
                 bg=styles.BG, fg=styles.FG).pack(anchor="w", pady=10, padx=20)