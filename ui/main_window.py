import os
import tempfile
import tkinter as tk
from tkinter import messagebox, simpledialog

from sizing_app.ui import styles
from sizing_app.ui.pages.project_page import ProjectPage
from sizing_app.ui.pages.principle_page import PrinciplePage
from sizing_app.ui.pages.devices_page import DevicesPage
from sizing_app.ui.pages.fluid_page import FluidPage
from sizing_app.ui.pages.extra_page import ExtraPage
from sizing_app.ui.pages.results_page import ResultsPage
from sizing_app.ui.pages.admin_page import AdminPage
from sizing_app.ui.pages.ai_page import AIPage
from sizing_app.services import pdf_service, email_service, project_service


# ============================================================
# ВСПЛЫВАЮЩАЯ ПОДСКАЗКА
# ============================================================
class Tooltip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip = None
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")

    def _show(self, _event=None):
        if self.tip:
            return
        x = self.widget.winfo_rootx() + 4
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(
            self.tip, text=self.text, bg=styles.TOOLBAR_BG, fg=styles.TOOLBAR_FG,
            font=styles.FONT_SMALL, padx=8, pady=4, bd=0,
        ).pack()

    def _hide(self, _event=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None


# ============================================================
# ГЛАВНОЕ ОКНО
# ============================================================
class MainWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Расчёт расходомеров")
        self.root.geometry("1300x850")
        self.root.minsize(1100, 750)

        styles.setup_ttk_styles(self.root)

        self.PAGES = {
            "Project": ProjectPage,
            "Principle": PrinciplePage,
            "Fluid": FluidPage,
            "Devices": DevicesPage,
            "Extra": ExtraPage,
            "Results": ResultsPage,
            "Admin": AdminPage,
            "AI": AIPage,
        }

        self.page_instances = {}
        self.current_page_key = None
        self.nav_buttons: dict[str, tk.Button] = {}

        self.context = {
            "principle": None,
            "fluid": None,
            "device_selection": set(),
            "project": None,
            "project_id": None,
            "sizing_results": [],
        }

        self._build_header()
        self._build_body()
        self._build_statusbar()

        self.show_page("Project")

    # ============================================================
    # ШАПКА (ТЗ п. 4.2)
    # ============================================================
    def _build_header(self):
        header = tk.Frame(self.root, bg=styles.TOOLBAR_BG, height=52)
        header.pack(side="top", fill="x")
        header.pack_propagate(False)

        # Левая часть шапки (Информация о проекте)
        left = tk.Frame(header, bg=styles.TOOLBAR_BG)
        left.pack(side="left", fill="y", padx=16)

        self.header_title = tk.Label(
            left, text="Новый проект",
            font=styles.FONT_SUBTITLE,
            bg=styles.TOOLBAR_BG, fg=styles.TOOLBAR_FG,
            anchor="w",
        )
        self.header_title.pack(side="left", pady=14)

        self.header_state = tk.Label(
            left, text="", font=styles.FONT_SMALL,
            bg=styles.TOOLBAR_BG, fg=styles.MINT,
        )
        self.header_state.pack(side="left", padx=(12, 0), pady=14)

        # Правая часть шапки (Кнопки действий)
        right = tk.Frame(header, bg=styles.TOOLBAR_BG)
        right.pack(side="right", fill="y", padx=12)

        actions = [
            ("Новый", "Новый проект", self._on_new),
            ("Загрузить", "Загрузить проект", self._on_load),
            ("Сохранить", "Сохранить", self._on_save),
            ("PDF", "Экспорт в PDF", self._on_pdf),
            ("Email", "Отправить по email", self._on_email),
            ("Помощь", "Помощь", self._on_help),
        ]
        for text, tip, cmd in actions:
            btn = tk.Button(
                right, text=text, command=cmd,
                font=styles.FONT_TOOLBAR,
                bg=styles.TOOLBAR_BG, fg=styles.TOOLBAR_FG,
                bd=0, padx=10, pady=6,
                activebackground=styles.TOOLBAR_BTN_ACTIVE,
                activeforeground="white",
                cursor="hand2"
            )
            btn.pack(side="left", padx=2)
            Tooltip(btn, tip)

    # ============================================================
    # ОСНОВНАЯ ОБЛАСТЬ: SIDEBAR + MAIN
    # ============================================================
    def _build_body(self):
        body = tk.Frame(self.root, bg=styles.BG)
        body.pack(side="top", fill="both", expand=True)

        # ---- Боковая навигация (Светлая, современная) ----
        sidebar = tk.Frame(body, bg=styles.SURFACE, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Легкая линия-разделитель справа от сайдбара
        tk.Frame(body, bg=styles.BORDER, width=1).pack(side="left", fill="y")

        nav_items = [
            ("Проект", "Project"),
            ("Принцип", "Principle"),
            ("Среда и труба", "Fluid"),
            ("Расходомеры", "Devices"),
            ("Дополнительно", "Extra"),
            ("Результаты", "Results"),
            ("База данных", "Admin"),
            ("ИИ-помощник", "AI"),
        ]
        
        # Контейнер для отступов сверху/снизу
        nav_frame = tk.Frame(sidebar, bg=styles.SURFACE)
        nav_frame.pack(fill="both", expand=True, pady=12, padx=8)

        for text, key in nav_items:
            btn = tk.Button(
                nav_frame, text=text, anchor="w",
                font=styles.FONT_BODY,
                bg=styles.SURFACE, fg=styles.FG,
                bd=0, padx=16, pady=10,
                activebackground=styles.MINT,
                activeforeground=styles.PRIMARY,
                cursor="hand2",
                command=lambda k=key: self.show_page(k),
            )
            btn.pack(fill="x", pady=2)
            self.nav_buttons[key] = btn

        # Рабочая область
        self.main_frame = tk.Frame(body, bg=styles.BG)
        self.main_frame.pack(side="left", fill="both", expand=True,
                              padx=styles.PAD_PAGE, pady=styles.PAD_PAGE)

    # ============================================================
    # СТРОКА СОСТОЯНИЯ (ТЗ п. 4.2)
    # ============================================================
    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=styles.STATUSBAR_BG, height=26)
        bar.pack(side="bottom", fill="x")
        bar.pack_propagate(False)
        
        # Тонкая линия сверху статусбара
        tk.Frame(bar, bg=styles.BORDER, height=1).pack(side="top", fill="x")

        self.statusbar_text = tk.Label(
            bar, text="Готово", bg=styles.STATUSBAR_BG, fg=styles.MUTED,
            font=styles.FONT_SMALL, anchor="w",
        )
        self.statusbar_text.pack(side="left", padx=12, pady=4)

        self.statusbar_version = tk.Label(
            bar, text="v2.0", bg=styles.STATUSBAR_BG, fg=styles.MUTED,
            font=styles.FONT_SMALL, anchor="e",
        )
        self.statusbar_version.pack(side="right", padx=12, pady=4)

    def set_status(self, text: str):
        try:
            self.statusbar_text.config(text=text)
        except tk.TclError:
            pass

    # ============================================================
    # НАВИГАЦИЯ
    # ============================================================
    def show_page(self, key):
        if self.current_page_key and self.current_page_key in self.page_instances:
            self.page_instances[self.current_page_key].pack_forget()

        if key not in self.page_instances:
            if key not in self.PAGES:
                self.page_instances[key] = self._make_placeholder(key)
            else:
                page_class = self.PAGES[key]
                self.page_instances[key] = page_class(self.main_frame, self)

        self.page_instances[key].pack(fill="both", expand=True)
        self.current_page_key = key

        page = self.page_instances[key]
        if hasattr(page, "on_show"):
            page.on_show()

        self._update_nav_state(key)
        self._update_header()
        self.set_status(f"Раздел: {self._page_label(key)}")

    def _update_nav_state(self, active_key: str):
        for key, btn in self.nav_buttons.items():
            if key == active_key:
                btn.config(
                    bg=styles.PRIMARY, fg="white",
                    font=styles.FONT_HEADING,
                    activebackground=styles.PRIMARY,
                    activeforeground="white"
                )
            else:
                btn.config(
                    bg=styles.SURFACE, fg=styles.FG,
                    font=styles.FONT_BODY,
                    activebackground=styles.MINT,
                    activeforeground=styles.PRIMARY
                )

    def _update_header(self):
        """Обновляет заголовок шапки по данным страницы «Проект»."""
        try:
            page = self.page_instances.get("Project")
            if page is None:
                self.header_title.config(text="Новый проект")
                self.header_state.config(text="")
                return
            data = page.get_data()
            name = (data.get("project_name") or "").strip() or "Новый проект"
            customer = (data.get("customer") or "").strip()

            title = name
            if customer:
                title += f"  ·  {customer}"
            self.header_title.config(text=title)

            pid = self.context.get("project_id")
            if pid:
                self.header_state.config(text=f"ID {pid}")
            else:
                self.header_state.config(text="не сохранён")
        except Exception:
            pass

    @staticmethod
    def _page_label(key: str) -> str:
        return {
            "Project": "Проект",
            "Principle": "Принцип измерения",
            "Fluid": "Среда и трубопровод",
            "Devices": "Расходомеры",
            "Extra": "Дополнительные параметры",
            "Results": "Результаты",
            "Admin": "База данных",
            "AI": "ИИ-помощник",
        }.get(key, key)

    def _make_placeholder(self, key):
        frame = tk.Frame(self.main_frame, bg=styles.BG)
        tk.Label(frame, text=f"Страница «{key}»",
                 font=styles.FONT_TITLE, bg=styles.BG,
                 fg=styles.FG).pack(pady=30)
        tk.Label(frame, text="Будет реализована на следующем этапе.",
                 font=styles.FONT_BODY, bg=styles.BG,
                 fg=styles.MUTED).pack()
        return frame

    # ============================================================
    # ДЕЙСТВИЯ (без изменений по логике)
    # ============================================================
    def _on_new(self):
        if not messagebox.askyesno(
            "Новый проект", "Очистить все поля текущего проекта?"
        ):
            return
        for key, page in self.page_instances.items():
            if hasattr(page, "clear"):
                page.clear()
        self.context["principle"] = None
        self.context["fluid"] = None
        self.context["device_selection"] = set()
        self.context["sizing_results"] = []
        self.context["project_id"] = None
        self._update_header()
        self.set_status("Создан новый проект")

    def _on_save(self):
        ok, msg = project_service.save_current_project(self)
        (messagebox.showinfo if ok else messagebox.showerror)(
            "Сохранение проекта", msg)
        if ok:
            self._update_header()
            self.set_status(msg)

    def _on_save_as(self):
        ok, msg = project_service.save_as_new(self)
        (messagebox.showinfo if ok else messagebox.showerror)(
            "Сохранить как…", msg)
        if ok:
            self._update_header()
            self.set_status(msg)

    def _on_load(self):
        from sizing_app.data.repositories import ProjectRepository

        repo = ProjectRepository()
        all_projects = repo.get_all()
        if not all_projects:
            messagebox.showinfo("Загрузка", "Сохранённых проектов нет.")
            return

        win = tk.Toplevel(self.root)
        win.title("Загрузить проект")
        win.geometry("640x460")
        win.configure(bg=styles.BG)
        win.transient(self.root)
        win.grab_set()

        tk.Label(
            win, text="Выберите проект:", bg=styles.BG,
            fg=styles.FG, font=styles.FONT_SUBTITLE,
        ).pack(anchor="w", padx=15, pady=(12, 4))

        search_bar = tk.Frame(win, bg=styles.BG)
        search_bar.pack(fill="x", padx=15, pady=(0, 4))

        tk.Label(search_bar, text="Поиск:", bg=styles.BG,
                 fg=styles.FG).pack(side="left")

        search_var = tk.StringVar()
        tk.Entry(
            search_bar, textvariable=search_var, width=32,
            relief="solid", bd=1, bg=styles.INPUT_BG,
        ).pack(side="left", padx=6)

        list_frame = tk.Frame(win, bg=styles.BG)
        list_frame.pack(fill="both", expand=True, padx=15, pady=4)

        lb = tk.Listbox(list_frame, font=styles.FONT_BODY, height=12)
        scroll = tk.Scrollbar(
            list_frame, orient="vertical", command=lb.yview
        )
        lb.configure(yscrollcommand=scroll.set)
        lb.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        visible_projects: list = []

        def _render(projects):
            nonlocal visible_projects
            visible_projects = projects
            lb.delete(0, tk.END)
            if not projects:
                lb.insert(tk.END, "  (ничего не найдено)")
                return
            for p in projects:
                updated = getattr(p, "updated_at", "") or p.created_at
                label = (
                    f"[{p.id}] {p.name} — {p.customer or '—'} — "
                    f"изм. {updated[:16]}"
                )
                lb.insert(tk.END, label)

        def _apply_filter(*_):
            query = (search_var.get() or "").strip()
            if query:
                projects = repo.search(query)
            else:
                projects = all_projects
            _render(projects)

        search_var.trace_add("write", _apply_filter)
        _render(all_projects)

        btns = tk.Frame(win, bg=styles.BG)
        btns.pack(fill="x", padx=15, pady=10)

        def _do_load():
            sel = lb.curselection()
            if not sel:
                return
            idx = sel[0]
            if not visible_projects or idx >= len(visible_projects):
                return
            proj = visible_projects[idx]
            try:
                ok, msg = project_service.load_project(self, proj.id)
            except Exception as e:
                win.destroy()
                messagebox.showerror(
                    "Загрузка проекта",
                    f"Не удалось загрузить проект: {e}"
                )
                return
            win.destroy()
            (messagebox.showinfo if ok else messagebox.showerror)(
                "Загрузка проекта", msg
            )
            if ok:
                self._update_header()
                self.set_status(msg)

        def _do_delete():
            sel = lb.curselection()
            if not sel:
                return
            idx = sel[0]
            if not visible_projects or idx >= len(visible_projects):
                return
            proj = visible_projects[idx]
            if not messagebox.askyesno(
                "Удаление проекта",
                f"Удалить проект «{proj.name}»?\n"
                f"Связанные результаты расчёта тоже будут удалены."
            ):
                return
            try:
                repo.delete(proj.id)
            except Exception as e:
                messagebox.showerror("Удаление", f"Ошибка: {e}")
                return
            nonlocal all_projects
            all_projects = repo.get_all()
            _apply_filter()

        lb.bind("<Double-1>", lambda _e: _do_load())

        tk.Button(
            btns, text="Загрузить", command=_do_load,
            bg=styles.ACCENT, fg="white", bd=0, padx=15, pady=5,
            cursor="hand2"
        ).pack(side="left")

        tk.Button(
            btns, text="Удалить", command=_do_delete,
            bg=styles.DANGER, fg="white", bd=0, padx=15, pady=5,
            cursor="hand2"
        ).pack(side="left", padx=6)

        tk.Button(
            btns, text="Отмена", command=win.destroy,
            bg=styles.MUTED, fg="white", bd=0, padx=15, pady=5,
            cursor="hand2"
        ).pack(side="right")

    def _on_pdf(self):
        results = self.context.get("sizing_results") or []
        if not results:
            messagebox.showwarning(
                "PDF",
                "Сначала выполните расчёт на странице «Результаты»."
            )
            return

        from tkinter import filedialog

        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile=pdf_service.suggest_filename(
                self.get_page("Project").get_data()
            ),
        )
        if not path:
            return

        try:
            pdf_service.export_pdf(
                path=path,
                project_data=self.get_page("Project").get_data(),
                sizing_results=results,
                fluid_data=self.get_page("Fluid").get_data(),
                extra_data=self.get_page("Extra").get_data(),
            )
            if not pdf_service.is_cyrillic_supported():
                messagebox.showwarning(
                    "PDF сохранён",
                    "Отчёт сохранён, но кириллический шрифт не найден.\n"
                    "Установите DejaVuSans.ttf в assets/fonts или Arial "
                    "в системе."
                )
            else:
                messagebox.showinfo("PDF", f"Отчёт сохранён:\n{path}")
            self.set_status(f"PDF сохранён: {os.path.basename(path)}")
        except Exception as e:
            messagebox.showerror("PDF", f"Ошибка: {e}")

    def _on_email(self):
        results = self.context.get("sizing_results") or []
        if not results:
            messagebox.showwarning("Email", "Сначала выполните расчёт.")
            return

        ok, msg = email_service.is_configured()
        if not ok:
            messagebox.showerror("Email", msg)
            return

        recipient = simpledialog.askstring(
            "Email", "Введите адрес получателя:", parent=self.root)
        if not recipient:
            return

        tmp_pdf = os.path.join(tempfile.gettempdir(), "sizing_report.pdf")
        try:
            pdf_service.export_pdf(
                path=tmp_pdf,
                project_data=self.get_page("Project").get_data(),
                sizing_results=results,
                fluid_data=self.get_page("Fluid").get_data(),
                extra_data=self.get_page("Extra").get_data(),
            )
        except Exception as e:
            messagebox.showerror("Email", f"Не удалось создать PDF: {e}")
            return

        body = (
            "Здравствуйте!\n\n"
            "Во вложении отчёт по подбору расходомеров.\n\n"
            "— Приложение «Расчёт расходомеров»"
        )

        import queue as _queue
        import threading
        result_q: "_queue.Queue[tuple[bool, str]]" = _queue.Queue()
        self.set_status("Отправка email…")

        def worker():
            try:
                r_ok, r_msg = email_service.send_report(
                    recipient=recipient,
                    subject="Отчёт по подбору расходомеров",
                    body=body,
                    attachment_path=tmp_pdf,
                )
            except Exception as e:
                r_ok, r_msg = False, f"Исключение: {e}"
            result_q.put((r_ok, r_msg))

        def poll():
            try:
                if not self.root.winfo_exists():
                    return
            except tk.TclError:
                return
            try:
                r_ok, r_msg = result_q.get_nowait()
            except _queue.Empty:
                self.root.after(150, poll)
                return

            try:
                if os.path.exists(tmp_pdf):
                    os.remove(tmp_pdf)
            except OSError:
                pass

            self.set_status("Готово")
            (messagebox.showinfo if r_ok else messagebox.showerror)(
                "Email", r_msg
            )

        threading.Thread(target=worker, daemon=True).start()
        self.root.after(150, poll)

    def _on_print(self):
        results = self.context.get("sizing_results") or []
        if not results:
            messagebox.showwarning("Печать", "Сначала выполните расчёт.")
            return
        messagebox.showinfo(
            "Печать",
            "Для печати используйте кнопку «PDF», затем распечатайте файл."
        )

    def _on_settings(self):
        messagebox.showinfo(
            "Настройки",
            "Настройки SMTP, ИИ и БД находятся в файле config.ini."
        )

    def _on_help(self):
        import webbrowser
        webbrowser.open(
            "https://krohne.com/en/support/download-center/manuals"
        )

    # ============================================================
    # УТИЛИТЫ ДЛЯ СТРАНИЦ
    # ============================================================
    def get_page(self, key):
        if key not in self.page_instances:
            self.show_page(key)
        return self.page_instances.get(key)

    def collect_all_data(self) -> dict:
        data = {}
        for key, page in self.page_instances.items():
            if hasattr(page, "get_data"):
                data[key] = page.get_data()

        fluid = self.context.get("fluid")
        data["__context__"] = {
            "principle": self.context.get("principle"),
            "fluid": {
                "name": fluid.name,
                "density": fluid.density,
                "viscosity": fluid.viscosity,
                "sound_speed": fluid.sound_speed,
                "conductivity": fluid.conductivity,
                "notes": getattr(fluid, "notes", ""),
            } if fluid else None,
            "device_selection": sorted(
                self.context.get("device_selection") or []
            ),
            "sizing_results": self.context.get("sizing_results") or [],
            "project_id": self.context.get("project_id"),
        }
        return data

    def apply_all_data(self, data: dict):
        order = ["Project", "Principle", "Fluid", "Extra", "Devices"]
        for key in order:
            page = self.get_page(key)
            if page and hasattr(page, "set_data") and key in data:
                try:
                    page.set_data(data[key])
                except Exception as e:
                    messagebox.showwarning(
                        "Загрузка проекта",
                        f"Не удалось восстановить страницу «{key}»: {e}"
                    )

        ctx = data.get("__context__", {}) or {}
        self.context["principle"] = ctx.get("principle")
        self.context["device_selection"] = set(
            ctx.get("device_selection") or []
        )
        self.context["sizing_results"] = ctx.get("sizing_results") or []
        self.context["project_id"] = ctx.get("project_id")

        fluid_data = ctx.get("fluid")
        if fluid_data:
            from sizing_app.core.models import Fluid
            try:
                self.context["fluid"] = Fluid(**fluid_data)
            except Exception:
                self.context["fluid"] = None
        else:
            self.context["fluid"] = None

        results_page = self.page_instances.get("Results")
        if results_page and hasattr(results_page, "refresh"):
            try:
                results_page.refresh()
            except Exception:
                pass

        self._update_header()

    def build_context(self) -> str:
        lines = []
        try:
            page = self.page_instances.get("Project")
            if page is None:
                lines.append("Страница «Проект» ещё не открывалась")
            else:
                proj = page.get_data()
                name = proj.get("project_name") or "—"
                client = proj.get("customer") or "—"
                lines.append(f"Проект: {name}, клиент: {client}")
        except Exception as e:
            lines.append(f"Проект: ошибка чтения ({e})")

        principle = self.context.get("principle")
        lines.append(f"Принцип измерения: {principle or 'не выбран'}")

        fluid = self.context.get("fluid")
        if fluid:
            lines.append(
                f"Вещество из БД: {fluid.name} "
                f"(ρ={fluid.density} г/см³, μ={fluid.viscosity} мПа·с, "
                f"c={fluid.sound_speed} м/с, σ={fluid.conductivity} мкСм/см)"
            )

        try:
            page = self.page_instances.get("Fluid")
            if page is not None:
                params = page.collect_process_params()
                if params and "_errors" not in params:
                    lines.append(
                        f"Параметры процесса: "
                        f"Q={params['flow']} м³/ч, "
                        f"T={params['temp']} °C, "
                        f"P={params['pressure']} бар, "
                        f"труба {params['pipe_outer_mm']}×"
                        f"{params['pipe_wall_mm']} мм"
                    )
        except Exception:
            pass

        sel = self.context.get("device_selection") or set()
        if sel:
            lines.append(
                f"Отмечено устройств ({len(sel)}): "
                f"{', '.join(sorted(sel))}"
            )
        else:
            lines.append("Устройства не отмечены")

        results = self.context.get("sizing_results") or []
        if results:
            lines.append("Последние результаты расчёта:")
            for r in results[:10]:
                lines.append(
                    f"  • {r['device_model']} — {r['status']}: "
                    f"{r['message']}"
                )

        return "\n".join(lines)