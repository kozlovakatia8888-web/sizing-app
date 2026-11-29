"""Блочные тесты единиц измерения (ТЗ п. 3.3)."""
import pytest
from sizing_app.core import units

def test_density_db_to_si():
    """Плотность г/см³ -> кг/м³."""
    assert units.density_db_to_si(1.0) == 1000.0
    assert units.density_db_to_si(0.998) == 998.0

def test_density_si_to_db():
    """Плотность кг/м³ -> г/см³."""
    assert units.density_si_to_db(1000.0) == 1.0

def test_viscosity_conversion():
    """Вязкость мПа·с -> Па·с."""
    assert units.viscosity_db_to_si(1.0) == 0.001