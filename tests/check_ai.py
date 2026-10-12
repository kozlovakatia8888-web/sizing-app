"""Быстрая проверка ИИ из консоли"""
import sys
sys.path.insert(0, ".")

from sizing_app.services.ai_service import ai_service, SYSTEM_HELP


def main():
    print("=== Проверка ИИ ===")
    ok, msg = ai_service.is_configured()
    print("Статус:", msg)
    if not ok:
        return

    print("\nЗапрос к GigaChat...")
    ok, answer = ai_service.ask("Скажи одним предложением: что такое число Рейнольдса?",
                                system=SYSTEM_HELP)
    print("Успех:", ok)
    print("Ответ:", answer)


if __name__ == "__main__":
    main()