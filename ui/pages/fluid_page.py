"""Страница «Жидкость» — выбор из БД + параметры процесса и трубы.

Единицы в UI (ТЗ п. 3.3):
  • Плотность — кг/м³ (в БД хранится в г/см³, преобразование через core.units).
  • Вязкость — мПа·с (совпадает с БД и ядром).
"""
import math
import tkinter as tk
from tkinter import ttk

from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage
from sizing_app.data.repositories import FluidRepository
from sizing_app.core import units


FLUID_FIELDS = [
    ("Плотность (кг/м³):", "density"),
    ("Вязкость (мПа·с):", "viscosity"),
    ("Температура (°C):", "temperature"),
    ("Давление (бар):", "pressure"),
    ("Скорость звука (м/с):", "sound_speed"),
    ("Проводимость (мкСм/см):", "conductivity"),
    ("Расход (м³/ч):", "flow_rate"),
]

PIPE_FIELDS = [
    ("Наружный диаметр (мм):", "outer_dia"),
    ("Материал трубы:", "pipe_material"),
    ("Толщина стенки (мм):", "wall_thickness"),
    ("Материал футеровки:", "liner_material"),
    ("Толщина футеровки (мм):", "liner_thickness"),
]

PIPE_MATERIALS = ["Stainless steel", "Carbon steel", "PVC", "Copper", "none"]
LINER_MATERIALS = ["none", "PTFE", "Rubber", "Ceramic"]

FLUID_DEFAULTS = {
    "temperature": "20",
    "pressure": "1",
    "flow_rate": "10",
}

PIPE_DEFAULTS = {
    "outer_dia": "100",
    "pipe_material": "Stainless steel",
    "wall_thickness": "1",
    "liner_material": "none",
    "liner_thickness": "0",
}


