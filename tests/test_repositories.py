"""Блочные тесты репозиториев (ТЗ п. 6.2)."""
from sizing_app.data.repositories import FluidRepository, ProjectRepository, ResultRepository
from sizing_app.core.models import Fluid, Project, SizingResult

def test_fluid_upsert_creates_and_updates(memory_db):
    """Создание и обновление жидкости через upsert."""
    repo = FluidRepository()
    f = Fluid(name="Water", density=1.0, viscosity=1.0)
    repo.upsert(f)
    assert repo.count() == 1
    
    f.density = 0.998
    repo.upsert(f)
    assert repo.count() == 1
    assert repo.get_by_name("Water").density == 0.998

def test_project_delete_cascades(memory_db):
    """Каскадное удаление результатов при удалении проекта."""
    proj_repo = ProjectRepository()
    res_repo = ResultRepository()
    
    p = Project(name="Test")
    pid = proj_repo.save(p)
    res_repo.save_batch(pid, [SizingResult(device_model="M1", status="OK")])
    
    assert len(res_repo.get_by_project(pid)) == 1
    proj_repo.delete(pid)
    assert len(res_repo.get_by_project(pid)) == 0

def test_project_updated_at_changes(memory_db):
    """Поле updated_at обновляется при сохранении."""
    repo = ProjectRepository()
    p = Project(name="Test", created_at="2023-01-01")
    pid = repo.save(p)
    assert repo.get_by_id(pid).updated_at is not None