"""Страница «Устройства» — список моделей из БД"""
import tkinter as tk
from tkinter import messagebox
from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage
from sizing_app.data.repositories import DeviceRepository


class DevicesPage(BasePage):
    def build(self):
        self.repo = DeviceRepository()
        self.device_vars = {}       # {model: BooleanVar}
        self.devices = []           # список Device

        self.title("Выберите модели расходомеров")

        top = tk.Frame(self, bg=styles.BG)
        top.pack(fill="x", padx=20, pady=5)

        tk.Button(top, text="✅ Выбрать все", command=self._select_all,
                  bg=styles.ACCENT, fg="white", bd=0, padx=10, pady=3).pack(side="left", padx=5)
        tk.Button(top, text="❌ Снять все", command=self._deselect_all,
                  bg=styles.DANGER, fg="white", bd=0, padx=10, pady=3).pack(side="left", padx=5)

        self.info_label = tk.Label(top, text="", bg=styles.BG, fg=styles.MUTED)
        self.info_label.pack(side="right", padx=10)

        # Контейнер со скроллом
        container = tk.Frame(self, bg=styles.BG)
        container.pack(fill="both", expand=True, padx=20, pady=10)

        canvas = tk.Canvas(container, bg=styles.BG, highlightthickness=0)
        scrollbar = tk.Scrollbar(container, orient="vertical", command=canvas.yview)
        self.devices_container = tk.Frame(canvas, bg=styles.BG)

        self.devices_container.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self.devices_container, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Прокрутка колёсиком
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))

    def on_show(self):
        """Обновляем список при каждом переходе на страницу"""
        self._refresh()

    def _refresh(self):
        for w in self.devices_container.winfo_children():
            w.destroy()
        self.device_vars = {}

        principle = self.main.context.get("principle")

        if principle:
            self.devices = self.repo.get_by_type(principle)
        else:
            self.devices = self.repo.get_all()

        if not self.devices:
            tk.Label(self.devices_container,
                     text="⚠️ Нет устройств для выбранного принципа.\n"
                          "Выберите принцип измерения на предыдущей странице.",
                     bg=styles.BG, fg="red").pack(pady=20)
            self.info_label.config(text="Найдено: 0")
            return

        # Восстанавливаем ранее сохранённый выбор
        saved_selection = self.main.context.get("device_selection", set())

        for d in self.devices:
            var = tk.BooleanVar(value=d.model in saved_selection)
            cb = tk.Checkbutton(
                self.devices_container,
                text=f"{d.model} — {d.description}",
                variable=var, bg=styles.BG, fg=styles.FG,
                anchor="w", justify="left",
                command=self._save_selection,
            )
            cb.pack(anchor="w", pady=3, padx=10)
            self.device_vars[d.model] = var

        self.info_label.config(text=f"Найдено: {len(self.devices)}")

    def _select_all(self):
        for v in self.device_vars.values():
            v.set(True)
        self._save_selection()

    def _deselect_all(self):
        for v in self.device_vars.values():
            v.set(False)
        self._save_selection()

    def _save_selection(self):
        selected = {m for m, v in self.device_vars.items() if v.get()}
        self.main.context["device_selection"] = selected

    # -------- для сохранения/загрузки проекта --------
    def get_data(self) -> list:
        return sorted(self.main.context.get("device_selection", set()))

    def set_data(self, models: list):
        self.main.context["device_selection"] = set(models or [])
        self._refresh()

    def clear(self):
        self.main.context["device_selection"] = set()
        self._refresh()