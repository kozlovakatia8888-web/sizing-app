"""Диалог добавления/редактирования жидкости"""
import tkinter as tk
from tkinter import messagebox

from sizing_app.ui import styles
from sizing_app.core.models import Fluid


FIELDS = [
    ("Название:", "name"),
    ("Плотность (кг/м³):", "density"),
    ("Вязкость (мПа·с):", "viscosity"),
    ("Скорость звука (м/с):", "sound_speed"),
    ("Проводимость (мкС/см):", "conductivity"),
    ("Примечание:", "notes"),
]


class FluidDialog(tk.Toplevel):
    def __init__(self, parent, fluid: Fluid = None):
        super().__init__(parent)
        self.result: Fluid | None = None
        self.fluid = fluid or Fluid()

        self.title("Редактирование жидкости" if fluid and fluid.id else "Новая жидкость")
        self.geometry("420x330")
        self.configure(bg=styles.BG)
        self.transient(parent)
        self.grab_set()

        self.entries = {}

        tk.Label(self, text=self.title(), font=styles.FONT_TITLE,
                 bg=styles.BG, fg=styles.FG).pack(pady=10)

        form = tk.Frame(self, bg=styles.BG)
        form.pack(padx=20, pady=5, fill="x")

        for i, (label, key) in enumerate(FIELDS):
            tk.Label(form, text=label, bg=styles.BG, fg=styles.FG,
                     anchor="w").grid(row=i, column=0, sticky="w", pady=3)

            e = tk.Entry(form, width=28, relief="solid", bd=1,
                         bg=styles.INPUT_BG)
            e.grid(row=i, column=1, pady=3, padx=5)
            self.entries[key] = e

        # Заполняем начальными значениями
        self._fill()

        # Кнопки
        btns = tk.Frame(self, bg=styles.BG)
        btns.pack(pady=15)

        tk.Button(btns, text="Сохранить", command=self._on_save,
                  bg=styles.SUCCESS, fg="white", bd=0,
                  padx=15, pady=5).pack(side="left", padx=5)
        tk.Button(btns, text="Отмена", command=self.destroy,
                  bg="#bdc3c7", fg=styles.FG, bd=0,
                  padx=15, pady=5).pack(side="left", padx=5)

        self.bind("<Return>", lambda e: self._on_save())
        self.bind("<Escape>", lambda e: self.destroy())

    def _fill(self):
        f = self.fluid
        self.entries["name"].insert(0, f.name)
        self.entries["density"].insert(0, f"{f.density:g}" if f.density else "")
        self.entries["viscosity"].insert(0, f"{f.viscosity:g}" if f.viscosity else "")
        self.entries["sound_speed"].insert(0, f"{f.sound_speed:g}" if f.sound_speed else "")
        self.entries["conductivity"].insert(0, f"{f.conductivity:g}" if f.conductivity else "")
        self.entries["notes"].insert(0, f.notes or "")

    def _on_save(self):
        name = self.entries["name"].get().strip()
        if not name:
            messagebox.showerror("Ошибка", "Название обязательно.")
            return

        try:
            density = float(self.entries["density"].get().replace(",", ".") or 0)
            viscosity = float(self.entries["viscosity"].get().replace(",", ".") or 0)
            sound_speed = float(self.entries["sound_speed"].get().replace(",", ".") or 0)
            conductivity = float(self.entries["conductivity"].get().replace(",", ".") or 0)
        except ValueError:
            messagebox.showerror("Ошибка", "Числовые поля должны содержать числа.")
            return

        self.result = Fluid(
            id=self.fluid.id,
            name=name,
            density=density,
            viscosity=viscosity,
            sound_speed=sound_speed,
            conductivity=conductivity,
            notes=self.entries["notes"].get().strip(),
        )
        self.destroy()