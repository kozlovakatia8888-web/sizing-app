"""Блочные тесты расчётного ядра (ТЗ п. 6.1)."""
import math
import pytest
from sizing_app.core.models import Device
from sizing_app.core.sizing import (
    check_compatibility, analyze_compatibility,
    calculate_velocity, calculate_reynolds,
    STATUS_OK, STATUS_LIMITED, STATUS_INCOMPATIBLE,
)


def make_device(**overrides):
    defaults = {
        "model": "TEST", "type": "coriolis",
        "min_flow": 1.0, "max_flow": 100.0,
        "min_temp": -20.0, "max_temp": 150.0,
        "max_pressure": 16.0,
    }
    defaults.update(overrides)
    return Device(**defaults)


def check(device, **kwargs):
    params = {
        "flow": 50.0, "temp": 20.0, "pressure": 2.0,
        "density": 1000.0, "viscosity": 1.0, "sound_speed": 1480.0,
        "conductivity": 500.0, "pipe_outer_mm": 60.0, "pipe_wall_mm": 5.0,
    }
    params.update(kwargs)
    return check_compatibility(device=device, **params)


# --- Математика ---

def test_reynolds_calculation():
    """Re = ρ·v·D / μ = 1000·2·0.05/0.001 = 100000."""
    assert calculate_reynolds(1000, 2.0, 0.05, 0.001) == 100000.0


def test_flow_velocity_calculation():
    """v = Q / A, A = π·D²/4."""
    v = calculate_velocity(0.00393 * 3600, 0.05)
    assert pytest.approx(v, rel=0.05) == 2.0


# --- Общие проверки ---

def test_flow_valid():
    status, _ = check(make_device(type="coriolis"))
    assert status == STATUS_OK


def test_flow_too_high():
    status, msg = check(make_device(type="coriolis"), flow=150.0)
    assert status == STATUS_INCOMPATIBLE
    assert "вне" in msg


def test_flow_too_low():
    status, _ = check(make_device(type="coriolis"), flow=0.5)
    assert status == STATUS_INCOMPATIBLE


def test_temp_too_high():
    status, _ = check(make_device(type="coriolis"), temp=200.0)
    assert status == STATUS_INCOMPATIBLE


def test_temp_too_low():
    status, _ = check(make_device(type="coriolis"), temp=-40.0)
    assert status == STATUS_INCOMPATIBLE


def test_pressure_too_high():
    status, _ = check(make_device(type="coriolis"), pressure=63.0)
    assert status == STATUS_INCOMPATIBLE


def test_pressure_negative():
    status, _ = check(make_device(type="coriolis"), pressure=-1.0)
    assert status == STATUS_INCOMPATIBLE


# --- Ультразвуковые ---

def test_ultrasonic_sound_speed_valid():
    d = make_device(type="ultrasonic", min_sound_speed=1000, max_sound_speed=2000)
    status, _ = check(d, sound_speed=1480.0)
    assert status == STATUS_OK


def test_ultrasonic_sound_speed_too_low():
    d = make_device(type="ultrasonic", min_sound_speed=1000, max_sound_speed=2000)
    status, msg = check(d, sound_speed=340.0)
    assert status == STATUS_LIMITED
    assert "ниже" in msg


def test_ultrasonic_sound_speed_too_high():
    d = make_device(type="ultrasonic", min_sound_speed=1000, max_sound_speed=2000)
    status, _ = check(d, sound_speed=2500.0)
    assert status == STATUS_LIMITED


def test_ultrasonic_missing_catalog_data():
    d = make_device(type="ultrasonic", min_sound_speed=None, max_sound_speed=None)
    status, msg = check(d, sound_speed=1480.0)
    assert status == STATUS_LIMITED
    assert "не заданы" in msg


# --- Электромагнитные ---

def test_electromagnetic_conductivity_valid():
    d = make_device(type="electromagnetic", min_conductivity=5.0)
    status, _ = check(d, conductivity=50.0)
    assert status == STATUS_OK


def test_electromagnetic_conductivity_too_low():
    d = make_device(type="electromagnetic", min_conductivity=5.0)
    status, _ = check(d, conductivity=0.5)
    assert status == STATUS_LIMITED


def test_electromagnetic_missing_catalog_data():
    d = make_device(type="electromagnetic", min_conductivity=None)
    status, _ = check(d, conductivity=500.0)
    assert status == STATUS_LIMITED


# --- Вихревые ---

def test_vortex_reynolds_valid():
    d = make_device(type="vortex", min_reynolds=20000)
    status, _ = check(d)
    assert status == STATUS_OK


def test_vortex_reynolds_too_low():
    d = make_device(type="vortex", min_reynolds=20000)
    status, _ = check(d, flow=0.5)
    assert status == STATUS_LIMITED


def test_vortex_invalid_geometry():
    d = make_device(type="vortex", min_reynolds=20000)
    status, _ = check(d, pipe_outer_mm=10.0, pipe_wall_mm=5.0)
    assert status == STATUS_INCOMPATIBLE


# --- Валидация ---

@pytest.mark.parametrize("invalid_value", [float("nan"), float("inf"), float("-inf")])
def test_nan_inf_rejected(invalid_value):
    status, _ = check(make_device(), flow=invalid_value)
    assert status == STATUS_INCOMPATIBLE


def test_negative_density_rejected():
    status, _ = check(make_device(), density=-1.0)
    assert status == STATUS_INCOMPATIBLE


def test_zero_viscosity_rejected():
    status, _ = check(make_device(), viscosity=0.0)
    assert status == STATUS_INCOMPATIBLE


def test_unknown_device_type():
    d = make_device(type="magnetic")
    status, _ = check(d)
    assert status == STATUS_LIMITED


def test_analyze_compatibility_returns_limitations():
    d = make_device(type="ultrasonic", min_sound_speed=1000, max_sound_speed=2000)
    result = analyze_compatibility(
        device=d, flow=50, temp=20, pressure=2,
        density=1000, viscosity=1, sound_speed=340,
    )
    assert result.status == STATUS_LIMITED
    assert len(result.limitations) > 0