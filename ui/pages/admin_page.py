"""Страница администрирования: CRUD для жидкостей, приборов, базы знаний."""

import os
import shutil
import sqlite3
from datetime import datetime

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage
from sizing_app.ui.dialogs.fluid_dialog import FluidDialog
from sizing_app.ui.dialogs.device_dialog import DeviceDialog
from sizing_app.ui.dialogs.kb_dialog import KBDialog
from sizing_app.data.repositories import FluidRepository, DeviceRepository
from sizing_app.data.knowledge_repo import KnowledgeRepository
from sizing_app.services import csv_service


class AdminPage(BasePage):
    def build(self):
        self.fluid_repo = FluidRepository()
        self.device_repo = DeviceRepository()
        self.kb_repo = KnowledgeRepository()

        self.title("Администрирование базы данных")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=20, pady=10)

        self.fluids_tab = tk.Frame(nb, bg=styles.BG)
        self.devices_tab = tk.Frame(nb, bg=styles.BG)
        self.kb_tab = tk.Frame(nb, bg=styles.BG)

        nb.add(self.fluids_tab, text="  💧 Жидкости  ")
        nb.add(self.devices_tab, text="  📟 Приборы  ")
        nb.add(self.kb_tab, text="  📚 База знаний  ")

        self._build_fluids_tab()
        self._build_devices_tab()
        self._build_kb_tab()

    # ==========================================================
    # ОБЩЕЕ: резервное копирование БД
    # ==========================================================

    def _backup_database(self) -> None:
        """Копия файла БД рядом с оригиналом (ТЗ п. 3.6.9)."""
        try:
            row = self.fluid_repo.conn.execute(
                "PRAGMA database_list"
            ).fetchone()
            db_path = row[2]
        except Exception:
            db_path = ""

        if not db_path or not os.path.exists(db_path):
            messagebox.showerror(
                "Резервная копия",
                "Не удалось определить путь к файлу базы данных."
            )
            return

        default_name = (
            f"sizing_backup_"
            f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        )
        target = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("SQLite DB", "*.db")],
            initialfile=default_name,
            initialdir=os.path.dirname(db_path),
        )
        if not target:
            return

        try:
            # WAL: используем backup API, чтобы получить консистентный снимок.
            with sqlite3.connect(db_path) as src, \
                 sqlite3.connect(target) as dst:
                src.backup(dst)
            messagebox.showinfo(
                "Резервная копия",
                f"База сохранена:\n{target}"
            )
        except Exception as e:
            messagebox.showerror(
                "Резервная копия", f"Ошибка: {e}"
            )

    # ==========================================================
    # ЖИДКОСТИ
    # ==========================================================

    def _build_fluids_tab(self):
        bar = tk.Frame(self.fluids_tab, bg=styles.BG)
        bar.pack(fill="x", pady=5, padx=10)

        tk.Button(bar, text="➕ Добавить", command=self._fluid_add,
                  bg=styles.SUCCESS, fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="✏️ Изменить", command=self._fluid_edit,
                  bg=styles.ACCENT, fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="🗑️ Удалить", command=self._fluid_delete,
                  bg=styles.DANGER, fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="📥 Импорт CSV", command=self._fluid_import,
                  bg="#7f8c8d", fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="📤 Экспорт CSV", command=self._fluid_export,
                  bg="#7f8c8d", fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="💾 Резервная копия БД",
                  command=self._backup_database,
                  bg="#2c3e50", fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="🔄 Обновить", command=self._refresh_fluids,
                  bg="#bdc3c7", bd=0, padx=10, pady=3).pack(side="right", padx=3)

        self.fluid_count = tk.Label(bar, text="", bg=styles.BG, fg=styles.MUTED)
        self.fluid_count.pack(side="right", padx=10)

        # Поиск (ТЗ п. 3.3)
        search_bar = tk.Frame(self.fluids_tab, bg=styles.BG)
        search_bar.pack(fill="x", pady=(0, 4), padx=10)

        tk.Label(search_bar, text="Поиск:", bg=styles.BG,
                 fg=styles.FG).pack(side="left")
        self.fluid_search = tk.StringVar()
        self.fluid_search.trace_add(
            "write", lambda *_: self._refresh_fluids()
        )
        tk.Entry(search_bar, textvariable=self.fluid_search,
                 font=styles.FONT_BODY, width=30,
                 relief="solid", bd=1,
                 bg=styles.INPUT_BG).pack(side="left", padx=6)

        cols = ("ID", "Название", "Плотность", "Вязкость",
                "Ск. звука", "Проводимость")
        self.fluid_tree = ttk.Treeview(self.fluids_tab, columns=cols,
                                       show="headings", height=16)
        for c, w in zip(cols, (50, 240, 100, 100, 100, 110)):
            self.fluid_tree.heading(c, text=c)
            self.fluid_tree.column(c, width=w, anchor="w")
        self.fluid_tree.pack(fill="both", expand=True, padx=10, pady=5)
        self.fluid_tree.bind("<Double-1>", lambda e: self._fluid_edit())

        self._refresh_fluids()

    def _refresh_fluids(self):
        for item in self.fluid_tree.get_children():
            self.fluid_tree.delete(item)

        query = (self.fluid_search.get() or "").strip()
        fluids = (
            self.fluid_repo.search(query)
            if query else self.fluid_repo.get_all()
        )
        for f in fluids:
            self.fluid_tree.insert("", tk.END, values=(
                f.id, f.name, f"{f.density:g}", f"{f.viscosity:g}",
                f"{f.sound_speed:g}", f"{f.conductivity:g}",
            ))
        self.fluid_count.config(
            text=f"Всего: {self.fluid_repo.count()}"
        )

    def _fluid_add(self):
        dlg = FluidDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            try:
                self.fluid_repo.add(dlg.result)
                self._refresh_fluids()
            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Ошибка",
                    f"Жидкость с названием «{dlg.result.name}» "
                    f"уже существует."
                )
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось добавить: {e}")

    def _fluid_edit(self):
        sel = self.fluid_tree.selection()
        if not sel:
            messagebox.showinfo("Изменение", "Выберите строку.")
            return
        fid = self.fluid_tree.item(sel[0])["values"][0]
        fluid = self.fluid_repo.get_by_id(int(fid))
        if not fluid:
            return
        dlg = FluidDialog(self, fluid)
        self.wait_window(dlg)
        if dlg.result:
            try:
                self.fluid_repo.update(dlg.result)
                self._refresh_fluids()
            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Ошибка",
                    "Жидкость с таким названием уже есть."
                )
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить: {e}")

    def _fluid_delete(self):
        sel = self.fluid_tree.selection()
        if not sel:
            return
        fid = self.fluid_tree.item(sel[0])["values"][0]
        name = self.fluid_tree.item(sel[0])["values"][1]
        if not messagebox.askyesno("Удаление", f"Удалить «{name}»?"):
            return
        try:
            self.fluid_repo.delete(int(fid))
        except sqlite3.IntegrityError as e:
            messagebox.showerror(
                "Удаление невозможно",
                f"Жидкость используется в сохранённых данных:\n{e}"
            )
            return
        self._refresh_fluids()

    def _fluid_import(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            report = csv_service.import_fluids_csv(path, self.fluid_repo)
        except Exception as e:
            messagebox.showerror("Импорт", f"Ошибка чтения файла: {e}")
            return
        self._refresh_fluids()
        self._show_import_report("Импорт жидкостей", report)

    def _fluid_export(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile="fluids.csv")
        if not path:
            return
        try:
            n = csv_service.export_fluids_csv(
                path, self.fluid_repo.get_all()
            )
            messagebox.showinfo("Экспорт", f"Сохранено: {n} записей")
        except Exception as e:
            messagebox.showerror("Экспорт", f"Ошибка: {e}")

    # ==========================================================
    # ПРИБОРЫ
    # ==========================================================

    def _build_devices_tab(self):
        bar = tk.Frame(self.devices_tab, bg=styles.BG)
        bar.pack(fill="x", pady=5, padx=10)

        tk.Button(bar, text="➕ Добавить", command=self._device_add,
                  bg=styles.SUCCESS, fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="✏️ Изменить", command=self._device_edit,
                  bg=styles.ACCENT, fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="🗑️ Удалить", command=self._device_delete,
                  bg=styles.DANGER, fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="📥 Импорт CSV", command=self._device_import,
                  bg="#7f8c8d", fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="📤 Экспорт CSV", command=self._device_export,
                  bg="#7f8c8d", fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="🔄 Обновить", command=self._refresh_devices,
                  bg="#bdc3c7", bd=0, padx=10, pady=3).pack(side="right", padx=3)

        self.device_count = tk.Label(bar, text="", bg=styles.BG, fg=styles.MUTED)
        self.device_count.pack(side="right", padx=10)

        search_bar = tk.Frame(self.devices_tab, bg=styles.BG)
        search_bar.pack(fill="x", pady=(0, 4), padx=10)

        tk.Label(search_bar, text="Поиск:", bg=styles.BG,
                 fg=styles.FG).pack(side="left")
        self.device_search = tk.StringVar()
        self.device_search.trace_add(
            "write", lambda *_: self._refresh_devices()
        )
        tk.Entry(search_bar, textvariable=self.device_search,
                 font=styles.FONT_BODY, width=30,
                 relief="solid", bd=1,
                 bg=styles.INPUT_BG).pack(side="left", padx=6)

        cols = ("ID", "Модель", "Производитель", "Тип",
                "Мин. расход", "Макс. расход",
                "Мин. T", "Макс. T", "Макс. P", "Точность")
        self.device_tree = ttk.Treeview(self.devices_tab, columns=cols,
                                        show="headings", height=16)
        for c, w in zip(cols, (40, 160, 120, 110, 90, 90, 70, 70, 80, 70)):
            self.device_tree.heading(c, text=c)
            self.device_tree.column(c, width=w, anchor="w")
        self.device_tree.pack(fill="both", expand=True, padx=10, pady=5)
        self.device_tree.bind("<Double-1>", lambda e: self._device_edit())

        self._refresh_devices()

    def _refresh_devices(self):
        for item in self.device_tree.get_children():
            self.device_tree.delete(item)

        query = (self.device_search.get() or "").strip()
        devices = (
            self.device_repo.search(query=query)
            if query else self.device_repo.get_all()
        )
        for d in devices:
            self.device_tree.insert("", tk.END, values=(
                d.id, d.model, d.manufacturer or "—", d.type,
                f"{d.min_flow:g}", f"{d.max_flow:g}",
                f"{d.min_temp:g}", f"{d.max_temp:g}",
                f"{d.max_pressure:g}", f"{d.accuracy:g}",
            ))
        self.device_count.config(
            text=f"Всего: {self.device_repo.count()}"
        )

    def _device_add(self):
        dlg = DeviceDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            try:
                self.device_repo.add(dlg.result)
                self._refresh_devices()
            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Ошибка",
                    f"Прибор с моделью «{dlg.result.model}» уже существует."
                )
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось добавить: {e}")

    def _device_edit(self):
        sel = self.device_tree.selection()
        if not sel:
            messagebox.showinfo("Изменение", "Выберите строку.")
            return
        did = self.device_tree.item(sel[0])["values"][0]
        device = self.device_repo.get_by_id(int(did))
        if not device:
            return
        dlg = DeviceDialog(self, device)
        self.wait_window(dlg)
        if dlg.result:
            try:
                self.device_repo.update(dlg.result)
                self._refresh_devices()
            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Ошибка",
                    "Прибор с такой моделью уже есть."
                )
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить: {e}")

    def _device_delete(self):
        sel = self.device_tree.selection()
        if not sel:
            return
        did = int(self.device_tree.item(sel[0])["values"][0])
        model = self.device_tree.item(sel[0])["values"][1]

        # Проверяем связанные результаты (ТЗ п. 3.6.7 — безопасное удаление).
        try:
            linked = self.fluid_repo.conn.execute(
                "SELECT COUNT(*) FROM sizing_results WHERE device_id = ?",
                (did,),
            ).fetchone()[0]
        except sqlite3.Error:
            linked = 0

        if linked:
            if not messagebox.askyesno(
                "Удаление прибора",
                f"«{model}» используется в {linked} сохранённых результатах.\n"
                f"Удалить прибор вместе со связанными результатами?"
            ):
                return
            try:
                with self.fluid_repo.conn:
                    self.fluid_repo.conn.execute(
                        "DELETE FROM sizing_results WHERE device_id = ?",
                        (did,),
                    )
            except sqlite3.Error as e:
                messagebox.showerror(
                    "Удаление невозможно", f"Ошибка: {e}"
                )
                return
        else:
            if not messagebox.askyesno("Удаление", f"Удалить «{model}»?"):
                return

        try:
            self.device_repo.delete(did)
        except sqlite3.IntegrityError as e:
            messagebox.showerror(
                "Удаление невозможно", f"Ошибка: {e}"
            )
            return
        self._refresh_devices()

    def _device_import(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            report = csv_service.import_devices_csv(path, self.device_repo)
        except Exception as e:
            messagebox.showerror("Импорт", f"Ошибка чтения файла: {e}")
            return
        self._refresh_devices()
        self._show_import_report("Импорт приборов", report)

    def _device_export(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile="devices.csv")
        if not path:
            return
        try:
            n = csv_service.export_devices_csv(
                path, self.device_repo.get_all()
            )
            messagebox.showinfo("Экспорт", f"Сохранено: {n} записей")
        except Exception as e:
            messagebox.showerror("Экспорт", f"Ошибка: {e}")

    # ==========================================================
    # БАЗА ЗНАНИЙ
    # ==========================================================

    def _build_kb_tab(self):
        bar = tk.Frame(self.kb_tab, bg=styles.BG)
        bar.pack(fill="x", pady=5, padx=10)

        tk.Button(bar, text="➕ Добавить", command=self._kb_add,
                  bg=styles.SUCCESS, fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="✏️ Изменить", command=self._kb_edit,
                  bg=styles.ACCENT, fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="🗑️ Удалить", command=self._kb_delete,
                  bg=styles.DANGER, fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=3)
        tk.Button(bar, text="🔄 Обновить", command=self._refresh_kb,
                  bg="#bdc3c7", bd=0, padx=10, pady=3).pack(side="right", padx=3)

        self.kb_count = tk.Label(bar, text="", bg=styles.BG, fg=styles.MUTED)
        self.kb_count.pack(side="right", padx=10)

        cols = ("ID", "Категория", "Заголовок", "Ключевые слова", "Приоритет")
        self.kb_tree = ttk.Treeview(self.kb_tab, columns=cols,
                                     show="headings", height=16)
        for c, w in zip(cols, (40, 160, 260, 240, 80)):
            self.kb_tree.heading(c, text=c)
            self.kb_tree.column(c, width=w, anchor="w")
        self.kb_tree.pack(fill="both", expand=True, padx=10, pady=5)
        self.kb_tree.bind("<Double-1>", lambda e: self._kb_edit())

        self._refresh_kb()

    def _refresh_kb(self):
        for item in self.kb_tree.get_children():
            self.kb_tree.delete(item)
        for a in self.kb_repo.get_all():
            self.kb_tree.insert("", tk.END, values=(
                a.id, a.category, a.title, a.keywords, a.priority,
            ))
        self.kb_count.config(text=f"Всего: {self.kb_repo.count()}")

    def _kb_add(self):
        cats = self.kb_repo.get_categories()
        dlg = KBDialog(self, categories=cats)
        self.wait_window(dlg)
        if dlg.result:
            self.kb_repo.add(dlg.result)
            self._refresh_kb()

    def _kb_edit(self):
        sel = self.kb_tree.selection()
        if not sel:
            return
        aid = self.kb_tree.item(sel[0])["values"][0]
        art = self.kb_repo.get_by_id(int(aid))
        if not art:
            return
        cats = self.kb_repo.get_categories()
        dlg = KBDialog(self, art, categories=cats)
        self.wait_window(dlg)
        if dlg.result:
            self.kb_repo.update(dlg.result)
            self._refresh_kb()

    def _kb_delete(self):
        sel = self.kb_tree.selection()
        if not sel:
            return
        aid = self.kb_tree.item(sel[0])["values"][0]
        title = self.kb_tree.item(sel[0])["values"][2]
        if not messagebox.askyesno("Удаление", f"Удалить статью «{title}»?"):
            return
        self.kb_repo.delete(int(aid))
        self._refresh_kb()

    # ==========================================================
    # ОТЧЁТ ОБ ИМПОРТЕ (ТЗ п. 3.7)
    # ==========================================================

    @staticmethod
    def _show_import_report(title: str, report) -> None:
        """Показывает итог импорта. Ошибочные строки не теряются."""
        if report.missing_columns:
            messagebox.showerror(
                title,
                "В файле отсутствуют обязательные колонки:\n"
                + ", ".join(report.missing_columns)
            )
            return

        if report.ok:
            messagebox.showinfo(title, report.summary())
        else:
            messagebox.showwarning(title, report.text())

    # ==========================================================
    def on_show(self):
        self._refresh_fluids()
        self._refresh_devices()
        self._refresh_kb()