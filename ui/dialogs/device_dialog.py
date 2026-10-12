"""Диалог добавления/редактирования прибора"""
import tkinter as tk
from tkinter import ttk, messagebox

from sizing_app.ui import styles
from sizing_app.core.models import Device


DEVICE_TYPES = [
    ("Ультразвуковой", "ultrasonic"),
    ("Кориолисовый", "coriolis"),
    ("Вихревой", "vortex"),
    ("Электромагнитный", "electromagnetic"),
]


class DeviceDialog(tk.Toplevel):
    def __init__(self, parent, device: Device = None):
        super().__init__(parent)
        self.result: Device | None = None
        self.device = device or Device()

        self.title("Редактирование прибора" if device and device.id else "Новый прибор")
        self.geometry("520x640")
        self.configure(bg=styles.BG)
        self.transient(parent)
        self.grab_set()

        self.entries = {}
        self._build()

        self.bind("<Escape>", lambda e: self.destroy())

    def _build(self):
        tk.Label(self, text=self.title(), font=styles.FONT_TITLE,
                 bg=styles.BG, fg=styles.FG).pack(pady=10)

        form = tk.Frame(self, bg=styles.BG)
        form.pack(padx=20, pady=5, fill="x")

        # Модель
        self._entry(form, 0, "Модель:", "model")

        # Тип (Combobox)
        tk.Label(form, text="Тип:", bg=styles.BG, fg=styles.FG, anchor="w").grid(
            row=1, column=0, sticky="w", pady=3)
        self.type_combo = ttk.Combobox(form,
                                       values=[name for name, _ in DEVICE_TYPES],
                                       width=26, state="readonly")
        self.type_combo.grid(row=1, column=1, pady=3, padx=5)
        self.type_combo.set(self._type_label(self.device.type or "ultrasonic"))

        # Описание
        self._entry(form, 2, "Описание:", "description")

        # Числовые поля
        numeric = [
            ("Мин. расход (м³/ч):", "min_flow"),
            ("Макс. расход (м³/ч):", "max_flow"),
            ("Мин. температура (°C):", "min_temp"),
            ("Макс. температура (°C):", "max_temp"),
            ("Макс. давление (бар):", "max_pressure"),
            ("Точность (%):", "accuracy"),
            ("Мин. скорость звука (м/с):", "min_sound_speed"),
            ("Макс. скорость звука (м/с):", "max_sound_speed"),
            ("Мин. проводимость (мкС/см):", "min_conductivity"),
            ("Мин. число Рейнольдса:", "min_reynolds"),
        ]
        for i, (label, key) in enumerate(numeric, start=3):
            self._entry(form, i, label, key)

        # Производитель и даташит
        self._entry(form, len(numeric) + 3, "Производитель:", "manufacturer")
        self._entry(form, len(numeric) + 4, "Ссылка на даташит:", "datasheet_url")

        # Кнопки
        btns = tk.Frame(self, bg=styles.BG)
        btns.pack(pady=15)
        tk.Button(btns, text="Сохранить", command=self._on_save,
                  bg=styles.SUCCESS, fg="white", bd=0,
                  padx=15, pady=5).pack(side="left", padx=5)
        tk.Button(btns, text="Отмена", command=self.destroy,
                  bg="#bdc3c7", fg=styles.FG, bd=0,
                  padx=15, pady=5).pack(side="left", padx=5)

    def _entry(self, parent, row, label, key):
        tk.Label(parent, text=label, bg=styles.BG, fg=styles.FG, anchor="w").grid(
            row=row, column=0, sticky="w", pady=3)
        e = tk.Entry(parent, width=28, relief="solid", bd=1, bg=styles.INPUT_BG)
        e.grid(row=row, column=1, pady=3, padx=5)
        self.entries[key] = e
        # Заполняем, если значение есть
        val = getattr(self.device, key, None)
        if val is not None and val != "" and not (isinstance(val, float) and val == 0):
            e.insert(0, str(val))

    def _type_label(self, type_key):
        for name, key in DEVICE_TYPES:
            if key == type_key:
                return name
        return DEVICE_TYPES[0][0]

    def _type_key(self):
        label = self.type_combo.get()
        for name, key in DEVICE_TYPES:
            if name == label:
                return key
        return "ultrasonic"

    def _on_save(self):
        model = self.entries["model"].get().strip()
        if not model:
            messagebox.showerror("Ошибка", "Модель обязательна.")
            return

        def num(key, default=0.0, allow_none=False):
            raw = self.entries[key].get().replace(",", ".").strip()
            if not raw:
                return None if allow_none else default
            try:
                return float(raw)
            except ValueError:
                raise ValueError(f"Поле «{key}» должно быть числом.")

        try:
            self.result = Device(
                id=self.device.id,
                model=model,
                type=self._type_key(),
                min_flow=num("min_flow"),
                max_flow=num("max_flow"),
                min_temp=num("min_temp", -273.0),
                max_temp=num("max_temp", 1000.0),
                max_pressure=num("max_pressure"),
                accuracy=num("accuracy"),
                min_sound_speed=num("min_sound_speed", allow_none=True),
                max_sound_speed=num("max_sound_speed", allow_none=True),
                min_conductivity=num("min_conductivity", allow_none=True),
                min_reynolds=num("min_reynolds", allow_none=True),
                description=self.entries["description"].get().strip(),
                manufacturer=self.entries["manufacturer"].get().strip(),
                datasheet_url=self.entries["datasheet_url"].get().strip(),
            )
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
            return

        self.destroy()