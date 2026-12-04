"""Блочные тесты репозиториев (ТЗ п. 6.2)."""
import pytest
from sizing_app.data.repositories import (
    FluidRepository, DeviceRepository, ProjectRepository, ResultRepository,
)
from sizing_app.core.models import Fluid, Device, Project, SizingResult


def test_fluid_upsert_creates_and_updates(memory_db):
    repo = FluidRepository()
    f = Fluid(name="Water", density=1.0, viscosity=1.0)
    repo.upsert(f)
    assert repo.count() == 1

    f.density = 0.998
    repo.upsert(f)
    assert repo.count() == 1
    assert repo.get_by_name("Water").density == 0.998


def test_fluid_search(memory_db):
    repo = FluidRepository()
    repo.upsert(Fluid(name="Water (tap)", density=1.0))
    repo.upsert(Fluid(name="Sea water", density=1.025))
    repo.upsert(Fluid(name="Oil", density=0.9))

    results = repo.search("water")
    assert len(results) == 2


def test_device_search_by_type_and_query(memory_db):
    repo = DeviceRepository()
    repo.upsert(Device(model="US-1", type="ultrasonic", manufacturer="KROHNE"))
    repo.upsert(Device(model="EM-1", type="electromagnetic", manufacturer="KROHNE"))
    repo.upsert(Device(model="COR-1", type="coriolis", manufacturer="Emerson"))

    assert len(repo.search(device_type="ultrasonic")) == 1
    assert len(repo.search(query="krohne")) == 2
    assert len(repo.search(query="cor")) == 1


def test_project_save_and_load(memory_db):
    repo = ProjectRepository()
    p = Project(name="Test", customer="Client", data={"field": "value"})
    pid = repo.save(p)

    loaded = repo.get_by_id(pid)
    assert loaded.name == "Test"
    assert loaded.data == {"field": "value"}


def test_project_updated_at_changes(memory_db):
    repo = ProjectRepository()
    p = Project(name="Test")
    pid = repo.save(p)
    first = repo.get_by_id(pid).updated_at

    import time
    time.sleep(0.01)
    repo.save(repo.get_by_id(pid))
    second = repo.get_by_id(pid).updated_at

    assert first != second


def test_project_delete_cascades_results(memory_db):
    proj_repo = ProjectRepository()
    res_repo = ResultRepository()

    p = Project(name="Test")
    pid = proj_repo.save(p)
    res_repo.save_batch(pid, [SizingResult(device_model="M1", status="OK")])

    assert len(res_repo.get_by_project(pid)) == 1
    proj_repo.delete(pid)
    assert len(res_repo.get_by_project(pid)) == 0


def test_project_search(memory_db):
    repo = ProjectRepository()
    repo.save(Project(name="Project A", customer="Client X"))
    repo.save(Project(name="Project B", customer="Client Y"))

    assert len(repo.search("project")) == 2
    assert len(repo.search("client x")) == 1