import pytest
from datetime import datetime
from sizing_app.core.models import Project
from sizing_app.services.project_service import save_current_project, load_project

class MockMainWindow:
    def __init__(self):
        self.context = {"project_id": None, "sizing_results": []}
        self.page_instances = {}
    
    def collect_all_data(self):
        return {"Project": {"project_name": "Test", "customer": "Client"}}
    
    def get_page(self, key): return None
    def apply_all_data(self, data): pass

@pytest.fixture
def mock_main():
    return MockMainWindow()

def test_save_new_project(mock_main, mocker):
    # Мокаем репозиторий
    mock_repo = mocker.patch("sizing_app.services.project_service.ProjectRepository")
    mock_repo.return_value.save.return_value = 42
    
    ok, msg = save_current_project(mock_main)
    assert ok is True
    assert "создан" in msg
    assert mock_main.context["project_id"] == 42

def test_save_existing_project_keeps_created_at(mock_main, mocker):
    mock_main.context["project_id"] = 42
    mock_repo = mocker.patch("sizing_app.services.project_service.ProjectRepository")
    mock_repo.return_value.get_by_id.return_value.created_at = "2023-01-01T12:00:00"
    mock_repo.return_value.save.return_value = 42
    
    ok, msg = save_current_project(mock_main)
    assert ok is True
    assert "обновлён" in msg
    # Проверяем, что created_at не перезаписался текущей датой
    saved_project = mock_repo.return_value.save.call_args[0][0]
    assert saved_project.created_at == "2023-01-01T12:00:00"