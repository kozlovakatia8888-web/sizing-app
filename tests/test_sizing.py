"""Блочные тесты расчётного ядра (ТЗ п. 6.1)."""
import math
import pytest
from sizing_app.core.models import Device
from sizing_app.core.sizing import (
    check_compatibility, analyze_compatibility,
    STATUS_OK, STATUS_LIMITED, STATUS_INCOMPATIBLE
)

def make_device(**overrides):
    """Фабрика тестовых приборов."""
    defaults = {
        "model": "TEST", "type": "coriolis",
        "min_flow": 1.0, "max_flow": 100.0,
        "min_temp": -20.0, "max_temp": 150.0,
        "max_pressure": 16.0,
    }
    defaults.update(overrides)
    return Device(**defaults)

def check(device, **kwargs):
    """Хелпер для вызова проверки с дефолтными параметрами среды."""
    params = {
        "flow": 50.0, "temp": 20.0, "pressure": 2.0,
        "density": 1000.0, "viscosity": 1.0, "sound_speed": 1480.0,
        "conductivity": 500.0, "pipe_outer_mm": 60.0, "pipe_wall_mm": 5.0
    }
    params.update(kwargs)
    return check_compatibility(device=device, **params)

# --- БЛОК 1: Базовые проверки (соответствует Б4-Б9) ---

def test_flow_valid():
    """Б4: Расход в диапазоне -> Совместим."""
    status, _ = check(make_device(type="coriolis"))
    assert status == STATUS_OK

def test_flow_too_high():
    """Б5: Расход выше max -> Несовместим."""
    status, msg = check(make_device(type="coriolis"), flow=150.0)
    assert status == STATUS_INCOMPATIBLE
    assert "вне" in msg

def test_temp_valid():
    """Б6: Температура в диапазоне -> Совместим."""
    status, _ = check(make_device(type="coriolis"), temp=80.0)
    assert status == STATUS_OK

def test_temp_too_high():
    """Б7: Температура выше max -> Несовместим."""
    status, _ = check(make_device(type="coriolis"), temp=200.0)
    assert status == STATUS_INCOMPATIBLE

def test_pressure_valid():
    """Б8: Давление ниже max -> Совместим."""
    status, _ = check(make_device(type="coriolis"), pressure=10.0)
    assert status == STATUS_OK

def test_pressure_too_high():
    """Б9: Давление выше max -> Несовместим."""
    status, _ = check(make_device(type="coriolis"), pressure=63.0)
    assert status == STATUS_INCOMPATIBLE

# --- БЛОК 2: Ультразвуковые (Б10-Б11) ---

def test_ultrasonic_sound_speed_valid():
    """Б10: Скорость звука в диапазоне -> Совместим."""
    d = make_device(type="ultrasonic", min_sound_speed=1000, max_sound_speed=2000)
    status, _ = check(d, sound_speed=1480.0)
    assert status == STATUS_OK

def test_ultrasonic_sound_speed_too_low():
    """Б11: Скорость звука ниже min -> Ограниченно."""
    d = make_device(type="ultrasonic", min_sound_speed=1000, max_sound_speed=2000)
    status, _ = check(d, sound_speed=340.0)
    assert status == STATUS_LIMITED  # В новой логике это LIMITED, а не INCOMPATIBLE

def test_ultrasonic_missing_catalog_data():
    """Новое: Границы не заданы в каталоге -> Ограниченно."""
    d = make_device(type="ultrasonic", min_sound_speed=None, max_sound_speed=None)
    status, _ = check(d, sound_speed=1480.0)
    assert status == STATUS_LIMITED

# --- БЛОК 3: Электромагнитные (Б12-Б13) ---

def test_electromagnetic_conductivity_valid():
    """Б12: Проводимость выше min -> Совместим."""
    d = make_device(type="electromagnetic", min_conductivity=5.0)
    status, _ = check(d, conductivity=50.0)
    assert status == STATUS_OK

def test_electromagnetic_conductivity_too_low():
    """Б13: Проводимость ниже min -> Ограниченно."""
    d = make_device(type="electromagnetic", min_conductivity=5.0)
    status, _ = check(d, conductivity=0.5)
    assert status == STATUS_LIMITED

def test_electromagnetic_missing_catalog_data():
    """Новое: Порог проводимости не задан -> Ограниченно."""
    d = make_device(type="electromagnetic", min_conductivity=None)
    status, _ = check(d, conductivity=500.0)
    assert status == STATUS_LIMITED

# --- БЛОК 4: Вихревые (Б14-Б15) ---

def test_vortex_reynolds_valid():
    """Б14: Re > min_reynolds -> Совместим."""
    d = make_device(type="vortex", min_reynolds=20000)
    # Q=50, D=50мм, rho=1000, mu=1 -> Re ~ 350000
    status, _ = check(d)
    assert status == STATUS_OK

def test_vortex_reynolds_too_low():
    """Б15: Re < min_reynolds -> Ограниченно."""
    d = make_device(type="vortex", min_reynolds=20000)
    # Q=0.5, D=50мм -> Re ~ 3500
    status, _ = check(d, flow=0.5)
    assert status == STATUS_LIMITED

# --- БЛОК 5: Валидация (новое по ТЗ) ---

@pytest.mark.parametrize("invalid_value", [float("nan"), float("inf"), float("-inf")])
def test_nan_inf_rejected(invalid_value):
    """Новое: Защита от NaN и бесконечностей."""
    status, _ = check(make_device(), flow=invalid_value)
    assert status == STATUS_INCOMPATIBLE

def test_negative_density_rejected():
    """Новое: Отрицательная плотность -> Несовместим."""
    status, _ = check(make_device(), density=-1.0)
    assert status == STATUS_INCOMPATIBLE

def test_unknown_device_type():
    """Новое: Неизвестный тип прибора -> Ограниченно."""
    d = make_device(type="magnetic")
    status, _ = check(d)
    assert status == STATUS_LIMITED