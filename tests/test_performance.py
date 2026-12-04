"""Нагрузочные тесты (Н1–Н2)."""
import time
import pytest
from sizing_app.core.sizing import check_compatibility
from sizing_app.core.models import Device
from sizing_app.services import pdf_service

pytestmark = pytest.mark.slow


def make_device(i):
    return Device(
        model=f"DEV-{i}", type="coriolis",
        min_flow=1, max_flow=1000,
        min_temp=-20, max_temp=200,
        max_pressure=40,
    )


@pytest.mark.parametrize("n", [100, 500, 1000])
def test_sizing_many_devices_under_1s(n):
    devices = [make_device(i) for i in range(n)]
    params = dict(
        flow=50, temp=20, pressure=2, density=1000,
        viscosity=1, sound_speed=1480, conductivity=500,
        pipe_outer_mm=60, pipe_wall_mm=5,
    )
    start = time.perf_counter()
    for d in devices:
        check_compatibility(d, **params)
    elapsed = time.perf_counter() - start
    assert elapsed < 1.0, f"{n} приборов: {elapsed:.2f} с"


def test_pdf_50_rows_under_3s(tmp_path):
    path = tmp_path / "big.pdf"
    results = [
        {"device_model": f"M{i}", "device_type": "coriolis",
         "status": "Совместим", "message": "OK", "flow": 50}
        for i in range(50)
    ]
    start = time.perf_counter()
    pdf_service.export_pdf(
        path=str(path),
        project_data={"project_name": "Big"},
        sizing_results=results,
        fluid_data={},
    )
    elapsed = time.perf_counter() - start
    assert elapsed < 3.0, f"PDF на 50 строк: {elapsed:.2f} с"