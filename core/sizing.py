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
        # Для вихревого принципа критично число Рейнольдса.
        # Если не можем его посчитать — не выдаём «OK».

        # 1) Проверяем, что геометрия корректна
        if pipe_outer_mm <= 0:
            return (STATUS_LIMITED,
                    "Не задан наружный диаметр трубы — Re не рассчитан")

        inner_m = (pipe_outer_mm - 2 * pipe_wall_mm) / 1000.0
        if inner_m <= 0:
            return (STATUS_INCOMPATIBLE,
                    f"Внутренний диаметр ≤ 0 "
                    f"(Dн={pipe_outer_mm:g} мм, стенка={pipe_wall_mm:g} мм)")

        # 2) Проверяем, что плотность и вязкость заданы и корректны
        if density <= 0 or not math.isfinite(density):
            return (STATUS_LIMITED,
                    "Некорректная плотность — Re не рассчитан")
        if viscosity <= 0 or not math.isfinite(viscosity):
            return (STATUS_LIMITED,
                    "Некорректная вязкость — Re не рассчитан")

        # 3) Считаем Re
        area = math.pi * inner_m ** 2 / 4.0
        v = (flow / 3600.0) / area if area > 0 else 0.0
        dyn_visc = viscosity / 1000.0
        Re = density * v * inner_m / dyn_visc

        # 4) Проверяем, что Re получилось разумным
        if not math.isfinite(Re):
            return (STATUS_LIMITED,
                    "Не удалось корректно рассчитать число Рейнольдса")

        min_re = device.min_reynolds or 20000
        if Re < min_re:
            return (STATUS_LIMITED, f"Re={Re:.0f} < {min_re:g}")
        return (STATUS_OK, f"Re={Re:.0f}")
    
    # coriolis и остальные — только общие проверки
    return (STATUS_OK, "OK")