"""Блочные тесты единиц измерения (ТЗ п. 3.3)."""
import pytest
from sizing_app.core import units

def test_density_db_to_si():
    assert units.density_db_to_si(1.0) == 1000.0
    assert units.density_db_to_si(0.998) == 998.0

def test_density_si_to_db():
    assert units.density_si_to_db(1000.0) == 1.0
    assert units.density_si_to_db(998.0) == 0.998

def test_viscosity_conversion():
    assert units.viscosity_db_to_si(1.0) == 0.001
    assert units.viscosity_si_to_db(0.001) == 1.0

def test_bar_to_pa():
    assert units.bar_to_pa(1.0) == 100_000.0
    assert units.bar_to_pa(2.5) == 250_000.0