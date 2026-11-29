"""Страница ИИ-помощника: чат с автоматическим контекстом и RAG."""
import queue
import threading
import tkinter as tk

from sizing_app.ui import styles
from sizing_app.ui.pages.base_page import BasePage
from sizing_app.services.ai_service import ai_service, SYSTEM_HELP
from sizing_app.ai.knowledge_base import build_context_block


class AIPage(BasePage):
    def build(self):
        self.title("🤖 ИИ-помощник")
        self._pending = False

        # ----- Строка статуса -----
        ok, msg = ai_service.is_configured()
        status_color = "#1e8449" if ok else "#a93226"
        tk.Label(self, text=("● " + msg),
                 bg=styles.BG, fg=status_color,
                 font=styles.FONT_BODY).pack(anchor="w", padx=20)

        # ----- Панель кнопок -----
        bar = tk.Frame(self, bg=styles.BG)
        bar.pack(fill="x", padx=20, pady=6)

        tk.Button(bar, text="📋 Подставить мои параметры",
                  command=self._fill_from_context,
                  bg="#95a5a6", fg="white", bd=0,
                  padx=10, pady=3).pack(side="left")

        tk.Button(bar, text="🗑 Очистить чат",
                  command=self._clear_chat,
                  bg="#7f8c8d", fg="white", bd=0,
                  padx=10, pady=3).pack(side="left", padx=6)

        # ----- История чата -----
        history_frame = tk.Frame(self, bg=styles.BG)
        history_frame.pack(fill="both", expand=True, padx=20, pady=6)

        self.history = tk.Text(history_frame, wrap="word",
                               font=styles.FONT_BODY, state="disabled",
                               bg=styles.INPUT_BG, fg=styles.FG,
                               relief="solid", bd=1)
        self.history.pack(side="left", fill="both", expand=True)

        scroll = tk.Scrollbar(history_frame, command=self.history.yview)
        scroll.pack(side="right", fill="y")
        self.history.config(yscrollcommand=scroll.set)

        self.history.tag_config("user", foreground="#1f618d",
                                spacing1=6, spacing3=4)
        self.history.tag_config("ai", foreground="#1e8449",
                                spacing1=6, spacing3=4)
        self.history.tag_config("err", foreground="#a93226",
                                spacing1=6, spacing3=4)
        self.history.tag_config("meta", foreground="#7f8c8d",
                                font=("Segoe UI", 8),
                                spacing1=2, spacing3=6)

        # ----- Примеры запросов -----
        quick_frame = tk.Frame(self, bg=styles.BG)
        quick_frame.pack(fill="x", padx=20, pady=4)

        tk.Label(quick_frame, text="Быстрые вопросы:", bg=styles.BG,
                 fg=styles.MUTED, font=styles.FONT_BODY).pack(side="left")

        for text in ["Что такое Re?",
                     "Какой прибор для воды 100 м³/ч?",
                     "Что вводить в поле «Проводимость»?",
                     "Почему прибор несовместим?"]:
            b = tk.Button(quick_frame, text=text, font=styles.FONT_BODY,
                          bg="#ecf0f1", fg=styles.FG, bd=0, padx=6, pady=2,
                          command=lambda t=text: self._ask_preset(t))
            b.pack(side="left", padx=3)

        # ----- Строка ввода -----
        input_frame = tk.Frame(self, bg=styles.BG)
        input_frame.pack(fill="x", padx=20, pady=8)

        self.entry = tk.Entry(input_frame, font=styles.FONT_BODY,
                              relief="solid", bd=1, bg=styles.INPUT_BG)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self._send())

        self.send_btn = tk.Button(input_frame, text="Отправить",
                                  command=self._send,
                                  bg=styles.ACCENT, fg="white",
                                  bd=0, padx=15, pady=4)
        self.send_btn.pack(side="left", padx=6)

        # Приветствие
        self._append("ai",
                     "Привет! Я помогу разобраться в программе и подскажу, "
                     "какой прибор подходит под ваши условия.\n"
                     "Спросите что-нибудь или нажмите «Быстрые вопросы».")

    # ---------------- ЛОГИКА ----------------
    def _append(self, tag: str, text: str):
        self.history.config(state="normal")
        prefix = {"user": "Вы: ", "ai": "ИИ: ", "err": "⚠ ",
                  "meta": ""}.get(tag, "")
        self.history.insert("end", prefix + text + "\n\n", tag)
        self.history.see("end")
        self.history.config(state="disabled")

    def _clear_chat(self):
        self.history.config(state="normal")
        self.history.delete("1.0", "end")
        self.history.config(state="disabled")
        self._append("ai", "Чат очищен. Чем помочь?")

    def _fill_from_context(self):
        """Подставляет текущие параметры формы в поле ввода."""
        try:
            ctx = self.main.build_context()
        except Exception as e:
            ctx = f"(не удалось собрать контекст: {e})"

        self.entry.delete(0, "end")
        prompt = "Проанализируй мои параметры:\n" + ctx
        self.entry.insert(0, prompt)
        self.entry.icursor("end")

    def _ask_preset(self, text: str):
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self._send()

    def _send(self):
        if self._pending:
            return

        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")

        ok, msg = ai_service.is_configured()
        if not ok:
            self._append("err", msg)
            return

        # ---- Собираем контекст ----
        try:
            context = self.main.build_context()
        except Exception as e:
            context = f"(контекст недоступен: {e})"

        # ---- RAG: справочные статьи из БД ----
        try:
            rag_block = build_context_block(text)
        except Exception:
            rag_block = ""

        # ---- Итоговый промпт ----
        full_prompt = f"ТЕКУЩЕЕ СОСТОЯНИЕ ПРИЛОЖЕНИЯ:\n{context}\n\n"
        if rag_block:
            full_prompt += rag_block + "\n\n"
        full_prompt += f"ВОПРОС ПОЛЬЗОВАТЕЛЯ:\n{text}"

        self._append("user", text)

        # Запоминаем строку, с которой начинается «… думаю …»,
        # чтобы потом аккуратно её удалить (без хрупких "end-3l").
        try:
            think_line = int(self.history.index("end").split(".")[0])
        except tk.TclError:
            think_line = 1
        self._append("meta", "… думаю …")

        self.send_btn.config(state="disabled")
        self._pending = True

        result_queue: "queue.Queue[tuple[bool, str]]" = queue.Queue()

        def worker():
            try:
                ok2, ans = ai_service.ask(full_prompt, system=SYSTEM_HELP)
            except Exception as e:
                ok2, ans = False, f"Исключение: {e}"
            result_queue.put((ok2, ans))

        def poll():
            # Если страницу/окно закрыли — прекращаем цикл.
            try:
                if not self.winfo_exists():
                    return
            except tk.TclError:
                return

            try:
                ok2, ans = result_queue.get_nowait()
            except queue.Empty:
                try:
                    self.after(150, poll)
                except tk.TclError:
                    pass
                return

            # Убираем «… думаю …» и пишем ответ.
            try:
                self.history.config(state="normal")
                self.history.delete(f"{think_line}.0", "end")
                self.history.config(state="disabled")

                if ok2:
                    self._append("ai", ans.strip())
                else:
                    self._append("err", ans)
            except tk.TclError:
                return
            finally:
                self._pending = False
                try:
                    self.send_btn.config(state="normal")
                except tk.TclError:
                    pass

        threading.Thread(target=worker, daemon=True).start()
        try:
            self.after(150, poll)
        except tk.TclError:
            self._pending = False
            self.send_btn.config(state="normal")