"""Сервис сохранения/загрузки проектов"""
from datetime import datetime

from sizing_app.core.models import Project, SizingResult
from sizing_app.data.repositories import (
    ProjectRepository, ResultRepository, DeviceRepository,
)


def save_current_project(main_window) -> tuple[bool, str]:
    """
    Сохраняет текущее состояние UI.
    • Если проект уже сохранялся — ОБНОВЛЯЕТ его.
    • Если новый — создаёт запись.
    Возвращает (успех, сообщение).
    """
    try:
        data = main_window.collect_all_data()

        project_page_data = data.get("Project", {}) or {}
        proj = Project(
            id=main_window.context.get("project_id"),   # ← ключевая строка
            name=project_page_data.get("project_name", "") or "Без имени",
            customer=project_page_data.get("customer", "") or "",
            created_at=datetime.now().isoformat(timespec="seconds"),
            data=data,
        )

        project_repo = ProjectRepository()
        pid = project_repo.save(proj)   # save() сам сделает UPDATE, если id задан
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

        # Определяем, что было — INSERT или UPDATE (для сообщения)
        was_new = proj.id is None
        action = "создан" if was_new else "обновлён"
        return True, f"Проект {action} (ID {pid})"
    except Exception as e:
        return False, f"Ошибка сохранения: {e}"


def get_projects_list() -> list:
    """Список проектов для диалога загрузки"""
    return ProjectRepository().get_all()


def load_project(main_window, project_id: int) -> tuple[bool, str]:
    """Загружает проект в UI."""
    try:
        repo = ProjectRepository()
        proj = repo.get_by_id(project_id)
        if not proj:
            return False, "Проект не найден"

        main_window.apply_all_data(proj.data or {})
        main_window.context["project_id"] = project_id

        results = ResultRepository().get_by_project(project_id)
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

        return True, f"Проект «{proj.name}» загружен"
    except Exception as e:
        return False, f"Ошибка загрузки: {e}"


def save_as_new(main_window) -> tuple[bool, str]:
    """
    Сохраняет текущее состояние как НОВЫЙ проект.
    Полезно, если нужно сделать копию.
    """
    main_window.context["project_id"] = None
    return save_current_project(main_window)