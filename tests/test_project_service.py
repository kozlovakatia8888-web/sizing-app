"""Блочные тесты сохранения/загрузки проектов (ТЗ п. 6.3)."""
import pytest
from unittest.mock import MagicMock
from sizing_app.services.project_service import (
    save_current_project, load_project, save_as_new,
)


class MockMainWindow:
    def __init__(self):
        self.context = {"project_id": None, "sizing_results": []}
        self.page_instances = {}
        self.root = None

    def collect_all_data(self):
        return {"Project": {"project_name": "Test", "customer": "Client"}}

    def get_page(self, key):
        page = MagicMock()
        page.get_data.return_value = {"project_name": "Test"}
        page.set_data = MagicMock()
        return page

    def apply_all_data(self, data):
        pass


def test_save_new_project(mocker):
    main = MockMainWindow()
    mock_repo = mocker.patch(
        "sizing_app.services.project_service.ProjectRepository"
    )
    mock_repo.return_value.save.return_value = 42

    ok, msg = save_current_project(main)
    assert ok is True
    assert "создан" in msg
    assert main.context["project_id"] == 42


def test_save_existing_project_keeps_created_at(mocker):
    main = MockMainWindow()
    main.context["project_id"] = 42

    mock_repo = mocker.patch(
        "sizing_app.services.project_service.ProjectRepository"
    )
    mock_repo.return_value.get_by_id.return_value.created_at = "2023-01-01T12:00:00"
    mock_repo.return_value.save.return_value = 42

    ok, msg = save_current_project(main)
    assert ok is True
    assert "обновлён" in msg

    saved_project = mock_repo.return_value.save.call_args[0][0]
    assert saved_project.created_at == "2023-01-01T12:00:00"


def test_load_project_sets_context(mocker):
    main = MockMainWindow()

    mock_repo = mocker.patch(
        "sizing_app.services.project_service.ProjectRepository"
    )
    proj = MagicMock()
    proj.name = "Test"
    proj.data = {"Project": {"project_name": "Test"}}
    mock_repo.return_value.get_by_id.return_value = proj

    mock_res_repo = mocker.patch(
        "sizing_app.services.project_service.ResultRepository"
    )
    mock_res_repo.return_value.get_by_project.return_value = []

    ok, msg = load_project(main, 42)
    assert ok is True
    assert main.context["project_id"] == 42