"""Диалог добавления/редактирования статьи базы знаний"""
import tkinter as tk
from tkinter import ttk, messagebox

from sizing_app.ui import styles
from sizing_app.core.models import KnowledgeArticle


DEFAULT_CATEGORIES = [
    "Физика и теория",
    "Принципы измерения",
    "Выбор прибора",
    "Единицы и измерения",
    "Работа с программой",
    "Типовые ошибки",
    "Паспорта моделей",
    "Общее",
]


class KBDialog(tk.Toplevel):
    def __init__(self, parent, article: KnowledgeArticle = None,
                 categories: list = None):
        super().__init__(parent)
        self.article = article or KnowledgeArticle()
        self.result = None

        self.title("Редактирование статьи" if article and article.id else "Новая статья")
        self.geometry("680x620")
        self.configure(bg=styles.BG)
        self.transient(parent)
        self.grab_set()

        cats = sorted(set(DEFAULT_CATEGORIES + (categories or [])))

        tk.Label(self, text=self.title(), font=styles.FONT_TITLE,
                 bg=styles.BG, fg=styles.FG).pack(pady=10)

        form = tk.Frame(self, bg=styles.BG)
        form.pack(padx=20, fill="x")

        # Заголовок
        tk.Label(form, text="Заголовок:", bg=styles.BG, fg=styles.FG
                 ).grid(row=0, column=0, sticky="w", pady=3)
        self.title_entry = tk.Entry(form, width=58, relief="solid", bd=1,
                                     bg=styles.INPUT_BG)
        self.title_entry.grid(row=0, column=1, pady=3, padx=5)

        # Категория
        tk.Label(form, text="Категория:", bg=styles.BG, fg=styles.FG
                 ).grid(row=1, column=0, sticky="w", pady=3)
        self.cat_combo = ttk.Combobox(form, values=cats, width=55)
        self.cat_combo.grid(row=1, column=1, pady=3, padx=5)

        # Ключевые слова
        tk.Label(form, text="Ключевые слова:", bg=styles.BG, fg=styles.FG
                 ).grid(row=2, column=0, sticky="w", pady=3)
        self.kw_entry = tk.Entry(form, width=58, relief="solid", bd=1,
                                  bg=styles.INPUT_BG)
        self.kw_entry.grid(row=2, column=1, pady=3, padx=5)

        tk.Label(form, text="(через запятую, строчными буквами)",
                 bg=styles.BG, fg=styles.MUTED, font=("Segoe UI", 8)
                 ).grid(row=2, column=2, sticky="w")

        # Источник
        tk.Label(form, text="Источник:", bg=styles.BG, fg=styles.FG
                 ).grid(row=3, column=0, sticky="w", pady=3)
        self.src_entry = tk.Entry(form, width=58, relief="solid", bd=1,
                                   bg=styles.INPUT_BG)
        self.src_entry.grid(row=3, column=1, pady=3, padx=5)

        # Приоритет
        tk.Label(form, text="Приоритет:", bg=styles.BG, fg=styles.FG
                 ).grid(row=4, column=0, sticky="w", pady=3)
        self.prio_entry = tk.Entry(form, width=10, relief="solid", bd=1,
                                    bg=styles.INPUT_BG)
        self.prio_entry.grid(row=4, column=1, sticky="w", pady=3, padx=5)

        # Содержимое
        tk.Label(self, text="Содержимое:", bg=styles.BG, fg=styles.FG
                 ).pack(anchor="w", padx=20, pady=(15, 2))
        self.content_text = tk.Text(self, height=15, wrap="word",
                                     font=styles.FONT_BODY, bg=styles.INPUT_BG,
                                     relief="solid", bd=1)
        self.content_text.pack(fill="both", expand=True, padx=20, pady=5)

        # Кнопки
        btns = tk.Frame(self, bg=styles.BG)
        btns.pack(pady=15)

        tk.Button(btns, text="Сохранить", command=self._save,
                  bg=styles.SUCCESS, fg="white", bd=0,
                  padx=15, pady=5).pack(side="left", padx=5)
        tk.Button(btns, text="Отмена", command=self.destroy,
                  bg="#bdc3c7", fg=styles.FG, bd=0,
                  padx=15, pady=5).pack(side="left", padx=5)

        self._fill()

    def _fill(self):
        a = self.article
        self.title_entry.insert(0, a.title)
        self.cat_combo.set(a.category or "Общее")
        self.kw_entry.insert(0, a.keywords or "")
        self.src_entry.insert(0, a.source or "")
        self.prio_entry.insert(0, str(a.priority or 0))
        self.content_text.insert("1.0", a.content)

    def _save(self):
        title = self.title_entry.get().strip()
        content = self.content_text.get("1.0", "end").strip()
        if not title or not content:
            messagebox.showerror("Ошибка",
                                 "Заголовок и содержимое обязательны.")
            return

        try:
            prio = int(self.prio_entry.get() or 0)
        except ValueError:
            prio = 0

        self.result = KnowledgeArticle(
            id=self.article.id,
            title=title,
            category=self.cat_combo.get().strip() or "Общее",
            keywords=self.kw_entry.get().strip(),
            content=content,
            source=self.src_entry.get().strip(),
            priority=prio,
        )
        self.destroy()