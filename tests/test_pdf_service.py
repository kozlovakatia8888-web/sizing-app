"""Тесты генерации PDF (ТЗ п. 3.8)."""
import os
import pytest
from sizing_app.services import pdf_service


def test_pdf_generation(tmp_path):
    path = tmp_path / "report.pdf"
    pdf_service.export_pdf(
        path=str(path),
        project_data={"project_name": "Test Project", "customer": "Client"},
        sizing_results=[
            {"device_model": "M1", "device_type": "coriolis",
             "status": "Совместим", "message": "OK", "flow": 50},
        ],
        fluid_data={
            "fluid_choice": "Water",
            "fluid": {"density": 1000, "viscosity": 1, "temperature": 20},
            "pipe": {"outer_dia": 60, "wall_thickness": 5},
        },
        extra_data={},
    )
    assert os.path.exists(path)
    assert os.path.getsize(path) > 0


def test_suggest_filename():
    name = pdf_service.suggest_filename({"project_name": "Test Project"})
    assert name.startswith("Отчёт_")
    assert name.endswith(".pdf")
    assert "Test_Project" in name


def test_is_cyrillic_supported():
    """Функция возвращает bool, не падает."""
    result = pdf_service.is_cyrillic_supported()
    assert isinstance(result, bool)