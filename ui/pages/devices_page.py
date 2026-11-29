"""Страница «Устройства» — таблица приборов с поиском, фильтром
и карточкой прибора (ТЗ п. 3.2, 4.6)."""

import tkinter as tk
import webbrowser
from tkinter import ttk, messagebox

from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage
from sizing_app.data.repositories import DeviceRepository


TYPE_LABELS = {
    "ultrasonic": "Ультразвуковой",
    "electromagnetic": "Электромагнитный",
    "vortex": "Вихревой",
    "coriolis": "Кориолисовый",
}
TYPE_TO_KEY = {v: k for k, v in TYPE_LABELS.items()}


class DevicesPage(BasePage):
    def build(self):
        self.repo = DeviceRepository()
        self.devices = []
        self._all_devices = []

        self.title("Расходомеры")

        # ---------- панель поиска и фильтров ----------
        search_bar = tk.Frame(self, bg=styles.BG)
        search_bar.pack(fill="x", padx=20, pady=6)

        tk.Label(
            search_bar, text="Поиск:", bg=styles.BG,
            fg=styles.FG, font=styles.FONT_BODY,
        ).pack(side="left")

        self.search_var = tk.StringVar()
        self.search_var.trace_add(
            "write", lambda *_: self._apply_filter()
        )
        tk.Entry(
            search_bar, textvariable=self.search_var,
            font=styles.FONT_BODY, width=28,
            relief="solid", bd=1, bg=styles.INPUT_BG,
        ).pack(side="left", padx=6)

        tk.Label(
            search_bar, text="Тип:", bg=styles.BG,
            fg=styles.FG, font=styles.FONT_BODY,
        ).pack(side="left", padx=(12, 0))

        self.type_var = tk.StringVar(value="Все")
        ttk.Combobox(
            search_bar, textvariable=self.type_var,
            values=["Все"] + list(TYPE_LABELS.values()),
            state="readonly", width=20,
        ).pack(side="left", padx=6)
        self.type_var.trace_add(
            "write", lambda *_: self._apply_filter()
        )

        tk.Label(
            search_bar, text="Сортировка:", bg=styles.BG,
            fg=styles.FG, font=styles.FONT_BODY,
        ).pack(side="left", padx=(12, 0))

        self.sort_var = tk.StringVar(value="По модели")
        ttk.Combobox(
            search_bar, textvariable=self.sort_var,
            values=["По модели", "По типу", "По точности"],
            state="readonly", width=14,
        ).pack(side="left", padx=6)
        self.sort_var.trace_add(
            "write", lambda *_: self._apply_filter()
        )

        self.info_label = tk.Label(
            search_bar, text="", bg=styles.BG, fg=styles.MUTED,
            font=styles.FONT_BODY,
        )
        self.info_label.pack(side="right")

        # ---------- панель действий ----------
        actions = tk.Frame(self, bg=styles.BG)
        actions.pack(fill="x", padx=20, pady=4)

        tk.Button(
            actions, text="✅ Выбрать выделенные",
            command=self._select_selected,
            bg=styles.SUCCESS, fg="white", bd=0, padx=10, pady=3,
        ).pack(side="left", padx=4)

        tk.Button(
            actions, text="❌ Снять с выделенных",
            command=self._deselect_selected,
            bg=styles.DANGER, fg="white", bd=0, padx=10, pady=3,
        ).pack(side="left", padx=4)

        tk.Button(
            actions, text="Выбрать все",
            command=self._select_all,
            bg="#7f8c8d", fg="white", bd=0, padx=10, pady=3,
        ).pack(side="left", padx=4)

        tk.Button(
            actions, text="Снять все",
            command=self._deselect_all,
            bg="#7f8c8d", fg="white", bd=0, padx=10, pady=3,
        ).pack(side="left", padx=4)

        tk.Button(
            actions, text="📄 Карточка прибора",
            command=self._show_selected_card,
            bg="#3498db", fg="white", bd=0, padx=10, pady=3,
        ).pack(side="left", padx=4)

        # ---------- таблица ----------
        columns = (
            "selected", "model", "manufacturer", "type",
            "flow", "temp", "pressure", "accuracy",
        )
        headings = {
            "selected": "✓",
            "model": "Модель",
            "manufacturer": "Производитель",
            "type": "Тип",
            "flow": "Расход, м³/ч",
            "temp": "Температура, °C",
            "pressure": "Давл., бар",
            "accuracy": "Точность, %",
        }
        widths = {
            "selected": 40, "model": 180, "manufacturer": 140,
            "type": 150, "flow": 130, "temp": 130,
            "pressure": 90, "accuracy": 100,
        }

        tree_frame = tk.Frame(self, bg=styles.BG)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=8)

        self.tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings", height=15,
        )
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="w")
        self.tree.column("selected", anchor="center")

        self.tree.tag_configure("selected", background="#d5f5e3")

        scroll = ttk.Scrollbar(
            tree_frame, orient="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.tree.bind(
            "<Double-1>", lambda _e: self._show_selected_card()
        )
        self.tree.bind("<space>", self._toggle_selected)

    # ============================================================
    # ЗАГРУЗКА / ФИЛЬТРАЦИЯ
    # ============================================================

    def on_show(self):
        self._load_devices()
        self._apply_filter()

    def _load_devices(self):
        self._all_devices = self.repo.get_all()

    def _apply_filter(self):
        query = (self.search_var.get() or "").strip().lower()
        type_label = self.type_var.get()
        sort_key = self.sort_var.get()

        devices = list(self._all_devices)

        # Фильтр по принципу из главного контекста (сохраняем поведение)
        principle = self.main.context.get("principle")
        if principle:
            devices = [d for d in devices if d.type == principle]

        # Фильтр по типу из выпадающего списка
        if type_label != "Все":
            key = TYPE_TO_KEY.get(type_label)
            if key:
                devices = [d for d in devices if d.type == key]

        # Поиск по модели и производителю
        if query:
            devices = [
                d for d in devices
                if query in d.model.lower()
                or query in (d.manufacturer or "").lower()
            ]

        # Сортировка
        if sort_key == "По типу":
            devices.sort(key=lambda d: (d.type, d.model))
        elif sort_key == "По точности":
            devices.sort(
                key=lambda d: (d.accuracy if d.accuracy > 0 else 1e9,
                               d.model)
            )
        else:
            devices.sort(key=lambda d: d.model)

        self.devices = devices
        self._render_table()

    def _render_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        selected = self.main.context.get("device_selection") or set()

        for d in self.devices:
            is_selected = d.model in selected
            self.tree.insert(
                "", tk.END,
                iid=d.model,
                values=(
                    "✓" if is_selected else "",
                    d.model,
                    d.manufacturer or "—",
                    TYPE_LABELS.get(d.type, d.type),
                    f"{d.min_flow:g}–{d.max_flow:g}",
                    f"{d.min_temp:g}…{d.max_temp:g}",
                    f"{d.max_pressure:g}",
                    f"{d.accuracy:g}",
                ),
                tags=("selected",) if is_selected else (),
            )

        n_total = len(self._all_devices)
        n_visible = len(self.devices)
        n_selected = len(selected)
        self.info_label.config(
            text=(
                f"Показано: {n_visible} из {n_total} | "
                f"выбрано: {n_selected}"
            )
        )

    # ============================================================
    # ВЫБОР
    # ============================================================

    def _selected_models_in_table(self) -> list:
        return [
            self.tree.item(item)["values"][1]
            for item in self.tree.selection()
        ]

    def _select_selected(self):
        selection = self.main.context.get("device_selection") or set()
        selection.update(self._selected_models_in_table())
        self.main.context["device_selection"] = selection
        self._render_table()

    def _deselect_selected(self):
        selection = set(
            self.main.context.get("device_selection") or set()
        )
        selection.difference_update(self._selected_models_in_table())
        self.main.context["device_selection"] = selection
        self._render_table()

    def _select_all(self):
        self.main.context["device_selection"] = {
            d.model for d in self.devices
        }
        self._render_table()

    def _deselect_all(self):
        self.main.context["device_selection"] = set()
        self._render_table()

    def _toggle_selected(self, _event=None):
        models = self._selected_models_in_table()
        if not models:
            return
        selection = set(
            self.main.context.get("device_selection") or set()
        )
        for m in models:
            if m in selection:
                selection.discard(m)
            else:
                selection.add(m)
        self.main.context["device_selection"] = selection
        self._render_table()

    # ============================================================
    # КАРТОЧКА ПРИБОРА
    # ============================================================

    def _show_selected_card(self):
        models = self._selected_models_in_table()
        if not models:
            messagebox.showinfo(
                "Карточка прибора",
                "Выделите прибор в таблице (один клик) и нажмите снова.",
            )
            return
        self._show_card(models[0])

    def _show_card(self, model: str):
        device = next(
            (d for d in self._all_devices if d.model == model), None
        )
        if not device:
            return

        win = tk.Toplevel(self)
        win.title(f"Карточка прибора: {device.model}")
        win.geometry("620x560")
        win.configure(bg=styles.BG)

        header = tk.Label(
            win, text=device.model, font=styles.FONT_TITLE,
            bg=styles.BG, fg=styles.FG,
        )
        header.pack(anchor="w", padx=15, pady=(12, 4))

        sub = tk.Label(
            win,
            text=(
                f"{device.manufacturer or '—'} · "
                f"{TYPE_LABELS.get(device.type, device.type)}"
            ),
            font=styles.FONT_BODY, bg=styles.BG, fg=styles.MUTED,
        )
        sub.pack(anchor="w", padx=15, pady=(0, 8))

        text = tk.Text(
            win, wrap="word", font=styles.FONT_MONO,
            bg=styles.INPUT_BG, fg=styles.FG, relief="flat",
        )
        text.pack(fill="both", expand=True, padx=15, pady=4)

        def _range(vmin, vmax):
            return f"{vmin:g} – {vmax:g}"

        lines = [
            "ОСНОВНЫЕ ХАРАКТЕРИСТИКИ",
            f"  Расход:          {_range(device.min_flow, device.max_flow)} м³/ч",
            f"  Температура:     {_range(device.min_temp, device.max_temp)} °C",
            f"  Макс. давление:  {device.max_pressure:g} бар",
            f"  Точность:        {device.accuracy:g} %",
            "",
        ]

        if device.type == "ultrasonic":
            lines += [
                "УЛЬТРАЗВУКОВЫЕ ОГРАНИЧЕНИЯ",
                "  Скорость звука:  " + (
                    _range(device.min_sound_speed,
                           device.max_sound_speed) + " м/с"
                    if device.min_sound_speed is not None
                    and device.max_sound_speed is not None
                    else "не задано в каталоге"
                ),
                "",
            ]
        if device.type == "electromagnetic":
            lines += [
                "ЭЛЕКТРОМАГНИТНЫЕ ОГРАНИЧЕНИЯ",
                "  Мин. проводимость: " + (
                    f"{device.min_conductivity:g} мкСм/см"
                    if device.min_conductivity is not None
                    else "не задано в каталоге"
                ),
                "",
            ]
        if device.type == "vortex":
            lines += [
                "ВИХРЕВЫЕ ОГРАНИЧЕНИЯ",
                "  Мин. Re: " + (
                    f"{device.min_reynolds:g}"
                    if device.min_reynolds is not None
                    else "не задано в каталоге"
                ),
                "",
            ]

        lines += [
            "ОПИСАНИЕ",
            f"  {device.description or '—'}",
            "",
        ]
        if device.datasheet_url:
            lines.append("ДОКУМЕНТАЦИЯ")
            lines.append(f"  {device.datasheet_url}")

        text.insert("1.0", "\n".join(lines))
        text.config(state="disabled")

        btn_bar = tk.Frame(win, bg=styles.BG)
        btn_bar.pack(fill="x", padx=15, pady=10)

        if device.datasheet_url:
            tk.Button(
                btn_bar, text="🌐 Открыть документацию",
                command=lambda u=device.datasheet_url:
                    webbrowser.open(u),
                bg="#3498db", fg="white", bd=0, padx=12, pady=4,
            ).pack(side="left")

        tk.Button(
            btn_bar, text="Закрыть",
            command=win.destroy,
            bg="#bdc3c7", bd=0, padx=12, pady=4,
        ).pack(side="right")

    # ============================================================
    # СЕРИАЛИЗАЦИЯ
    # ============================================================

    def get_data(self) -> list:
        return sorted(self.main.context.get("device_selection", set()))

    def set_data(self, models: list):
        self.main.context["device_selection"] = set(models or [])
        if hasattr(self, "tree"):
            self._render_table()

    def clear(self):
        self.main.context["device_selection"] = set()
        if hasattr(self, "tree"):
            self._render_table()