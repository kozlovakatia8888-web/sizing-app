"""
Сервис ИИ-помощника. Сейчас поддерживает GigaChat.
"""

import queue
import threading
import tkinter as tk
from typing import Callable

from sizing_app import config


class AIService:
    """Единая точка входа для запросов к ИИ."""

    def __init__(self):
        self._client = None
        self._provider = config.get("ai", "provider", "none") or "none"
        self._model = config.get("ai", "model", "GigaChat-2") or "GigaChat-2"
        self._api_key = config.get("ai", "api_key", "") or ""

    # ---------------- ПРОВЕРКА ДОСТУПНОСТИ ----------------

    def is_configured(self) -> tuple[bool, str]:
        if self._provider == "none":
            return False, (
                "ИИ не настроен.\n"
                "Откройте config.ini и заполните секцию [ai]."
            )

        if self._provider == "gigachat":
            if not self._api_key.strip():
                return False, (
                    "Не задан [ai].api_key для GigaChat.\n"
                    "Получите ключ: "
                    "https://developers.sber.ru/portal/products/gigachat"
                )
            if "your_" in self._api_key.lower():
                return False, (
                    "В config.ini остался плейсхолдер в [ai].api_key "
                    "из config.example.ini.\nВставьте реальный ключ."
                )
            try:
                import gigachat  # noqa: F401
            except ImportError:
                return False, (
                    "Библиотека gigachat не установлена.\n"
                    "Выполните:\n"
                    "    pip install gigachat"
                )
            return True, "GigaChat готов"

        return False, (
            f"Провайдер «{self._provider}» не поддерживается."
        )

    # ---------------- ЛЕНИВАЯ ИНИЦИАЛИЗАЦИЯ КЛИЕНТА ----------------

    def _get_client(self):
        if self._client is not None:
            return self._client

        if self._provider == "gigachat":
            from gigachat import GigaChat

            # ВНИМАНИЕ (ТЗ п. 7.6): verify_ssl_certs=False отключает
            # проверку TLS. Это временное решение, пока не подключён
            # корневой сертификат НУЦ Минцифры.
            # TODO: положить russian_trusted_root_ca.pem в
            # assets/certs и передать путь в verify_ssl_certs.
            self._client = GigaChat(
                credentials=self._api_key,
                model=self._model,
                verify_ssl_certs=False,
                timeout=30,
            )
            return self._client

        raise RuntimeError(
            f"Провайдер «{self._provider}» не поддерживается"
        )

    # ---------------- ЗАПРОС ----------------

    def ask(self, prompt: str, system: str | None = None) -> tuple[bool, str]:
        """Синхронный запрос. Возвращает (успех, ответ_или_ошибка)."""
        ok, msg = self.is_configured()
        if not ok:
            return False, msg

        try:
            client = self._get_client()

            messages = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})

            # temperature может быть введена с опечаткой — не падаем.
            try:
                temperature = float(
                    config.get("ai", "temperature", "0.3")
                )
            except (TypeError, ValueError):
                temperature = 0.3

            response = client.chat({
                "messages": messages,
                "max_tokens": config.get_int("ai", "max_tokens", 2048),
                "temperature": temperature,
            })

            answer = response.choices[0].message.content
            return True, answer
        except Exception as e:
            return False, f"Ошибка ИИ: {e}"

    def ask_async(
        self,
        prompt: str,
        system: str | None,
        callback: Callable[[bool, str], None],
        root: tk.Misc | None = None,
    ) -> None:
        """Асинхронный запрос. callback вызывается в главном потоке Tkinter.

        root — любой виджет Tkinter (обычно self в странице).
        Если root не передан, callback будет вызван из рабочего потока —
        это небезопасно для UI, режим сохранён для обратной совместимости.
        """
        if root is None:
            def worker_legacy():
                ok, msg = self.ask(prompt, system)
                callback(ok, msg)
            threading.Thread(
                target=worker_legacy, daemon=True
            ).start()
            return

        result_queue: "queue.Queue[tuple[bool, str]]" = queue.Queue()

        def worker():
            try:
                ok, msg = self.ask(prompt, system)
            except Exception as e:
                ok, msg = False, f"Ошибка ИИ: {e}"
            result_queue.put((ok, msg))

        def poll():
            try:
                if not root.winfo_exists():
                    return
            except tk.TclError:
                return
            try:
                ok, msg = result_queue.get_nowait()
            except queue.Empty:
                try:
                    root.after(100, poll)
                except tk.TclError:
                    pass
                return
            try:
                callback(ok, msg)
            except tk.TclError:
                # Виджет уже уничтожен — молча выходим.
                pass

        threading.Thread(target=worker, daemon=True).start()
        try:
            root.after(100, poll)
        except tk.TclError:
            pass


# ============================================================
# СИСТЕМНЫЕ ПРОМПТЫ
# ============================================================

SYSTEM_HELP = """Ты — встроенный ИИ-помощник программы «Расчёт расходомеров».
Ты знаешь программу наизусть: страницы, поля, формулы, логику проверок.
Отвечай на русском языке, кратко, по делу, как опытный инженер-коллега.

ПРИОРИТЕТ ИСТОЧНИКОВ ДАННЫХ:
1. Сначала — что пользователь ввёл в приложении (см. «ТЕКУЩЕЕ СОСТОЯНИЕ»).
2. Если чего-то нет — бери из «СПРАВОЧНОЙ ИНФОРМАЦИИ».
3. Если и там нет — используй типичные инженерные значения и явно
   скажи: «Беру типичное значение для воды: μ=1 мПа·с».
4. НЕ задавай уточняющих вопросов, если можешь дать ответ по типичным
   значениям.

ФОРМАТ ОТВЕТА:
• Прямой ответ в 1–2 предложениях.
• Затем — пояснение (2–4 предложения).
• Не используй markdown-таблицы.
• Не извиняйся и не пиши «как языковая модель».

Если пользователь спрашивает про конкретное поле или кнопку —
объясни простыми словами, что туда вводить и зачем.
Если не знаешь — так и скажи: «Уточните, пожалуйста, вопрос».
"""

SYSTEM_SIZING = """Ты — инженер-эксперт по промышленным расходомерам
в программе «Расчёт расходомеров».

ЗАДАЧА:
Объяснить пользователю результаты подбора, которые уже рассчитаны
программой. Ты НЕ выполняешь собственных инженерных расчётов
и НЕ меняешь статусы приборов — только интерпретируешь их.

ЧТО ОБЪЯСНЯТЬ:
• почему прибор подходит, подходит ограниченно или не подходит;
• в чём смысл каждого выявленного ограничения;
• на что обратить внимание при монтаже и эксплуатации;
• какие параметры не удалось проверить и почему это важно.

ПРАВИЛА:
1. Опирайся только на данные из «ТЕКУЩЕГО СОСТОЯНИЯ» и результатов,
   которые передал пользователь. Не выдумывай характеристики приборов.
2. Не подменяй расчётное ядро: если данных нет — так и скажи
   («в каталоге не задан порог проводимости — проверка неполная»).
3. Отвечай на русском языке, кратко и по делу.
4. Не используй markdown-таблицы.
5. Если результатов ещё нет — предложи сначала выполнить расчёт
   на странице «Результаты».
"""


# ---------- Готовый экземпляр ----------
ai_service = AIService()