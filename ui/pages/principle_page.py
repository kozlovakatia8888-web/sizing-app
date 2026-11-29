"""Страница выбора принципа измерения — визуальные карточки (ТЗ п. 4.4)."""

import tkinter as tk

from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage


# ────────────────────────────────────────────────────────────
# ОПИСАНИЕ ПРИНЦИПОВ
# ────────────────────────────────────────────────────────────
PRINCIPLES = [
    {
        "key": "ultrasonic",
        "title": "Ультразвуковой",
        "short": "Акустический сигнал по потоку и против потока",
        "applies": [
            "Чистые и слабозагрязнённые жидкости",
            "Вода, растворы, нефтепродукты",
            "Диаметры DN15…DN6000",
            "Монтаж без врезки (clamp-on)",
        ],
        "limits": [
            "Нужны акустические свойства среды (скорость звука)",
            "Не подходит для газов с высокой запылённостью",
        ],
    },
    {
        "key": "electromagnetic",
        "title": "Электромагнитный",
        "short": "ЭДС, наводимая в проводящей жидкости",
        "applies": [
            "Электропроводящие жидкости (σ ≥ 5 мкСм/см)",
            "Вода, сточные воды, растворы кислот и щелочей",
            "Диаметры DN2…DN3000",
            "Высокая точность (0.2–0.5 %)",
        ],
        "limits": [
            "Не работает на диэлектриках (масла, бензины, спирты)",
            "Нужна полная заполненность трубы",
        ],
    },
    {
        "key": "vortex",
        "title": "Вихревой",
        "short": "Частота вихрей за телом обтекания",
        "applies": [
            "Пар, газы, жидкости с достаточной скоростью",
            "Высокие температуры и давления",
            "Диаметры DN15…DN300",
        ],
        "limits": [
            "Требуется Re ≥ 20 000 (развитая турбулентность)",
            "Не подходит для вязких сред",
        ],
    },
    {
        "key": "coriolis",
        "title": "Кориолисовый",
        "short": "Фазовый сдвиг колебаний U-образной трубки",
        "applies": [
            "Массовый расход независимо от свойств среды",
            "Многофазные среды, вязкие жидкости",
            "Высокая точность (до 0.05 %)",
        ],
        "limits": [
            "Ограничение по диаметру (обычно до DN300)",
            "Более высокая стоимость и потеря давления",
        ],
    },
]


class PrinciplePage(BasePage):
    def build(self):
        self.title("Принцип измерения")
        self._cards: dict[str, tk.Frame] = {}

        tk.Label(
            self,
            text="Выберите принцип измерения — от него зависит "
                 "список доступных приборов и проверок.",
            bg=styles.BG, fg=styles.MUTED, font=styles.FONT_BODY,
            wraplength=900, justify="left",
        ).pack(anchor="w", padx=20, pady=(4, 12))

        # Сетка 2×2
        grid = tk.Frame(self, bg=styles.BG)
        grid.pack(fill="both", expand=True, padx=20, pady=4)

        for i, p in enumerate(PRINCIPLES):
            card = self._make_card(grid, p)
            card.grid(
                row=i // 2, column=i % 2,
                sticky="nsew", padx=6, pady=6,
            )
            self._cards[p["key"]] = card

        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)
        grid.grid_rowconfigure(0, weight=1)
        grid.grid_rowconfigure(1, weight=1)

    # ---------------- построение карточки ----------------

    def _make_card(self, parent, principle: dict) -> tk.Frame:
        selected = self.main.context.get("principle") == principle["key"]
        border = styles.ACCENT if selected else "#d0d7de"

        card = tk.Frame(
            parent, bg=styles.BG, bd=2, relief="solid",
            highlightbackground=border,
            highlightthickness=2,
        )

        inner = tk.Frame(card, bg=styles.BG, padx=12, pady=10)
        inner.pack(fill="both", expand=True)

        # Заголовок
        header = tk.Frame(inner, bg=styles.BG)
        header.pack(fill="x")

        tk.Label(
            header, text=principle["title"],
            font=styles.FONT_SUBTITLE,
            bg=styles.BG, fg=styles.FG, anchor="w",
        ).pack(side="left")

        # Индикатор выбора
        indicator = tk.Label(
            header,
            text="✓ выбран" if selected else "выбрать",
            bg=styles.ACCENT if selected else "#ecf0f1",
            fg="white" if selected else styles.MUTED,
            font=("Segoe UI", 9),
            padx=8, pady=2,
        )
        indicator.pack(side="right")

        # Краткое описание
        tk.Label(
            inner, text=principle["short"],
            bg=styles.BG, fg=styles.MUTED,
            font=styles.FONT_BODY, wraplength=380,
            justify="left", anchor="w",
        ).pack(fill="x", pady=(6, 8))

        # Области применения
        tk.Label(
            inner, text="Подходит для:",
            bg=styles.BG, fg=styles.FG,
            font=("Segoe UI", 9, "bold"), anchor="w",
        ).pack(fill="x")
        for item in principle["applies"]:
            tk.Label(
                inner, text=f"  • {item}",
                bg=styles.BG, fg=styles.FG,
                font=styles.FONT_BODY, wraplength=380,
                justify="left", anchor="w",
            ).pack(fill="x")

        # Ограничения
        tk.Label(
            inner, text="Ограничения:",
            bg=styles.BG, fg=styles.FG,
            font=("Segoe UI", 9, "bold"), anchor="w",
        ).pack(fill="x", pady=(8, 0))
        for item in principle["limits"]:
            tk.Label(
                inner, text=f"  • {item}",
                bg=styles.BG, fg="#a93226",
                font=styles.FONT_BODY, wraplength=380,
                justify="left", anchor="w",
            ).pack(fill="x")

        # Кнопка выбора
        tk.Button(
            card, text="Выбрать этот принцип",
            command=lambda k=principle["key"]: self._select(k),
            bg=styles.ACCENT, fg="white", bd=0,
            padx=12, pady=6,
        ).pack(fill="x", padx=12, pady=(0, 12))

        # Клик по всей карточке тоже выбирает
        for widget in (card, inner, header):
            widget.bind(
                "<Button-1>",
                lambda _e, k=principle["key"]: self._select(k),
            )

        return card

    # ---------------- выбор ----------------

    def _select(self, key: str):
        self.main.context["principle"] = key
        # Сбрасываем прежний выбор устройств — он был для другого типа
        self.main.context["device_selection"] = set()

        # Перерисовываем карточки
        self._refresh_cards()

    def _refresh_cards(self):
        for child in self.winfo_children():
            # Всё, кроме вводного Label и сетки, — пересоздать нельзя,
            # поэтому пересоздаём только сетку.
            pass
        # Проще пересоздать страницу целиком
        for widget in list(self.winfo_children()):
            widget.destroy()
        self.build()

    # ---------------- сериализация ----------------

    def get_data(self) -> dict:
        return {"principle": self.main.context.get("principle")}

    def set_data(self, data: dict):
        data = data or {}
        key = data.get("principle")
        if key:
            self.main.context["principle"] = key
        self._refresh_cards()

    def clear(self):
        self.main.context["principle"] = None
        self._refresh_cards()

    def on_show(self):
        # При возврате на страницу — отражаем актуальный выбор
        self._refresh_cards()