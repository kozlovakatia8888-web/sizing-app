"""Сервис сохранения/загрузки проектов."""
from datetime import datetime

from sizing_app.core.models import Project, SizingResult
from sizing_app.data.repositories import (
    ProjectRepository, ResultRepository, DeviceRepository,
)


def save_current_project(main_window) -> tuple[bool, str]:
    """Сохраняет текущее состояние UI.

    • Если проект уже сохранялся — обновляет.
    • Если новый — создаёт запись.
    Возвращает (успех, сообщение).
    """
    try:
        data = main_window.collect_all_data()
        project_page_data = data.get("Project", {}) or {}

        # ВАЖНО: определяем «новый ли», ДО save() — иначе после
        # INSERT project.id уже не None и признак теряется.
        existing_id = main_window.context.get("project_id")
        was_new = existing_id is None

        # created_at: для существующего проекта сохраняем исходную дату.
        if was_new:
            created_at = datetime.now().isoformat(timespec="seconds")
        else:
            existing = ProjectRepository().get_by_id(existing_id)
            created_at = (
                existing.created_at if existing
                else datetime.now().isoformat(timespec="seconds")
            )

        proj = Project(
            id=existing_id,
            name=project_page_data.get("project_name", "") or "Без имени",
            customer=project_page_data.get("customer", "") or "",
            created_at=created_at,
            data=data,
        )

        project_repo = ProjectRepository()
        pid = project_repo.save(proj)
        main_window.context["project_id"] = pid

        # Результаты расчёта — перезаписываем для этого проекта
        results_raw = main_window.context.get("sizing_results") or []
        device_repo = DeviceRepository()
        results = []
        for r in results_raw:
            d = device_repo.get_by_model(r.get("device_model", ""))
            results.append(SizingResult(
                project_id=pid,
                device_id=d.id if d else None,
                device_model=r.get("device_model", ""),
                device_type=r.get("device_type", ""),
                status=r.get("status", ""),
                message=r.get("message", ""),
                flow=r.get("flow", 0.0),
                temp=r.get("temp", 0.0),
                pressure=r.get("pressure", 0.0),
            ))
        ResultRepository().save_batch(pid, results)

        action = "создан" if was_new else "обновлён"
        return True, f"Проект {action} (ID {pid})"
    except Exception as e:
        return False, f"Ошибка сохранения: {e}"


def get_projects_list() -> list:
    """Список проектов для диалога загрузки."""
    return ProjectRepository().get_all()


def load_project(main_window, project_id: int) -> tuple[bool, str]:
    """Загружает проект в UI."""
    try:
        repo = ProjectRepository()
        proj = repo.get_by_id(project_id)
        if not proj:
            return False, "Проект не найден"

        # apply_all_data восстановит страницы и context["sizing_results"]
        # из __context__ (JSON). Затем перезапишем из БД — это надёжнее.
        main_window.apply_all_data(proj.data or {})
        main_window.context["project_id"] = project_id

        results = ResultRepository().get_by_project(project_id)
        if results:
            main_window.context["sizing_results"] = [
                {
                    "device_model": r["device_model"],
                    "device_type": r["device_type"],
                    "status": r["status"],
                    "message": r["message"],
                    "flow": r["flow"],
                    "temp": r["temp"],
                    "pressure": r["pressure"],
                }
                for r in results
            ]

        # Явно обновить таблицу результатов, если страница уже создана.
        results_page = main_window.page_instances.get("Results")
        if results_page and hasattr(results_page, "refresh"):
            try:
                results_page.refresh()
            except Exception:
                pass

        return True, f"Проект «{proj.name}» загружен"
    except Exception as e:
        return False, f"Ошибка загрузки: {e}"


def save_as_new(main_window) -> tuple[bool, str]:
    """Сохраняет текущее состояние как НОВЫЙ проект с новым именем."""
    from tkinter import simpledialog

    old_project_id = main_window.context.get("project_id")
    old_name = ""
    try:
        project_page_data = main_window.get_page("Project").get_data()
        old_name = project_page_data.get("project_name", "") or "Без имени"
    except Exception:
        pass

    new_name = simpledialog.askstring(
        "Сохранить как…",
        "Название нового проекта:",
        initialvalue=f"{old_name} (копия)",
        parent=main_window.root,
    )
    if not new_name:
        return False, "Сохранение отменено"

    # Временно подставляем новое имя в страницу «Проект»
    try:
        project_page = main_window.get_page("Project")
        project_page.set_data({**project_page.get_data(),
                               "project_name": new_name})
    except Exception as e:
        return False, f"Не удалось задать имя проекта: {e}"

    # Отвязываемся от старого проекта и сохраняем как новый
    main_window.context["project_id"] = None
    try:
        return save_current_project(main_window)
    except Exception as e:
        # Восстанавливаем прежнюю привязку при ошибке
        main_window.context["project_id"] = old_project_id
        return False, f"Ошибка сохранения: {e}"