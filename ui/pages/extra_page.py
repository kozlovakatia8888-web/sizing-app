"""Страница «Дополнительно» — коэффициенты и поправки"""
import tkinter as tk
from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage


PARAMS = [
    ("Коэффициент теплового расширения (1/°C):", "thermal_exp", "0.0002"),
    ("Поправка на шероховатость трубы (мм):", "roughness", "0.05"),
    ("Коэффициент запаса по расходу (%):", "safety_margin", "10"),
    ("Мин. число Рейнольдса для турбулентности:", "min_re_turb", "4000"),
]


class ExtraPage(BasePage):
    def build(self):
        self.entries = {}

        self.title("Дополнительные параметры расчёта")

        box = tk.LabelFrame(self, text="Коэффициенты и поправки",
                            padx=10, pady=10, bg=styles.BG,
                            fg=styles.FG, font=styles.FONT_SUBTITLE)
        box.pack(pady=20, padx=20, fill="x")

        for i, (label, key, default) in enumerate(PARAMS):
            tk.Label(box, text=label, bg=styles.BG, fg=styles.FG).grid(
                row=i, column=0, sticky="w", pady=3)
            e = tk.Entry(box, width=15, relief="solid", bd=1, bg=styles.INPUT_BG)
            e.insert(0, default)
            e.grid(row=i, column=1, pady=3, padx=5)
            self.entries[key] = e

        tk.Label(self, text="Эти параметры влияют на расчёт совместимости "
                            "при сложных условиях.",
                 bg=styles.BG, fg=styles.MUTED).pack(pady=10)

    def get_safety_margin(self):
        import math

        try:
            value = float(self.entries["safety_margin"].get())
        except (ValueError, TypeError):
            return None

        if not math.isfinite(value):
            return None

        if not 0 <= value <= 100:
            return None

        return value / 100.0
    
    def get_data(self) -> dict:
        return {k: e.get() for k, e in self.entries.items()}

    def set_data(self, data: dict):
        for k, v in (data or {}).items():
            if k in self.entries:
                self.entries[k].delete(0, tk.END)
                self.entries[k].insert(0, v)

    def clear(self):
        for label, key, default in PARAMS:
            self.entries[key].delete(0, tk.END)
            self.entries[key].insert(0, default)