"""Блочные тесты CSV-сервиса (ТЗ п. 6.3)."""
from sizing_app.services.csv_service import import_fluids_csv

class MockFluidRepo:
    def __init__(self): self.items = {}
    def get_by_name(self, name): return self.items.get(name)
    def upsert(self, f): self.items[f.name] = f

def test_import_valid_csv(tmp_path):
    """Корректный CSV -> все строки импортированы."""
    csv_file = tmp_path / "fluids.csv"
    csv_file.write_text("name,density,viscosity\nWater,1.0,1.0\n", encoding="utf-8")
    report = import_fluids_csv(str(csv_file), MockFluidRepo())
    assert report.inserted == 1
    assert report.skipped == 0

def test_import_csv_with_errors(tmp_path):
    """CSV с ошибками -> отчет об ошибках."""
    csv_file = tmp_path / "fluids.csv"
    csv_file.write_text("name,density,viscosity\nWater,1.0,1.0\nBad,abc,1.0\n", encoding="utf-8")
    report = import_fluids_csv(str(csv_file), MockFluidRepo())
    assert report.inserted == 1
    assert report.skipped == 1
    assert len(report.errors) == 1
    assert "не является числом" in str(report.errors[0])

def test_import_csv_missing_columns(tmp_path):
    """Отсутствие обязательной колонки -> ошибка."""
    csv_file = tmp_path / "fluids.csv"
    csv_file.write_text("name,viscosity\nWater,1.0\n", encoding="utf-8")
    report = import_fluids_csv(str(csv_file), MockFluidRepo())
    assert "density" in report.missing_columns