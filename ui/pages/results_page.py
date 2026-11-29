"""Страница «Результаты» — расчёт, таблица и AI-рекомендация."""

import math
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage
from sizing_app.data.repositories import DeviceRepository
from sizing_app.core import sizing

# Импорт ИИ-сервиса сделан устойчивым: если константы SYSTEM_SIZING
# ещё нет в ai_service.py, страница не падает, а сообщает об этом.
try:
    from sizing_app.services.ai_service import ai_service, SYSTEM_SIZING
except ImportError:
    ai_service = None
    SYSTEM_SIZING = None


class ResultsPage(BasePage):
    def build(self):
        self.device_repo = DeviceRepository()
        self.tree = None

        self.title("Результаты подбора")

        # Кнопки управления
        btn_frame = tk.Frame(self, bg=styles.BG)
        btn_frame.pack(pady=5)

        tk.Button(
            btn_frame,
            text="🚀 Выполнить расчёт",
            command=self.calculate,
            font=styles.FONT_SUBTITLE,
            bg=styles.SUCCESS,
            fg="white",
            bd=0,
            padx=20,
            pady=5,
        ).pack(side="left", padx=10)

        tk.Button(
            btn_frame,
            text="🗑️ Очистить",
            command=self._clear_table,
            bg=styles.DANGER,
            fg="white",
            bd=0,
            padx=15,
            pady=5,
        ).pack(side="left", padx=10)

        tk.Button(
            btn_frame,
            text="🤖 AI-рекомендация",
            command=self._ai_recommend,
            bg="#8e44ad",
            fg="white",
            bd=0,
            padx=15,
            pady=5,
        ).pack(side="left", padx=10)

        # Таблица результатов
        columns = (
            "Модель",
            "Тип",
            "Совместимость",
            "Расход (м³/ч)",
            "Примечание",
        )

        self.tree = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            height=15,
        )

        widths = (200, 130, 130, 130, 400)

        for col, width in zip(columns, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="w")

        self.tree.pack(
            pady=10,
            padx=20,
            fill="both",
            expand=True,
        )

        self.tree.tag_configure("ok", foreground="#1e8449")
        self.tree.tag_configure("limited", foreground="#b9770e")
        self.tree.tag_configure("bad", foreground="#a93226")

        self.tree.bind(
            "<Double-1>",
            self._show_device_details,
        )

        # Итоговая строка
        self.summary = tk.Label(
            self,
            text="",
            bg=styles.BG,
            fg=styles.MUTED,
            font=styles.FONT_BODY,
        )
        self.summary.pack(pady=5)

    # ============================================================
    # ПРОВЕРКА ПАРАМЕТРОВ
    # ============================================================

    @staticmethod
    def _show_parameter_errors(params):
        """Показывает ошибки, возвращённые страницей параметров."""
        errors = params.get("_errors", [])

        if errors:
            messagebox.showerror(
                "Некорректные параметры",
                "\n".join(str(error) for error in errors),
            )
            return True

        return False

    @staticmethod
    def _is_finite_number(value):
        """Проверяет, что значение можно считать конечным числом."""
        try:
            return math.isfinite(float(value))
        except (TypeError, ValueError, OverflowError):
            return False

    def _collect_valid_params(self):
        """Собирает параметры среды и не допускает ошибочные значения."""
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
            "flow",
            "temp",
            "pressure",
            "density",
            "viscosity",
            "sound_speed",
            "conductivity",
            "pipe_outer_mm",
            "pipe_wall_mm",
        )

        missing = [key for key in required if key not in params]

        if missing:
            messagebox.showerror(
                "Ошибка",
                "Не удалось получить все параметры расчёта. "
                "Проверьте страницу «Жидкость».",
            )
            return None

        invalid = [
            key for key in required
            if not self._is_finite_number(params[key])
        ]

        if invalid:
            messagebox.showerror(
                "Некорректные параметры",
                "Все числовые параметры должны быть конечными числами.",
            )
            return None

        if params["flow"] <= 0:
            messagebox.showerror(
                "Некорректный расход",
                "Расход должен быть больше нуля.",
            )
            return None

        if params["density"] <= 0:
            messagebox.showerror(
                "Некорректная плотность",
                "Плотность должна быть больше нуля.",
            )
            return None

        if params["viscosity"] <= 0:
            messagebox.showerror(
                "Некорректная вязкость",
                "Вязкость должна быть больше нуля.",
            )
            return None

        if params["temp"] < -273.15:
            messagebox.showerror(
                "Некорректная температура",
                "Температура не может быть ниже абсолютного нуля.",
            )
            return None

        if params["pressure"] < 0:
            messagebox.showerror(
                "Некорректное давление",
                "Давление не может быть отрицательным.",
            )
            return None

        if params["sound_speed"] < 0:
            messagebox.showerror(
                "Некорректная скорость звука",
                "Скорость звука не может быть отрицательной.",
            )
            return None

        if params["conductivity"] < 0:
            messagebox.showerror(
                "Некорректная проводимость",
                "Проводимость не может быть отрицательной.",
            )
            return None

        if params["pipe_outer_mm"] < 0 or params["pipe_wall_mm"] < 0:
            messagebox.showerror(
                "Некорректная геометрия",
                "Диаметр трубы и толщина стенки не могут быть отрицательными.",
            )
            return None

        if (
            params["pipe_outer_mm"] > 0
            and 2 * params["pipe_wall_mm"] >= params["pipe_outer_mm"]
        ):
            messagebox.showerror(
                "Некорректная геометрия",
                "Толщина стенки должна быть меньше половины наружного диаметра.",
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

        # Коэффициент запаса проверяем отдельно.
        extra_page = self.main.get_page("Extra")
        safety = extra_page.get_safety_margin()

        if safety is None or not self._is_finite_number(safety):
            messagebox.showerror(
                "Некорректный коэффициент запаса",
                "Введите число от 0 до 100 в поле "
                "«Коэффициент запаса по расходу».",
            )
            return

        if not 0 <= safety <= 1:
            messagebox.showerror(
                "Некорректный коэффициент запаса",
                "Коэффициент запаса должен быть от 0 до 100%.",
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
                "Отметьте хотя бы одну модель на странице «Устройства».",
            )
            return

        self._clear_table()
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

            tag = {
                sizing.STATUS_OK: "ok",
                sizing.STATUS_LIMITED: "limited",
                sizing.STATUS_INCOMPATIBLE: "bad",
            }.get(status, "")

            self.tree.insert(
                "",
                tk.END,
                values=(
                    model,
                    device.type,
                    status_label,
                    f"{flow:.2f}",
                    msg,
                ),
                tags=(tag,),
            )

            results.append({
                "device_model": model,
                "device_type": device.type,
                "device_id": device.id,
                "status": status_label,
                "message": msg,
                "flow": flow,
                "temp": params["temp"],
                "pressure": params["pressure"],
            })

        self.main.context["sizing_results"] = results

        n_ok = sum(
            1 for r in results
            if r["status"] == sizing.STATUS_LABEL[sizing.STATUS_OK]
        )
        n_limited = sum(
            1 for r in results
            if r["status"] == sizing.STATUS_LABEL[sizing.STATUS_LIMITED]
        )
        n_bad = sum(
            1 for r in results
            if r["status"] == sizing.STATUS_LABEL[sizing.STATUS_INCOMPATIBLE]
        )

        if not results:
            self.summary.config(
                text="Результатов нет: проверьте выбранные модели и каталог приборов."
            )
            return

        self.summary.config(
            text=(
                f"Всего: {len(results)} | "
                f"Совместимо: {n_ok} | "
                f"Ограниченно: {n_limited} | "
                f"Несовместимо: {n_bad}"
            )
        )

    def _clear_table(self):
        if self.tree is not None:
            for item in self.tree.get_children():
                self.tree.delete(item)

        if hasattr(self, "summary"):
            self.summary.config(text="")

        self.main.context["sizing_results"] = []

    # ============================================================
    # ПОДРОБНОСТИ О ПРИБОРЕ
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
        win.geometry("560x480")
        win.configure(bg=styles.BG)

        text = tk.Text(
            win,
            wrap="word",
            font=styles.FONT_MONO,
            bg=styles.INPUT_BG,
            fg=styles.FG,
            relief="flat",
        )
        text.pack(fill="both", expand=True, padx=10, pady=10)

        info = [
            f"Модель: {device.model}",
            f"Тип: {device.type}",
            f"Описание: {device.description}",
            "",
            f"Диапазон расхода: {device.min_flow:g} – "
            f"{device.max_flow:g} м³/ч",
            f"Температура: {device.min_temp:g} – "
            f"{device.max_temp:g} °C",
            f"Макс. давление: {device.max_pressure:g} бар",
            f"Точность: {device.accuracy:g} %",
        ]

        if device.min_sound_speed is not None:
            if device.max_sound_speed is not None:
                info.append(
                    f"Скорость звука: {device.min_sound_speed:g} – "
                    f"{device.max_sound_speed:g} м/с"
                )
            else:
                info.append(
                    f"Минимальная скорость звука: "
                    f"{device.min_sound_speed:g} м/с"
                )

        if device.min_conductivity is not None:
            info.append(
                f"Мин. проводимость: {device.min_conductivity:g} мкС/см"
            )

        if device.min_reynolds is not None:
            info.append(f"Мин. Re: {device.min_reynolds:g}")

        if device.manufacturer:
            info.append(f"Производитель: {device.manufacturer}")

        if device.datasheet_url:
            info.append(f"Даташит: {device.datasheet_url}")

        text.insert("1.0", "\n".join(info))
        text.config(state="disabled")

    # ============================================================
    # AI-РЕКОМЕНДАЦИЯ
    # ============================================================

    def _ai_recommend(self):
        """Просит ИИ проанализировать параметры и рекомендовать приборы."""
        if ai_service is None or SYSTEM_SIZING is None:
            messagebox.showerror(
                "AI-рекомендация",
                "Модуль ИИ-помощника недоступен.\n\n"
                "В файле sizing_app/services/ai_service.py отсутствует "
                "константа SYSTEM_SIZING.\n"
                "Добавьте её — и функция станет доступна.",
            )
            return

        ok, msg = ai_service.is_configured()

        if not ok:
            messagebox.showerror(
                "AI-рекомендация",
                "ИИ не настроен.\n\n"
                + msg
                + "\n\nПошаговая инструкция:\n"
                "1. Откройте config.ini.\n"
                "2. Заполните секцию [ai]: provider = gigachat, api_key = ...\n"
                "3. Сохраните файл и перезапустите приложение.",
            )
            return

        params = self._collect_valid_params()

        if params is None:
            return

        fluid_obj = self.main.context.get("fluid")
        fluid_name = fluid_obj.name if fluid_obj else "—"
        principle = self.main.context.get("principle") or "не выбран"

        results = self.main.context.get("sizing_results") or []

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

        header = tk.Label(
            win,
            text="🤖 Анализ от GigaChat",
            font=styles.FONT_TITLE,
            bg=styles.BG,
            fg=styles.FG,
        )
        header.pack(pady=8)

        text = tk.Text(
            win,
            wrap="word",
            font=styles.FONT_BODY,
            bg=styles.INPUT_BG,
            fg=styles.FG,
            relief="solid",
            bd=1,
        )
        text.pack(fill="both", expand=True, padx=10, pady=10)
        text.insert("1.0", "Анализирую условия… подождите.")
        text.config(state="disabled")

        scroll = tk.Scrollbar(win, command=text.yview)
        scroll.pack(side="right", fill="y")
        text.config(yscrollcommand=scroll.set)

        tk.Button(
            win,
            text="Закрыть",
            command=win.destroy,
            bg="#bdc3c7",
            bd=0,
            padx=15,
            pady=5,
        ).pack(pady=8)

        # ---------------------------------------------------------
        # Фоновый запрос + безопасная доставка результата в UI.
        # Рабочий поток только кладёт данные в очередь.
        # Все обращения к Tkinter — из главного потока через after().
        # ---------------------------------------------------------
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
            # Если окно закрыто пользователем — прекращаем опрос.
            try:
                if not win.winfo_exists():
                    return
            except tk.TclError:
                return

            try:
                success, answer = result_queue.get_nowait()
            except queue.Empty:
                # Окно могло быть закрыто между проверкой и планированием.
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
                        "⚠ Ошибка при обращении к ИИ:\n\n"
                        + str(answer),
                    )

                text.config(state="disabled")
            except tk.TclError:
                # Окно успели закрыть между проверкой и вставкой.
                return

        threading.Thread(target=worker, daemon=True).start()
        try:
            self.after(150, poll)
        except tk.TclError:
            pass