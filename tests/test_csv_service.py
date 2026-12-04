"""Блочные тесты CSV-сервиса (ТЗ п. 6.3)."""
import pytest
from sizing_app.services.csv_service import (
    import_fluids_csv, import_devices_csv, export_fluids_csv,
)


class MockFluidRepo:
    def __init__(self):
        self.items = {}

    def get_by_name(self, name):
        return self.items.get(name)

    def upsert(self, f):
        self.items[f.name] = f


class MockDeviceRepo:
    def __init__(self):
        self.items = {}

    def get_by_model(self, model):
        return self.items.get(model)

    def upsert(self, d):
        self.items[d.model] = d


def test_import_valid_csv(tmp_path):
    csv_file = tmp_path / "fluids.csv"
    csv_file.write_text(
        "name,density,viscosity\nWater,1.0,1.0\n", encoding="utf-8"
    )
    report = import_fluids_csv(str(csv_file), MockFluidRepo())
    assert report.inserted == 1
    assert report.skipped == 0


def test_import_csv_with_errors(tmp_path):
    csv_file = tmp_path / "fluids.csv"
    csv_file.write_text(
        "name,density,viscosity\nWater,1.0,1.0\nBad,abc,1.0\n",
        encoding="utf-8",
    )
    report = import_fluids_csv(str(csv_file), MockFluidRepo())
    assert report.inserted == 1
    assert report.skipped == 1
    assert len(report.errors) == 1
    assert "не является числом" in str(report.errors[0])


def test_import_csv_missing_columns(tmp_path):
    csv_file = tmp_path / "fluids.csv"
    csv_file.write_text("name,viscosity\nWater,1.0\n", encoding="utf-8")
    report = import_fluids_csv(str(csv_file), MockFluidRepo())
    assert "density" in report.missing_columns


def test_export_fluids(tmp_path):
    from sizing_app.core.models import Fluid
    path = tmp_path / "out.csv"
    count = export_fluids_csv(str(path), [
        Fluid(name="Water", density=1.0, viscosity=1.0),
    ])
    assert count == 1
    content = path.read_text(encoding="utf-8-sig")
    assert "Water" in content


def test_import_devices_with_invalid_type(tmp_path):
    csv_file = tmp_path / "devices.csv"
    csv_file.write_text(
        "model,type,min_flow,max_flow\n"
        "US-1,ultrasonic,1,100\n"
        "BAD,invalid_type,1,100\n",
        encoding="utf-8",
    )
    report = import_devices_csv(str(csv_file), MockDeviceRepo())
    assert report.inserted == 1
    assert report.skipped == 1
    assert "type" in str(report.errors[0])