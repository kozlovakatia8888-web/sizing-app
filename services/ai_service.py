"""
Сервис ИИ-помощника. Сейчас поддерживает GigaChat.
Позже можно добавить OpenRouter, Ollama — архитектура готова.
"""
import threading
from typing import Callable, Optional

from sizing_app import config


# ============================================================
# ОБЁРТКА НАД GIGACHAT
# ============================================================
class AIService:
    """Единая точка входа для запросов к ИИ."""

    def __init__(self):
        self._client = None
        self._provider = config.get("ai", "provider", "none") or "none"
        self._model = config.get("ai", "model", "GigaChat-2") or "GigaChat-2"
        self._api_key = config.get("ai", "api_key", "") or ""

    # ---------------- ПРОВЕРКА ДОСТУПНОСТИ ----------------
    def is_configured(self) -> tuple[bool, str]:
        """Проверяет, настроен ли ИИ. Возвращает (готовность, сообщение)."""
        if self._provider == "none":
            return False, ("ИИ не настроен.\n"
                           "Откройте config.ini и заполните секцию [ai].")
        if self._provider == "gigachat":
            if not self._api_key.strip():
                return False, ("Не задан api_key для GigaChat.\n"
                               "Получите ключ на https://developers.sber.ru/portal/products/gigachat")
            try:
                import gigachat  # noqa: F401
            except ImportError:
                return False, ("Библиотека gigachat не установлена.\n"
                               "Выполните в командной строке:\n"
                               "    pip install gigachat")
            return True, "GigaChat готов"
        return False, f"Провайдер «{self._provider}» не поддерживается."

    # ---------------- ЛЕНИВАЯ ИНИЦИАЛИЗАЦИЯ КЛИЕНТА ----------------
    def _get_client(self):
        if self._client is not None:
            return self._client

        if self._provider == "gigachat":
            from gigachat import GigaChat
            self._client = GigaChat(
                credentials=self._api_key,
                model=self._model,
                verify_ssl_certs=False,  # отключает проверку сертификата Минцифры
                timeout=30,
            )
            return self._client

        raise RuntimeError(f"Провайдер «{self._provider}» не поддерживается")

    # ---------------- ЗАПРОС ----------------
    def ask(self, prompt: str, system: str = None) -> tuple[bool, str]:
        """
        Синхронный запрос. Возвращает (успех, ответ_или_ошибка).
        """
        ok, msg = self.is_configured()
        if not ok:
            return False, msg

        try:
            client = self._get_client()

            # Собираем сообщения
            messages = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})

            response = client.chat({
                "messages": messages,
                "max_tokens": config.get_int("ai", "max_tokens", 2048),
                "temperature": float(config.get("ai", "temperature", "0.3")),
            })

            # Извлекаем текст
            answer = response.choices[0].message.content
            return True, answer
        except Exception as e:
            return False, f"Ошибка ИИ: {e}"

    def ask_async(self, prompt: str, system: str,
                  callback: Callable[[bool, str], None],
                  root: tk.Misc = None) -> None:
        """Асинхронный запрос. callback вызывается в главном потоке Tkinter.

        root — любой виджет Tkinter (обычно self в странице). Если не передан,
        callback вызовется из рабочего потока (небезопасно для UI).
        """
        if root is None:
            # Обратная совместимость: старый режим
            def worker():
                ok, msg = self.ask(prompt, system)
                callback(ok, msg)
            threading.Thread(target=worker, daemon=True).start()
            return

        result_queue: queue.Queue = queue.Queue()

        def worker():
            try:
                ok, msg = self.ask(prompt, system)
            except Exception as e:
                ok, msg = False, f"Ошибка ИИ: {e}"
            result_queue.put((ok, msg))

        def poll():
            try:
                ok, msg = result_queue.get_nowait()
            except queue.Empty:
                root.after(100, poll)
                return
            callback(ok, msg)

        threading.Thread(target=worker, daemon=True).start()
        root.after(100, poll)

# ============================================================
# СИСТЕМНЫЕ ПРОМПТЫ (профили ИИ)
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