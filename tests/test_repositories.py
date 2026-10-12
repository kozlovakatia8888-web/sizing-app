import os
import pytest

from sizing_app import config
from sizing_app.data.database import init_db, close
from sizing_app.data.repositories import FluidRepository, DeviceRepository
from sizing_app.core.models import Fluid, Device


@pytest.fixture(autouse=True)
def temp_db(monkeypatch, tmp_path):
    """Используем временную БД вместо рабочей"""
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(
        config, "get",
        lambda section, key, fallback=None: (
            str(db_path) if (section, key) == ("database", "path") else fallback
        )
    )
    close()
    init_db()
    yield
    close()

def test_fluid_crud():
    repo = FluidRepository()
    f = Fluid(name="TestFluid", density=1.5, viscosity=2.0, sound_speed=1000)
    fid = repo.add(f)
    assert fid > 0

    fetched = repo.get_by_name("TestFluid")
    assert fetched is not None
    assert fetched.density == 1.5

    fetched.density = 2.5
    repo.update(fetched)
    assert repo.get_by_id(fid).density == 2.5

    repo.delete(fid)
    assert repo.get_by_id(fid) is None


def test_device_filter_by_type():
    repo = DeviceRepository()
    repo.add(Device(model="D1", type="ultrasonic"))
    repo.add(Device(model="D2", type="vortex"))
    repo.add(Device(model="D3", type="ultrasonic"))

    us = repo.get_by_type("ultrasonic")
    assert len(us) == 2
    assert all(d.type == "ultrasonic" for d in us)