class FluidPage(BasePage):
    def build(self):
        self.fluid_repo = FluidRepository()
        self.fluid_entries = {}
        self.pipe_entries = {}
        self.fluid_choice = tk.StringVar()

        self.title("Параметры среды и трубопровода")

        wrapper = tk.Frame(self, bg=styles.BG)
        wrapper.pack(fill="both", expand=True, padx=10, pady=10)

        left = tk.LabelFrame(
            wrapper, text="Среда", padx=10, pady=10,
            bg=styles.BG, fg=styles.FG, font=styles.FONT_SUBTITLE,
        )
        left.pack(side="left", fill="both", expand=True, padx=5)
        self._build_fluid(left)

        right = tk.LabelFrame(
            wrapper, text="Трубопровод", padx=10, pady=10,
            bg=styles.BG, fg=styles.FG, font=styles.FONT_SUBTITLE,
        )
        right.pack(side="right", fill="both", expand=True, padx=5)
        self._build_pipe(right)

    # ---------------- построение UI ----------------

    def _build_fluid(self, parent):
        tk.Label(
            parent, text="Вещество (из базы):",
            bg=styles.BG, fg=styles.FG,
        ).grid(row=0, column=0, sticky="w", pady=2)

        fluid_names = [f.name for f in self.fluid_repo.get_all()]
        self.fluid_combo = ttk.Combobox(
            parent, textvariable=self.fluid_choice,
            values=fluid_names, width=28, state="readonly",
        )
        self.fluid_combo.grid(row=0, column=1, pady=2, padx=5)

        tk.Button(
            parent, text="🔄 Взять из базы",
            command=self._apply_selected_fluid,
            bg=styles.ACCENT, fg="white", bd=0,
            padx=8, pady=2,
        ).grid(row=0, column=2, padx=5)

        # Информационная строка о выбранной жидкости
        self.fluid_info = tk.Label(
            parent, text="", bg=styles.BG, fg=styles.MUTED,
            font=styles.FONT_BODY,
        )
        self.fluid_info.grid(row=1, column=0, columnspan=3,
                              sticky="w", pady=(0, 6))

        for i, (label, key) in enumerate(FLUID_FIELDS, start=2):
            tk.Label(
                parent, text=label, bg=styles.BG, fg=styles.FG,
            ).grid(row=i, column=0, sticky="w", pady=2)
            e = tk.Entry(
                parent, width=15, relief="solid", bd=1,
                bg=styles.INPUT_BG,
            )
            if key in FLUID_DEFAULTS:
                e.insert(0, FLUID_DEFAULTS[key])
            e.grid(row=i, column=1, pady=2, padx=5)
            self.fluid_entries[key] = e

    def _build_pipe(self, parent):
        for i, (label, key) in enumerate(PIPE_FIELDS):
            tk.Label(
                parent, text=label, bg=styles.BG, fg=styles.FG,
            ).grid(row=i, column=0, sticky="w", pady=2)

            if key == "pipe_material":
                w = ttk.Combobox(
                    parent, values=PIPE_MATERIALS,
                    width=18, state="readonly",
                )
                w.set(PIPE_DEFAULTS[key])
            elif key == "liner_material":
                w = ttk.Combobox(
                    parent, values=LINER_MATERIALS,
                    width=18, state="readonly",
                )
                w.set(PIPE_DEFAULTS[key])
            else:
                w = tk.Entry(
                    parent, width=20, relief="solid", bd=1,
                    bg=styles.INPUT_BG,
                )
                w.insert(0, PIPE_DEFAULTS.get(key, ""))

            w.grid(row=i, column=1, pady=2, padx=5)
            self.pipe_entries[key] = w

    # ---------------- жидкость из базы ----------------

    def _apply_selected_fluid(self):
        """Явно заполняет поля значениями из БД (не перезаписывает
        автоматически при выборе в комбобоксе — чтобы не терять
        ручные правки пользователя)."""
        name = self.fluid_choice.get()
        if not name:
            return
        fluid = self.fluid_repo.get_by_name(name)
        if not fluid:
            return

        # ЕДИНСТВЕННОЕ место, где БД-единицы преобразуются в UI-единицы.
        self._set_entry(
            "density", f"{units.density_db_to_si(fluid.density):g}"
        )
        self._set_entry("viscosity", f"{fluid.viscosity:g}")
        self._set_entry("sound_speed", f"{fluid.sound_speed:g}")
        self._set_entry("conductivity", f"{fluid.conductivity:g}")

        self.main.context["fluid"] = fluid
        self.fluid_info.config(
            text=(
                f"Из БД: ρ = {fluid.density:g} {units.DENSITY_DB_UNIT}"
                f" = {units.density_db_to_si(fluid.density):g}"
                f" {units.DENSITY_SI_UNIT}"
            )
        )

    def _set_entry(self, key, value):
        e = self.fluid_entries[key]
        e.delete(0, tk.END)
        e.insert(0, value)

    def _get_entry(self, key):
        return self.fluid_entries[key].get()

    def _get_pipe(self, key):
        return self.pipe_entries[key].get()

    # ---------------- сбор параметров ----------------

    def collect_process_params(self) -> dict:
        """Возвращает параметры для расчётного ядра.

        При любой ошибке возвращает {"_errors": [...]} — плюс все
        доступные значения (чтобы UI мог показать, что именно не так).
        """
        try:
            result = {
                "flow": float(self._get_entry("flow_rate") or 0),
                "temp": float(self._get_entry("temperature") or 0),
                "pressure": float(self._get_entry("pressure") or 0),
                "density": float(self._get_entry("density") or 0),
                "viscosity": float(self._get_entry("viscosity") or 0),
                "sound_speed": float(self._get_entry("sound_speed") or 0),
                "conductivity": float(self._get_entry("conductivity") or 0),
                "pipe_outer_mm": float(self._get_pipe("outer_dia") or 0),
                "pipe_wall_mm": float(self._get_pipe("wall_thickness") or 0),
            }
        except (ValueError, TypeError):
            return {"_errors": [
                "Все числовые поля должны быть заполнены числами. "
                "Проверьте страницу «Жидкость»."
            ]}

        errors: list[str] = []

        # NaN / inf — в каждом поле
        for key, name in (
            ("flow", "Расход"),
            ("temp", "Температура"),
            ("pressure", "Давление"),
            ("density", "Плотность"),
            ("viscosity", "Вязкость"),
            ("sound_speed", "Скорость звука"),
            ("conductivity", "Проводимость"),
            ("pipe_outer_mm", "Наружный диаметр"),
            ("pipe_wall_mm", "Толщина стенки"),
        ):
            val = result[key]
            if math.isnan(val):
                errors.append(f"{name}: значение «nan» недопустимо")
            elif math.isinf(val):
                errors.append(f"{name}: бесконечность недопустима")

        if not errors:
            if result["flow"] <= 0:
                errors.append("Расход должен быть > 0")
            if result["viscosity"] <= 0:
                errors.append("Вязкость должна быть > 0")
            if result["density"] <= 0:
                errors.append("Плотность должна быть > 0")
            if result["pressure"] < 0:
                errors.append("Давление не может быть отрицательным")
            if result["temp"] < -273.15:
                errors.append("Температура ниже абсолютного нуля")
            if result["temp"] > 2000:
                errors.append(
                    "Температура выше 2000 °C — вне разумных пределов"
                )
            if result["pipe_outer_mm"] < 0:
                errors.append(
                    "Наружный диаметр не может быть отрицательным"
                )
            if result["pipe_wall_mm"] < 0:
                errors.append(
                    "Толщина стенки не может быть отрицательной"
                )
            if (
                result["pipe_outer_mm"] > 0
                and 2 * result["pipe_wall_mm"] >= result["pipe_outer_mm"]
            ):
                errors.append(
                    "Толщина стенки должна быть меньше половины "
                    "наружного диаметра"
                )

        if errors:
            return {"_errors": errors, **result}
        return result

    # ---------------- сохранение / загрузка ----------------

    def get_data(self) -> dict:
        return {
            "fluid_choice": self.fluid_choice.get(),
            "fluid": {k: e.get() for k, e in self.fluid_entries.items()},
            "pipe": {k: e.get() for k, e in self.pipe_entries.items()},
        }

    def set_data(self, data: dict):
        data = data or {}
        self.fluid_choice.set(data.get("fluid_choice", ""))
        for k, v in data.get("fluid", {}).items():
            if k in self.fluid_entries:
                self.fluid_entries[k].delete(0, tk.END)
                self.fluid_entries[k].insert(0, v)
        for k, v in data.get("pipe", {}).items():
            if k in self.pipe_entries:
                w = self.pipe_entries[k]
                if isinstance(w, ttk.Combobox):
                    w.set(v)
                else:
                    w.delete(0, tk.END)
                    w.insert(0, v)

        # Восстанавливаем подсказку «Из БД» (если жидкость была выбрана)
        name = self.fluid_choice.get()
        if name:
            fluid = self.fluid_repo.get_by_name(name)
            if fluid:
                self.main.context["fluid"] = fluid
                self.fluid_info.config(
                    text=(
                        f"Из БД: ρ = {fluid.density:g} "
                        f"{units.DENSITY_DB_UNIT}"
                    )
                )

    def clear(self):
        self.fluid_choice.set("")
        self.fluid_info.config(text="")
        for k, e in self.fluid_entries.items():
            e.delete(0, tk.END)
            if k in FLUID_DEFAULTS:
                e.insert(0, FLUID_DEFAULTS[k])
        for k, w in self.pipe_entries.items():
            if isinstance(w, ttk.Combobox):
                w.set(PIPE_DEFAULTS.get(k, ""))
            else:
                w.delete(0, tk.END)
                w.insert(0, PIPE_DEFAULTS.get(k, ""))
        self.main.context["fluid"] = None