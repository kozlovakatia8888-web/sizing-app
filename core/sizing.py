"""Сервис подбора расходомеров. Чистая логика без UI."""
import math
from typing import Optional
from sizing_app.core.models import Device, Fluid


# Типы и человекочитаемые названия статусов
STATUS_OK = "OK"
STATUS_LIMITED = "Ограниченно"
STATUS_INCOMPATIBLE = "Несовместим"

# Русские ярлыки для UI
STATUS_LABEL = {
    STATUS_OK: "Совместим",
    STATUS_LIMITED: "Ограниченно",
    STATUS_INCOMPATIBLE: "Несовместим",
}


def check_compatibility(
    device: Device,
    flow: float,
    temp: float,
    pressure: float,
    density: float,
    viscosity: float,
    sound_speed: float,
    conductivity: float = 0.0,
    pipe_outer_mm: float = 0.0,
    pipe_wall_mm: float = 0.0,
) -> tuple[str, str]:
    """
    Возвращает (status, message).
    status — один из STATUS_OK / STATUS_LIMITED / STATUS_INCOMPATIBLE.
    """
    # 1) Расход
    if flow < device.min_flow or flow > device.max_flow:
        return (STATUS_INCOMPATIBLE,
                f"Расход {flow:.2f} вне [{device.min_flow:g}–{device.max_flow:g}] м³/ч")

    # 2) Температура
    if temp < device.min_temp or temp > device.max_temp:
        return (STATUS_INCOMPATIBLE,
                f"Температура {temp:g}°C вне [{device.min_temp:g}–{device.max_temp:g}]")

    # 3) Давление
    if pressure > device.max_pressure:
        return (STATUS_INCOMPATIBLE,
                f"Давление {pressure:g} бар > {device.max_pressure:g}")

    # 4) Специфические проверки
    if device.type == "ultrasonic":
        if device.min_sound_speed is not None and sound_speed:
            if sound_speed < device.min_sound_speed or sound_speed > device.max_sound_speed:
                return (STATUS_LIMITED,
                        f"Скорость звука {sound_speed:g} м/с вне "
                        f"[{device.min_sound_speed:g}–{device.max_sound_speed:g}]")
        return (STATUS_OK, "OK")

    if device.type == "electromagnetic":
        if device.min_conductivity is not None and conductivity < device.min_conductivity:
            return (STATUS_LIMITED,
                    f"Проводимость {conductivity:g} мкС/см < {device.min_conductivity:g}")
        return (STATUS_OK, "OK")

    if device.type == "vortex":
        if pipe_outer_mm > 0 and viscosity > 0 and density > 0:
            inner_m = (pipe_outer_mm - 2 * pipe_wall_mm) / 1000.0
            if inner_m > 0:
                area = math.pi * inner_m ** 2 / 4.0
                v = (flow / 3600.0) / area if area > 0 else 0.0
                dyn_visc = viscosity / 1000.0
                Re = density * v * inner_m / dyn_visc if dyn_visc > 0 else 0.0
                if device.min_reynolds and Re < device.min_reynolds:
                    return (STATUS_LIMITED,
                            f"Re={Re:.0f} < {device.min_reynolds:g}")
        return (STATUS_OK, "OK")

    # coriolis и остальные — только общие проверки
    return (STATUS_OK, "OK")