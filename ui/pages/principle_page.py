"""Страница «Принцип измерения»"""
import tkinter as tk
from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage


PRINCIPLES = [
    ("🌊 Ультразвуковой (Ultrasonic)", "ultrasonic"),
    ("⚖️ Кориолисовый массовый (Coriolis)", "coriolis"),
    ("🌀 Вихревой (Vortex)", "vortex"),
    ("🧲 Электромагнитный (Electromagnetic)", "electromagnetic"),
]


class PrinciplePage(BasePage):
    def build(self):
        self.title("Выберите принцип измерения")

        box = tk.LabelFrame(self, text="Принцип", font=styles.FONT_SUBTITLE,
                           bg=styles.BG, fg=styles.FG, padx=20, pady=10)
        box.pack(pady=20, padx=20, fill="x")

        self.var = tk.StringVar(value=self.main.context.get("principle") or "")

        for text, val in PRINCIPLES:
            rb = tk.Radiobutton(box, text=text, variable=self.var, value=val,
                                font=styles.FONT_BODY, bg=styles.BG, fg=styles.FG,
                                command=self._on_change)
            rb.pack(anchor="w", pady=5)

        tk.Label(self, text="После выбора перейдите на страницу «Устройства»",
                 bg=styles.BG, fg=styles.MUTED).pack(pady=10)

    def _on_change(self):
        self.main.context["principle"] = self.var.get()

    def get_data(self) -> str:
        return self.var.get()

    def set_data(self, val: str):
        self.var.set(val or "")
        self.main.context["principle"] = val

    def clear(self):
        self.set_data("")