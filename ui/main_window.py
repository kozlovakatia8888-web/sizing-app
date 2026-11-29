import os
import tempfile
import tkinter as tk
from tkinter import messagebox, simpledialog, Toplevel, Listbox, END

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
            "Devices": DevicesPage,
            "Fluid": FluidPage,
            "Extra": ExtraPage,
            "Results": ResultsPage,
            "Admin": AdminPage,
            "AI": AIPage,
        }

        self.page_instances = {}
        self.current_page_key = None

        self.context = {
            "principle": None,
            "fluid": None,
            "device_selection": set(),
            "project": None,
            "project_id": None,
            "sizing_results": [],
        }

        self._build_toolbar()
        self.main_frame = tk.Frame(self.root, bg=styles.BG)
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.show_page("Project")

    # ---------------- ВЕРХНЯЯ ПАНЕЛЬ ----------------
    def _build_toolbar(self):
        toolbar = tk.Frame(self.root, bg=styles.TOOLBAR_BG, height=50)
        toolbar.pack(side="top", fill="x")
        toolbar.pack_propagate(False)

        left = tk.Frame(toolbar, bg=styles.TOOLBAR_BG)
        left.pack(side="left", fill="y", padx=10)

        page_buttons = [
            ("📁 Проект", "Project"),
            ("⚙️ Принцип", "Principle"),
            ("📟 Устройства", "Devices"),
            ("💧 Жидкость", "Fluid"),
            ("🔧 Дополнительно", "Extra"),
            ("📊 Результаты", "Results"),
            ("🛠 База данных", "Admin"),
            ("🤖 ИИ-помощник", "AI"),
        ]
        for text, key in page_buttons:
            btn = tk.Button(
                left, text=text,
                command=lambda k=key: self.show_page(k),
                font=styles.FONT_TOOLBAR,
                bg=styles.TOOLBAR_BTN, fg=styles.TOOLBAR_FG,
                bd=0, padx=10, pady=5,
                activebackground=styles.TOOLBAR_BTN_ACTIVE,
                activeforeground="white",
            )
            btn.pack(side="left", padx=1)

        right = tk.Frame(toolbar, bg=styles.TOOLBAR_BG)
        right.pack(side="right", fill="y", padx=10)

        actions = [
            ("📄 Новый", self._on_new),
            ("📂 Загрузить", self._on_load),
            ("💾 Сохранить", self._on_save),
            ("💾 Сохранить как…", self._on_save_as),
            ("✉️ Email", self._on_email),
            ("🖨️ Печать", self._on_print),
            ("📑 PDF", self._on_pdf),
            ("⚙️ Настройки", self._on_settings),
            ("❓ Помощь", self._on_help),
        ]
        for text, cmd in actions:
            btn = tk.Button(
                right, text=text, command=cmd,
                font=styles.FONT_TOOLBAR,
                bg=styles.TOOLBAR_BTN, fg=styles.TOOLBAR_FG,
                bd=0, padx=8, pady=5,
                activebackground=styles.TOOLBAR_BTN_ACTIVE,
                activeforeground="white",
            )
            btn.pack(side="left", padx=2)

    # ---------------- НАВИГАЦИЯ ----------------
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

    def _make_placeholder(self, key):
        frame = tk.Frame(self.main_frame, bg=styles.BG)
        tk.Label(frame, text=f"Страница «{key}»",
                 font=styles.FONT_TITLE, bg=styles.BG, fg=styles.FG).pack(pady=30)
        tk.Label(frame, text="Будет реализована на следующем этапе.",
                 font=styles.FONT_BODY, bg=styles.BG, fg=styles.MUTED).pack()
        return frame

    # ---------------- ДЕЙСТВИЯ ----------------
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

    def _on_save(self):
        ok, msg = project_service.save_current_project(self)
        (messagebox.showinfo if ok else messagebox.showerror)(
            "Сохранение проекта", msg)

    def _on_save_as(self):
        ok, msg = project_service.save_as_new(self)
        (messagebox.showinfo if ok else messagebox.showerror)(
            "Сохранить как…", msg)

    def _on_load(self):
        projects = project_service.get_projects_list()
        if not projects:
            messagebox.showinfo("Загрузка", "Сохранённых проектов нет.")
            return

        win = Toplevel(self.root)
        win.title("Загрузить проект")
        win.geometry("520x360")
        win.configure(bg=styles.BG)

        tk.Label(win, text="Выберите проект:", bg=styles.BG, fg=styles.FG,
                 font=styles.FONT_SUBTITLE).pack(pady=10)

        lb = Listbox(win, font=styles.FONT_BODY, height=12)
        lb.pack(fill="both", expand=True, padx=15, pady=5)

        for p in projects:
            label = f"[{p.id}] {p.name} — {p.customer or '—'} — {p.created_at}"
            lb.insert(END, label)

        def _do_load():
            sel = lb.curselection()
            if not sel:
                return
            proj = projects[sel[0]]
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
                "Загрузка проекта", msg)

        tk.Button(win, text="Загрузить", command=_do_load,
                  bg=styles.ACCENT, fg="white", bd=0,
                  padx=20, pady=5).pack(pady=10)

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
            initialfile="report.pdf",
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
                    "Установите DejaVuSans.ttf в assets/fonts или Arial в системе."
                )
            else:
                messagebox.showinfo("PDF", f"Отчёт сохранён:\n{path}")
        except Exception as e:
            messagebox.showerror("PDF", f"Ошибка: {e}")

    def _on_email(self):
        results = self.context.get("sizing_results") or []
        if not results:
            messagebox.showwarning("Email", "Сначала выполните расчёт.")
            return

        recipient = simpledialog.askstring(
            "Email", "Введите адрес получателя:")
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
        ok, msg = email_service.send_report(
            recipient=recipient,
            subject="Отчёт по подбору расходомеров",
            body=body,
            attachment_path=tmp_pdf,
        )
        (messagebox.showinfo if ok else messagebox.showerror)("Email", msg)

        try:
            if os.path.exists(tmp_pdf):
                os.remove(tmp_pdf)
        except OSError:
            pass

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

    # ---------------- УТИЛИТЫ ДЛЯ СТРАНИЦ ----------------
    def get_page(self, key):
        if key not in self.page_instances:
            self.show_page(key)
        return self.page_instances.get(key)

    def collect_all_data(self) -> dict:
        """Собирает данные всех страниц + context для сохранения."""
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
        """Применяет данные ко всем страницам и восстанавливает context."""
        # Сначала страницы, затем контекст — контекст зависит от них
        order = ["Project", "Principle", "Fluid", "Extra", "Devices"]
        for key in order:
            page = self.get_page(key)
            if page and hasattr(page, "set_data") and key in data:
                try:
                    page.set_data(data[key])
                except Exception as e:
                    # не даём одной странице сорвать загрузку остальных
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

        # Если страница «Результаты» уже создана — обновим её
        results_page = self.page_instances.get("Results")
        if results_page and hasattr(results_page, "refresh"):
            try:
                results_page.refresh()
            except Exception:
                pass

    def build_context(self) -> str:
        """Текст текущего состояния UI для ИИ-помощника."""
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
                f"(ρ={fluid.density} кг/м³, μ={fluid.viscosity} мПа·с, "
                f"c={fluid.sound_speed} м/с, σ={fluid.conductivity} мкС/см)"
            )

        try:
            page = self.page_instances.get("Fluid")
            if page is None:
                lines.append(
                    "Параметры процесса: страница «Жидкость» ещё не открывалась"
                )
            else:
                params = page.collect_process_params()
                if params:
                    lines.append(
                        f"Параметры процесса: "
                        f"Q={params['flow']} м³/ч, "
                        f"T={params['temp']} °C, "
                        f"P={params['pressure']} бар, "
                        f"труба {params['pipe_outer_mm']}×"
                        f"{params['pipe_wall_mm']} мм"
                    )
                else:
                    lines.append("Параметры процесса: не заполнены")
        except Exception as e:
            lines.append(f"Параметры процесса: ошибка ({e})")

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
                    f"  • {r['device_model']} — {r['status']}: {r['message']}"
                )

        return "\n".join(lines)