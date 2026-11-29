"""Страница «Результаты» — расчёт, сводка, фильтры, сравнение,
AI-рекомендация (ТЗ п. 3.2 «Сравнение», 3.5, 4.8)."""

import math
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage
from sizing_app.data.repositories import DeviceRepository
from sizing_app.core import sizing

try:
    from sizing_app.services.ai_service import ai_service, SYSTEM_SIZING
except ImportError:
    ai_service = None
    SYSTEM_SIZING = None


STATUS_FILTER_VALUES = ["Все", "Совместим", "Ограниченно", "Несовместим"]

SORT_KEYS = {
    "Модель": "device_model",
    "Тип": "device_type",
    "Совместимость": "status_rank",
    "Расход (м³/ч)": "flow",
}


class ResultsPage(BasePage):
    def build(self):
        self.device_repo = DeviceRepository()
        self.tree = None
        self._results_all: list = []
        self._sort_column = "Совместимость"
        self._sort_reverse = False

        self.title("Результаты подбора")

        # ---------- кнопки ----------
        btn_frame = tk.Frame(self, bg=styles.BG)
        btn_frame.pack(fill="x", padx=styles.PAD_PAGE, pady=(4, 8))

        tk.Button(
            btn_frame, text="🚀 Выполнить расчёт",
            command=self.calculate,
            font=styles.FONT_SUBTITLE,
            bg=styles.SUCCESS, fg="white", bd=0,
            padx=20, pady=6,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            btn_frame, text="🆚 Сравнить выделенные",
            command=self._compare_selected,
            bg=styles.ACCENT, fg="white", bd=0,
            padx=12, pady=6,
        ).pack(side="left", padx=6)

        tk.Button(
            btn_frame, text="🤖 AI-рекомендация",
            command=self._ai_recommend,
            bg="#8e44ad", fg="white", bd=0,
            padx=12, pady=6,
        ).pack(side="left", padx=6)

        tk.Button(
            btn_frame, text="📑 Экспорт в PDF",
            command=self._export_pdf,
            bg=styles.ACCENT, fg="white", bd=0,
            padx=12, pady=6,
        ).pack(side="left", padx=6)

        tk.Button(
            btn_frame, text="🗑 Очистить",
            command=self._clear_table,
            bg=styles.DANGER, fg="white", bd=0,
            padx=12, pady=6,
        ).pack(side="right")

        # ---------- сводные карточки (ТЗ п. 3.5.2) ----------
        self.summary_frame = tk.Frame(self, bg=styles.BG)
        self.summary_frame.pack(fill="x", padx=styles.PAD_PAGE, pady=(0, 8))

        self._summary_labels: dict[str, tk.Label] = {}
        self._build_summary_cards()

        # ---------- фильтры + сортировка ----------
        filter_bar = tk.Frame(self, bg=styles.BG)
        filter_bar.pack(fill="x", padx=styles.PAD_PAGE, pady=(0, 6))

        tk.Label(
            filter_bar, text="Показать:", bg=styles.BG,
            fg=styles.FG, font=styles.FONT_BODY,
        ).pack(side="left")

        self.filter_var = tk.StringVar(value="Все")
        cb = ttk.Combobox(
            filter_bar, textvariable=self.filter_var,
            values=STATUS_FILTER_VALUES, state="readonly", width=16,
        )
        cb.pack(side="left", padx=6)
        self.filter_var.trace_add(
            "write", lambda *_: self._apply_filter()
        )

        self.filter_hint = tk.Label(
            filter_bar, text="", bg=styles.BG,
            fg=styles.MUTED, font=styles.FONT_SMALL,
        )
        self.filter_hint.pack(side="left", padx=8)

        # ---------- таблица ----------
        tree_frame = tk.Frame(self, bg=styles.BG)
        tree_frame.pack(fill="both", expand=True,
                        padx=styles.PAD_PAGE, pady=(0, 4))

        columns = (
            "Модель", "Тип", "Совместимость",
            "Расход (м³/ч)", "Примечание",
        )
        widths = (200, 130, 140, 130, 420)

        self.tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings", height=14,
        )
        for col, w in zip(columns, widths):
            self.tree.heading(
                col, text=col,
                command=lambda c=col: self._sort_by(c),
            )
            self.tree.column(col, width=w, anchor="w")

        scroll = ttk.Scrollbar(
            tree_frame, orient="vertical", command=self.tree.yview,
        )
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.tree.tag_configure("ok", foreground=styles.SUCCESS)
        self.tree.tag_configure("limited", foreground=styles.WARNING)
        self.tree.tag_configure("bad", foreground=styles.DANGER)

        self.tree.bind("<Double-1>", self._show_device_details)

        # ---------- подпись ----------
        self.summary = tk.Label(
            self, text="", bg=styles.BG, fg=styles.MUTED,
            font=styles.FONT_BODY,
        )
        self.summary.pack(pady=(0, 6))

    # ============================================================
    # СВОДНЫЕ КАРТОЧКИ
    # ============================================================

    def _build_summary_cards(self):
        cards = [
            ("total", "Проверено", styles.FG, styles.NEUTRAL_BG),
            ("ok", "Совместимо", styles.SUCCESS, styles.SUCCESS_BG),
            ("limited", "С ограничениями", styles.WARNING, styles.WARNING_BG),
            ("bad", "Несовместимо", styles.DANGER, styles.DANGER_BG),
        ]
        for key, label, fg, bg in cards:
            card = tk.Frame(
                self.summary_frame, bg=bg,
                bd=0, highlightthickness=1,
                highlightbackground=styles.BORDER,
            )
            card.pack(side="left", padx=(0, 6), ipadx=10, ipady=6)

            num = tk.Label(
                card, text="0", bg=bg, fg=fg,
                font=("Segoe UI", 18, "bold"),
            )
            num.pack(anchor="w", padx=10, pady=(4, 0))

            tk.Label(
                card, text=label, bg=bg, fg=styles.MUTED,
                font=styles.FONT_SMALL,
            ).pack(anchor="w", padx=10, pady=(0, 6))

            self._summary_labels[key] = num

    def _render_summary(self, results: list):
        total = len(results)
        n_ok = sum(1 for r in results if r.get("status") == "Совместим")
        n_lim = sum(1 for r in results if r.get("status") == "Ограниченно")
        n_bad = sum(1 for r in results if r.get("status") == "Несовместим")

        self._summary_labels["total"].config(text=str(total))
        self._summary_labels["ok"].config(text=str(n_ok))
        self._summary_labels["limited"].config(text=str(n_lim))
        self._summary_labels["bad"].config(text=str(n_bad))

    # ============================================================
    # ПРОВЕРКА ПАРАМЕТРОВ (сохранено из старой версии)
    # ============================================================

    @staticmethod
    def _show_parameter_errors(params):
        errors = params.get("_errors", [])
        if errors:
            messagebox.showerror(
                "Некорректные параметры",
                "\n".join(str(e) for e in errors),
            )
            return True
        return False

    @staticmethod
    def _is_finite_number(value):
        try:
            return math.isfinite(float(value))
        except (TypeError, ValueError, OverflowError):
            return False

    def _collect_valid_params(self):
        fluid_page = self.main.get_page("Fluid")
        params = fluid_page.collect_process_params()

        if not params:
            messagebox.showerror(
                "Ошибка",
                "Не удалось прочитать параметры. "
                "Проверьте поля на странице «Жидкость».",
            )
            return None

        if self._show_parameter_errors(params):
            return None

        required = (
            "flow", "temp", "pressure", "density", "viscosity",
            "sound_speed", "conductivity", "pipe_outer_mm",
            "pipe_wall_mm",
        )
        missing = [k for k in required if k not in params]
        if missing:
            messagebox.showerror(
                "Ошибка",
                "Не удалось получить все параметры расчёта. "
                "Проверьте страницу «Жидкость».",
            )
            return None

        invalid = [
            k for k in required
            if not self._is_finite_number(params[k])
        ]
        if invalid:
            messagebox.showerror(
                "Некорректные параметры",
                "Все числовые параметры должны быть конечными числами.",
            )
            return None

        # Остальные физические проверки — в fluid_page.collect_process_params.
        # Здесь только перехватываем недопустимые значения, если они проскочили.
        if params["flow"] <= 0:
            messagebox.showerror(
                "Некорректный расход",
                "Расход должен быть больше нуля.",
            )
            return None

        return params

    # ============================================================
    # РАСЧЁТ
    # ============================================================

    def calculate(self):
        principle = self.main.context.get("principle") or ""
        if not principle:
            messagebox.showwarning(
                "Не выбран принцип",
                "Выберите принцип измерения на странице «Принцип».",
            )
            return

        params = self._collect_valid_params()
        if params is None:
            return

        extra_page = self.main.get_page("Extra")
        safety = extra_page.get_safety_margin()
        if safety is None:
            messagebox.showerror(
                "Некорректный коэффициент запаса",
                "Введите число от 0 до 100 в поле "
                "«Коэффициент запаса по расходу».",
            )
            return

        flow = params["flow"] * (1 + safety)
        if not math.isfinite(flow):
            messagebox.showerror(
                "Ошибка расчёта",
                "Расход с учётом запаса не является конечным числом.",
            )
            return

        selected_models = self.main.context.get("device_selection") or set()
        if not selected_models:
            messagebox.showwarning(
                "Не выбраны устройства",
                "Отметьте хотя бы одну модель на странице «Расходомеры».",
            )
            return

        results = []
        for model in sorted(selected_models):
            device = self.device_repo.get_by_model(model)
            if not device:
                continue

            try:
                status, msg = sizing.check_compatibility(
                    device=device,
                    flow=flow,
                    temp=params["temp"],
                    pressure=params["pressure"],
                    density=params["density"],
                    viscosity=params["viscosity"],
                    sound_speed=params["sound_speed"],
                    conductivity=params["conductivity"],
                    pipe_outer_mm=params["pipe_outer_mm"],
                    pipe_wall_mm=params["pipe_wall_mm"],
                )
            except (TypeError, ValueError, OverflowError) as exc:
                status = sizing.STATUS_LIMITED
                msg = f"Не удалось выполнить проверку: {exc}"

            status_label = sizing.STATUS_LABEL.get(status, status)

            results.append({
                "device_model": model,
                "device_type": device.type,
                "device_id": device.id,
                "status": status_label,
                "message": msg,
                "flow": flow,
                "temp": params["temp"],
                "pressure": params["pressure"],
                "accuracy": device.accuracy,
            })

        self._results_all = results
        self.main.context["sizing_results"] = results
        self._render_summary(results)
        self._apply_filter()

        if not results:
            self.summary.config(
                text="Результатов нет: проверьте выбранные модели "
                     "и каталог приборов."
            )
        else:
            self.summary.config(text="")

    def _clear_table(self):
        if self.tree is not None:
            for item in self.tree.get_children():
                self.tree.delete(item)
        self._results_all = []
        if hasattr(self, "summary"):
            self.summary.config(text="")
        self._render_summary([])
        self.main.context["sizing_results"] = []

    # ============================================================
    # ФИЛЬТР + СОРТИРОВКА
    # ============================================================

    def _apply_filter(self):
        if self.tree is None:
            return

        mode = self.filter_var.get()
        rows = list(self._results_all)

        if mode != "Все":
            rows = [r for r in rows if r.get("status") == mode]

        self._render_table(rows)

        if not self._results_all:
            self.filter_hint.config(text="")
            return

        shown = len(rows)
        total = len(self._results_all)
        if mode == "Все":
            self.filter_hint.config(text=f"показано: {total}")
        else:
            self.filter_hint.config(
                text=f"показано: {shown} из {total}"
            )

    def _render_table(self, rows: list):
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Сортировка (по выбранной колонке)
        key = SORT_KEYS.get(self._sort_column, "status_rank")
        rows = sorted(
            rows,
            key=lambda r: self._sort_value(r, key),
            reverse=self._sort_reverse,
        )

        for r in rows:
            status = r.get("status", "")
            tag = {
                "Совместим": "ok",
                "Ограниченно": "limited",
                "Несовместим": "bad",
            }.get(status, "")

            _, _, icon = styles.status_colors(status)
            status_text = f"{icon}  {status}" if status else "—"

            self.tree.insert(
                "", tk.END,
                iid=r.get("device_model", ""),
                values=(
                    r.get("device_model", ""),
                    r.get("device_type", ""),
                    status_text,
                    f"{r.get('flow', 0.0):.2f}",
                    r.get("message", ""),
                ),
                tags=(tag,),
            )

    @staticmethod
    def _sort_value(r: dict, key: str):
        if key == "status_rank":
            return {
                "Совместим": 0,
                "Ограниченно": 1,
                "Несовместим": 2,
            }.get(r.get("status", ""), 3)
        if key == "flow":
            try:
                return float(r.get("flow") or 0.0)
            except (TypeError, ValueError):
                return 0.0
        return str(r.get(key, "")).lower()

    def _sort_by(self, column: str):
        if self._sort_column == column:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_column = column
            self._sort_reverse = False
        self._apply_filter()

    # ============================================================
    # ПЕРЕРИСОВКА ПОСЛЕ ЗАГРУЗКИ ПРОЕКТА
    # ============================================================

    def refresh(self):
        """Восстанавливает таблицу и сводку из context."""
        if self.tree is None:
            return

        results = self.main.context.get("sizing_results") or []
        self._results_all = list(results)
        self._render_summary(self._results_all)
        self._apply_filter()

        if results:
            self.summary.config(text="")
        else:
            self.summary.config(text="")

    # ============================================================
    # ПОДРОБНОСТИ ПРИБОРА
    # ============================================================

    def _show_device_details(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return

        model = self.tree.item(selection[0])["values"][0]
        device = self.device_repo.get_by_model(model)
        if not device:
            return

        win = tk.Toplevel(self)
        win.title(f"Детали: {device.model}")
        win.geometry("620x520")
        win.configure(bg=styles.BG)
        win.transient(self)

        text = tk.Text(
            win, wrap="word", font=styles.FONT_MONO,
            bg=styles.INPUT_BG, fg=styles.FG, relief="flat",
        )
        text.pack(fill="both", expand=True, padx=12, pady=12)

        info = [
            f"Модель: {device.model}",
            f"Производитель: {device.manufacturer or '—'}",
            f"Тип: {device.type}",
            f"Описание: {device.description or '—'}",
            "",
            f"Расход: {device.min_flow:g} – {device.max_flow:g} м³/ч",
            f"Температура: {device.min_temp:g} – {device.max_temp:g} °C",
            f"Макс. давление: {device.max_pressure:g} бар",
            f"Точность: {device.accuracy:g} %",
        ]

        if device.min_sound_speed is not None:
            if device.max_sound_speed is not None:
                info.append(
                    f"Скорость звука: "
                    f"{device.min_sound_speed:g} – "
                    f"{device.max_sound_speed:g} м/с"
                )
            else:
                info.append(
                    f"Скорость звука: от "
                    f"{device.min_sound_speed:g} м/с"
                )

        if device.min_conductivity is not None:
            info.append(
                f"Мин. проводимость: "
                f"{device.min_conductivity:g} мкСм/см"
            )
        if device.min_reynolds is not None:
            info.append(f"Мин. Re: {device.min_reynolds:g}")
        if device.datasheet_url:
            info.append("")
            info.append(f"Документация: {device.datasheet_url}")

        # Результат проверки (если есть)
        for r in self._results_all:
            if r.get("device_model") == model:
                info.append("")
                info.append("РЕЗУЛЬТАТ ПРОВЕРКИ")
                info.append(f"  Статус: {r.get('status', '—')}")
                info.append(f"  Пояснение: {r.get('message', '—')}")
                break

        text.insert("1.0", "\n".join(info))
        text.config(state="disabled")

    # ============================================================
    # СРАВНЕНИЕ ПРИБОРОВ (ТЗ п. 3.2)
    # ============================================================

    def _compare_selected(self):
        selection = self.tree.selection()
        if len(selection) < 2:
            messagebox.showinfo(
                "Сравнение",
                "Выделите два или больше прибора в таблице "
                "(Ctrl+клик), затем нажмите «Сравнить выделенные»."
            )
            return

        models = [
            self.tree.item(item)["values"][0] for item in selection
        ]
        devices = []
        for m in models:
            d = self.device_repo.get_by_model(m)
            if d:
                devices.append(d)

        if len(devices) < 2:
            messagebox.showwarning(
                "Сравнение",
                "Не удалось найти выбранные приборы в каталоге."
            )
            return

        self._show_compare_window(devices)

    def _show_compare_window(self, devices: list):
        win = tk.Toplevel(self)
        win.title("Сравнение приборов")
        win.geometry("1000x620")
        win.configure(bg=styles.BG)
        win.transient(self)

        tk.Label(
            win, text="Сравнение характеристик и результатов",
            font=styles.FONT_TITLE, bg=styles.BG, fg=styles.FG,
        ).pack(anchor="w", padx=16, pady=(12, 6))

        # Ряды характеристик
        rows_data = [
            ("Производитель", "manufacturer"),
            ("Тип", "type"),
            ("Мин. расход, м³/ч", "min_flow"),
            ("Макс. расход, м³/ч", "max_flow"),
            ("Температура, °C", "_temp_range"),
            ("Макс. давление, бар", "max_pressure"),
            ("Точность, %", "accuracy"),
            ("Мин. проводимость, мкСм/см", "min_conductivity"),
            ("Мин. Re", "min_reynolds"),
            ("Скорость звука, м/с", "_sound_range"),
            ("Документация", "datasheet_url"),
        ]

        cols = ["Характеристика"] + [d.model for d in devices]
        tree_frame = tk.Frame(win, bg=styles.BG)
        tree_frame.pack(fill="both", expand=True, padx=16, pady=6)

        tree = ttk.Treeview(
            tree_frame, columns=cols, show="headings", height=12,
        )
        tree.heading("Характеристика", text="Характеристика")
        tree.column("Характеристика", width=220, anchor="w")

        for col in cols[1:]:
            tree.heading(col, text=col)
            tree.column(col, width=180, anchor="w")

        scroll = ttk.Scrollbar(
            tree_frame, orient="vertical", command=tree.yview,
        )
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        for label, attr in rows_data:
            row = [label]
            for d in devices:
                row.append(self._device_value(d, attr))
            tree.insert("", tk.END, values=row)

        # --- Статусы из результатов (если есть) ---
        if self._results_all:
            for label, key in [
                ("Статус проверки", "status"),
                ("Пояснение", "message"),
                ("Расход в расчёте", "_flow"),
            ]:
                row = [label]
                for d in devices:
                    r = next(
                        (x for x in self._results_all
                         if x.get("device_model") == d.model), None,
                    )
                    if r is None:
                        row.append("—")
                    elif key == "_flow":
                        row.append(f"{r.get('flow', 0):.2f} м³/ч")
                    else:
                        row.append(str(r.get(key, "—")))
                tree.insert("", tk.END, values=row)

        # --- Рекомендация: лучший из выбранных ---
        best = self._rank_devices(devices)[0] if devices else None
        if best:
            tk.Label(
                win,
                text=(
                    f"Предпочтительный вариант (по совокупности "
                    f"характеристик): {best.model}"
                ),
                font=styles.FONT_SUBTITLE, bg=styles.ACCENT_LIGHT,
                fg=styles.ACCENT, padx=10, pady=6,
            ).pack(fill="x", padx=16, pady=(6, 10))

        tk.Button(
            win, text="Закрыть", command=win.destroy,
            bg="#bdc3c7", bd=0, padx=16, pady=5,
        ).pack(pady=(0, 12))

    @staticmethod
    def _device_value(device, attr: str) -> str:
        if attr == "_temp_range":
            return f"{device.min_temp:g} … {device.max_temp:g}"
        if attr == "_sound_range":
            if device.min_sound_speed is None and device.max_sound_speed is None:
                return "—"
            lo = (f"{device.min_sound_speed:g}"
                  if device.min_sound_speed is not None else "—")
            hi = (f"{device.max_sound_speed:g}"
                  if device.max_sound_speed is not None else "—")
            return f"{lo} … {hi}"
        val = getattr(device, attr, None)
        if val is None or val == "":
            return "—"
        if isinstance(val, float):
            return f"{val:g}"
        return str(val)

    # ============================================================
    # РАНЖИРОВАНИЕ (ТЗ п. 3.5.5 — прозрачное)
    # ============================================================

    def _rank_devices(self, devices: list) -> list:
        """Возвращает приборы, отсортированные «лучшие первыми».

        Логика (для пользователя объясняется в карточке «Подробности»):
          1. Сначала совместимые, потом ограниченные, потом несовместимые.
          2. Внутри группы — по количеству ограничений (меньше = лучше).
          3. При равенстве — по точности (меньше = лучше).
        """
        def score(d):
            status = "—"
            msg = ""
            for r in self._results_all:
                if r.get("device_model") == d.model:
                    status = r.get("status", "")
                    msg = r.get("message", "")
                    break

            status_rank = {
                "Совместим": 0,
                "Ограниченно": 1,
                "Несовместим": 2,
            }.get(status, 3)

            # Количество ограничений — считаем точки с запятой в message
            n_limits = msg.count(";") if msg else 0
            accuracy = d.accuracy if d.accuracy > 0 else 999.0

            return (status_rank, n_limits, accuracy)

        return sorted(devices, key=score)

    # ============================================================
    # ЭКСПОРТ В PDF (быстрая кнопка)
    # ============================================================

    def _export_pdf(self):
        if not self._results_all:
            messagebox.showwarning(
                "PDF",
                "Сначала выполните расчёт или загрузите проект "
                "с результатами."
            )
            return
        self.main._on_pdf()

    # ============================================================
    # AI-РЕКОМЕНДАЦИЯ (сохранено из старой версии)
    # ============================================================

    def _ai_recommend(self):
        if ai_service is None or SYSTEM_SIZING is None:
            messagebox.showerror(
                "AI-рекомендация",
                "Модуль ИИ-помощника недоступен.\n\n"
                "В файле sizing_app/services/ai_service.py "
                "отсутствует константа SYSTEM_SIZING.",
            )
            return

        ok, msg = ai_service.is_configured()
        if not ok:
            messagebox.showerror(
                "AI-рекомендация",
                "ИИ не настроен.\n\n" + msg,
            )
            return

        params = self._collect_valid_params()
        if params is None:
            return

        fluid_obj = self.main.context.get("fluid")
        fluid_name = fluid_obj.name if fluid_obj else "—"
        principle = self.main.context.get("principle") or "не выбран"

        results = self._results_all
        results_text = "\n".join(
            f"- {r['device_model']} ({r['device_type']}): "
            f"{r['status']} — {r['message']}"
            for r in results
        ) or "Расчёт ещё не выполнялся."

        prompt = f"""Проанализируй условия подбора расходомера.

Вещество: {fluid_name}
Плотность: {params['density']} кг/м³
Вязкость: {params['viscosity']} мПа·с
Температура: {params['temp']} °C
Давление: {params['pressure']} бар
Расход: {params['flow']} м³/ч
Скорость звука: {params['sound_speed']} м/с
Проводимость: {params['conductivity']} мкС/см
Диаметр трубы (наружный): {params['pipe_outer_mm']} мм
Толщина стенки: {params['pipe_wall_mm']} мм
Принцип: {principle}

Результаты автоматического расчёта:
{results_text}

Дай:
1. Какие принципы измерения могут подойти и почему.
2. Что необходимо проверить дополнительно.
3. Какой из выбранных приборов выглядит наиболее подходящим.

Не утверждай, что прибор подходит окончательно, если для вывода
недостаточно данных паспорта или условий эксплуатации.
"""

        win = tk.Toplevel(self)
        win.title("AI-рекомендация")
        win.geometry("720x520")
        win.configure(bg=styles.BG)
        win.transient(self)

        tk.Label(
            win, text="🤖 Анализ от GigaChat",
            font=styles.FONT_TITLE, bg=styles.BG, fg=styles.FG,
        ).pack(pady=8)

        text = tk.Text(
            win, wrap="word", font=styles.FONT_BODY,
            bg=styles.INPUT_BG, fg=styles.FG, relief="solid", bd=1,
        )
        text.pack(fill="both", expand=True, padx=10, pady=10)
        text.insert("1.0", "Анализирую условия… подождите.")
        text.config(state="disabled")

        scroll = tk.Scrollbar(win, command=text.yview)
        scroll.pack(side="right", fill="y")
        text.config(yscrollcommand=scroll.set)

        tk.Button(
            win, text="Закрыть", command=win.destroy,
            bg="#bdc3c7", bd=0, padx=15, pady=5,
        ).pack(pady=8)

        result_queue: "queue.Queue[tuple[bool, str]]" = queue.Queue()

        def worker():
            try:
                success, answer = ai_service.ask(
                    prompt, system=SYSTEM_SIZING
                )
            except Exception as exc:
                success, answer = False, f"Исключение: {exc}"
            result_queue.put((success, answer))

        def poll():
            try:
                if not win.winfo_exists():
                    return
            except tk.TclError:
                return

            try:
                success, answer = result_queue.get_nowait()
            except queue.Empty:
                try:
                    self.after(150, poll)
                except tk.TclError:
                    pass
                return

            try:
                text.config(state="normal")
                text.delete("1.0", "end")
                if success:
                    text.insert("1.0", str(answer).strip())
                else:
                    text.insert(
                        "1.0",
                        "⚠ Ошибка при обращении к ИИ:\n\n" + str(answer),
                    )
                text.config(state="disabled")
            except tk.TclError:
                return

        threading.Thread(target=worker, daemon=True).start()
        try:
            self.after(150, poll)
        except tk.TclError:
            pass