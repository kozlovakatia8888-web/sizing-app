"""Страница администрирования: CRUD для жидкостей и приборов"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage
from sizing_app.ui.dialogs.fluid_dialog import FluidDialog
from sizing_app.ui.dialogs.device_dialog import DeviceDialog
from sizing_app.data.repositories import FluidRepository, DeviceRepository
from sizing_app.services import csv_service
from sizing_app.ui.dialogs.kb_dialog import KBDialog
from sizing_app.data.knowledge_repo import KnowledgeRepository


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
        tk.Button(bar, text="🔄 Обновить", command=self._refresh_fluids,
                  bg="#bdc3c7", bd=0, padx=10, pady=3).pack(side="right", padx=3)

        self.fluid_count = tk.Label(bar, text="", bg=styles.BG, fg=styles.MUTED)
        self.fluid_count.pack(side="right", padx=10)

        # Таблица
        cols = ("ID", "Название", "Плотность", "Вязкость", "Ск. звука", "Проводимость")
        self.fluid_tree = ttk.Treeview(self.fluids_tab, columns=cols,
                                       show="headings", height=18)
        for c, w in zip(cols, (50, 260, 100, 100, 100, 110)):
            self.fluid_tree.heading(c, text=c)
            self.fluid_tree.column(c, width=w, anchor="w")
        self.fluid_tree.pack(fill="both", expand=True, padx=10, pady=5)
        self.fluid_tree.bind("<Double-1>", lambda e: self._fluid_edit())

        self._refresh_fluids()

    def _refresh_fluids(self):
        for item in self.fluid_tree.get_children():
            self.fluid_tree.delete(item)
        for f in self.fluid_repo.get_all():
            self.fluid_tree.insert("", tk.END, values=(
                f.id, f.name, f"{f.density:g}", f"{f.viscosity:g}",
                f"{f.sound_speed:g}", f"{f.conductivity:g}",
            ))
        self.fluid_count.config(text=f"Всего: {self.fluid_repo.count()}")

    def _fluid_add(self):
        dlg = FluidDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            try:
                self.fluid_repo.add(dlg.result)
                self._refresh_fluids()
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
        self.fluid_repo.delete(int(fid))
        self._refresh_fluids()

    def _fluid_import(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            n = csv_service.import_fluids_csv(path, self.fluid_repo)
            self._refresh_fluids()
            messagebox.showinfo("Импорт", f"Добавлено: {n}")
        except Exception as e:
            messagebox.showerror("Импорт", f"Ошибка: {e}")

    def _fluid_export(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile="fluids.csv")
        if not path:
            return
        try:
            n = csv_service.export_fluids_csv(path, self.fluid_repo.get_all())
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

        cols = ("ID", "Модель", "Тип", "Мин. расход", "Макс. расход",
                "Мин. T", "Макс. T", "Макс. P", "Точность")
        self.device_tree = ttk.Treeview(self.devices_tab, columns=cols,
                                        show="headings", height=18)
        for c, w in zip(cols, (40, 180, 110, 90, 90, 70, 70, 80, 70)):
            self.device_tree.heading(c, text=c)
            self.device_tree.column(c, width=w, anchor="w")
        self.device_tree.pack(fill="both", expand=True, padx=10, pady=5)
        self.device_tree.bind("<Double-1>", lambda e: self._device_edit())

        self._refresh_devices()

    def _refresh_devices(self):
        for item in self.device_tree.get_children():
            self.device_tree.delete(item)
        for d in self.device_repo.get_all():
            self.device_tree.insert("", tk.END, values=(
                d.id, d.model, d.type,
                f"{d.min_flow:g}", f"{d.max_flow:g}",
                f"{d.min_temp:g}", f"{d.max_temp:g}",
                f"{d.max_pressure:g}", f"{d.accuracy:g}",
            ))
        self.device_count.config(text=f"Всего: {self.device_repo.count()}")

    def _device_add(self):
        dlg = DeviceDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            try:
                self.device_repo.add(dlg.result)
                self._refresh_devices()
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
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить: {e}")

    def _device_delete(self):
        sel = self.device_tree.selection()
        if not sel:
            return
        did = self.device_tree.item(sel[0])["values"][0]
        model = self.device_tree.item(sel[0])["values"][1]
        if not messagebox.askyesno("Удаление", f"Удалить «{model}»?"):
            return
        self.device_repo.delete(int(did))
        self._refresh_devices()

    def _device_import(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            n = csv_service.import_devices_csv(path, self.device_repo)
            self._refresh_devices()
            messagebox.showinfo("Импорт", f"Добавлено: {n}")
        except Exception as e:
            messagebox.showerror("Импорт", f"Ошибка: {e}")

    def _device_export(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile="devices.csv")
        if not path:
            return
        try:
            n = csv_service.export_devices_csv(path, self.device_repo.get_all())
            messagebox.showinfo("Экспорт", f"Сохранено: {n} записей")
        except Exception as e:
            messagebox.showerror("Экспорт", f"Ошибка: {e}")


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
                                     show="headings", height=18)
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
    def on_show(self):
        self._refresh_fluids()
        self._refresh_devices()
        self._refresh_kb()