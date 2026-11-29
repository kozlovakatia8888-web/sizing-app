"""Страница «Дополнительно» — коэффициенты и поправки (ТЗ п. 3.1.4).

Параметры разделены на две группы:
  • «Используются в расчёте»    — реально влияют на результат;
  • «Зарезервированы»           — поля для будущих методик,
                                   в текущей версии НЕ влияют.
"""

import math
import tkinter as tk

from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage


# ────────────────────────────────────────────────────────────
# ОПИСАНИЕ ПАРАМЕТРОВ
# ────────────────────────────────────────────────────────────
# used=True  → значение используется в расчёте (см. results_page)
# used=False → поле отображается, но помечено как «резерв»
PARAMS = [
    {
        "label": "Коэффициент запаса по расходу:",
        "key": "safety_margin",
        "default": "10",
        "unit": "%",
        "used": True,
        "hint": (
            "Применяется в расчёте: Q_расч = Q × (1 + запас). "
            "Допустимо 0…100 %."
        ),
    },
    {
        "label": "Коэффициент теплового расширения:",
        "key": "thermal_exp",
        "default": "0.0002",
        "unit": "1/°C",
        "used": False,
        "hint": (
            "Зарезервировано для будущей методики компенсации "
            "расширения. В текущем расчёте НЕ используется."
        ),
    },
    {
        "label": "Поправка на шероховатость трубы:",
        "key": "roughness",
        "default": "0.05",
        "unit": "мм",
        "used": False,
        "hint": (
            "Зарезервировано для расчёта поправки шероховатости. "
            "В текущем расчёте НЕ используется."
        ),
    },
    {
        "label": "Мин. число Рейнольдса для турбулентности:",
        "key": "min_re_turb",
        "default": "4000",
        "unit": "—",
        "used": False,
        "hint": (
            "Зарезервировано для уточнённой проверки Re. "
            "В текущем расчёте НЕ используется "
            "(используется порог min_reynolds из каталога прибора)."
        ),
    },
]


class ExtraPage(BasePage):
    def build(self):
        self.entries = {}
        self.title("Дополнительные параметры расчёта")

        used_box = tk.LabelFrame(
            self, text="Используются в расчёте",
            padx=10, pady=10, bg=styles.BG,
            fg=styles.FG, font=styles.FONT_SUBTITLE,
        )
        used_box.pack(pady=(20, 6), padx=20, fill="x")

        reserved_box = tk.LabelFrame(
            self, text="Зарезервированы (не влияют на текущий расчёт)",
            padx=10, pady=10, bg=styles.BG,
            fg=styles.MUTED, font=styles.FONT_SUBTITLE,
        )
        reserved_box.pack(pady=6, padx=20, fill="x")

        used_params = [p for p in PARAMS if p["used"]]
        reserved_params = [p for p in PARAMS if not p["used"]]

        self._build_group(used_box, used_params)
        self._build_group(reserved_box, reserved_params)

        tk.Label(
            self,
            text=(
                "Только параметры из верхней группы влияют на результат. "
                "Нижняя группа — задел под будущие методики."
            ),
            bg=styles.BG, fg=styles.MUTED,
            font=styles.FONT_BODY, justify="left",
        ).pack(pady=10, padx=20, anchor="w")

    def _build_group(self, parent, params):
        for i, p in enumerate(params):
            tk.Label(
                parent, text=p["label"], bg=styles.BG,
                fg=styles.FG if p["used"] else styles.MUTED,
            ).grid(row=i * 2, column=0, sticky="w", pady=(4, 0))

            frame = tk.Frame(parent, bg=styles.BG)
            frame.grid(row=i * 2, column=1, sticky="w", padx=5,
                       pady=(4, 0))

            e = tk.Entry(
                frame, width=12, relief="solid", bd=1,
                bg=styles.INPUT_BG if p["used"] else "#ecf0f1",
            )
            e.insert(0, p["default"])
            e.pack(side="left")
            self.entries[p["key"]] = e

            tk.Label(
                frame, text=f" {p['unit']}", bg=styles.BG,
                fg=styles.MUTED, font=styles.FONT_BODY,
            ).pack(side="left")

            tk.Label(
                parent, text=p["hint"],
                bg=styles.BG,
                fg=styles.MUTED if not p["used"] else styles.FG,
                font=("Segoe UI", 8),
                wraplength=520, justify="left",
            ).grid(row=i * 2 + 1, column=0, columnspan=2,
                   sticky="w", pady=(0, 6))

    # ---------------- ВАЛИДАЦИЯ ----------------

    def validate(self) -> list[str]:
        """Проверяет все поля. Возвращает список ошибок."""
        errors: list[str] = []

        for p in PARAMS:
            key = p["key"]
            raw = (self.entries[key].get() or "").strip()
            try:
                value = float(raw)
            except (ValueError, TypeError):
                errors.append(
                    f"{p['label']} — не число: {raw!r}"
                )
                continue
            if not math.isfinite(value):
                errors.append(
                    f"{p['label']} — недопустимое значение"
                )
                continue

            if key == "safety_margin":
                if not 0 <= value <= 100:
                    errors.append(
                        "Коэффициент запаса должен быть 0…100 %"
                    )
            elif key == "thermal_exp":
                if not 0 <= value <= 0.01:
                    errors.append(
                        "Коэффициент теплового расширения "
                        "должен быть 0…0,01 1/°C"
                    )
            elif key == "roughness":
                if not 0 <= value <= 10:
                    errors.append(
                        "Шероховатость должна быть 0…10 мм"
                    )
            elif key == "min_re_turb":
                if not 0 < value <= 100_000:
                    errors.append(
                        "Мин. число Рейнольдса должно быть "
                        "в диапазоне 1…100 000"
                    )

        return errors

    def get_safety_margin(self):
        """Возвращает коэффициент запаса как долю (0.0…1.0).

        None — если поле невалидно (results_page покажет ошибку).
        """
        try:
            value = float(self.entries["safety_margin"].get())
        except (ValueError, TypeError):
            return None
        if not math.isfinite(value):
            return None
        if not 0 <= value <= 100:
            return None
        return value / 100.0

    # ---------------- СОХРАНЕНИЕ / ЗАГРУЗКА ----------------

    def get_data(self) -> dict:
        return {k: e.get() for k, e in self.entries.items()}

    def set_data(self, data: dict):
        for k, v in (data or {}).items():
            if k in self.entries:
                self.entries[k].delete(0, tk.END)
                self.entries[k].insert(0, v)

    def clear(self):
        for p in PARAMS:
            self.entries[p["key"]].delete(0, tk.END)
            self.entries[p["key"]].insert(0, p["default"])