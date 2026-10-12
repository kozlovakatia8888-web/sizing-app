"""Страница «Проект»"""
import tkinter as tk
from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage


FIELDS_LEFT = [
    ("Название проекта:", "project_name"),
    ("PA №:", "pa_no"),
    ("VK №:", "vk_no"),
    ("Поз.:", "pos"),
    ("Метка (Tag No.):", "tag_no"),
    ("Ссылка:", "reference"),
]

FIELDS_RIGHT = [
    ("Клиент:", "customer"),
    ("Ссылка клиента:", "customer_ref"),
]


class ProjectPage(BasePage):
    def build(self):
        self.title("Информация о проекте")

        wrapper = tk.Frame(self, bg=styles.BG)
        wrapper.pack(pady=10, padx=20, fill="x")

        left = tk.Frame(wrapper, bg=styles.BG)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(wrapper, bg=styles.BG)
        right.pack(side="left", fill="both", expand=True)

        self.entries = {}

        for i, (label, key) in enumerate(FIELDS_LEFT):
            tk.Label(left, text=label, bg=styles.BG, fg=styles.FG).grid(
                row=i, column=0, sticky="w", pady=3)
            e = tk.Entry(left, width=35, relief="solid", bd=1, bg=styles.INPUT_BG)
            e.grid(row=i, column=1, pady=3, padx=5)
            self.entries[key] = e

        for i, (label, key) in enumerate(FIELDS_RIGHT):
            tk.Label(right, text=label, bg=styles.BG, fg=styles.FG).grid(
                row=i, column=0, sticky="w", pady=3)
            e = tk.Entry(right, width=35, relief="solid", bd=1, bg=styles.INPUT_BG)
            e.grid(row=i, column=1, pady=3, padx=5)
            self.entries[key] = e

        tk.Label(right, text="Комментарий:", bg=styles.BG, fg=styles.FG).grid(
            row=2, column=0, sticky="nw", pady=3)
        self.comments = tk.Text(right, width=35, height=5, relief="solid", bd=1,
                                bg=styles.INPUT_BG)
        self.comments.grid(row=2, column=1, pady=3)
        self.entries["comments"] = self.comments

    # -------- интерфейс для сохранения/загрузки --------
    def get_data(self) -> dict:
        return {
            k: (v.get(1.0, tk.END).strip() if isinstance(v, tk.Text) else v.get())
            for k, v in self.entries.items()
        }

    def set_data(self, data: dict):
        for k, v in (data or {}).items():
            if k in self.entries:
                w = self.entries[k]
                if isinstance(w, tk.Text):
                    w.delete(1.0, tk.END)
                    w.insert(1.0, v)
                else:
                    w.delete(0, tk.END)
                    w.insert(0, v)

    def clear(self):
        self.set_data({k: "" for k in self.entries})