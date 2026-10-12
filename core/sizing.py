"""Проверка совместимости расходомеров с условиями эксплуатации."""

import math

from sizing_app.core.models import Device


STATUS_OK = "OK"
STATUS_LIMITED = "Ограниченно"
STATUS_INCOMPATIBLE = "Несовместим"

STATUS_LABEL = {
    STATUS_OK: "Совместим",
    STATUS_LIMITED: "Ограниченно",
    STATUS_INCOMPATIBLE: "Несовместим",
}


def _finite(value):
    """True, если значение можно представить конечным числом."""
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError, OverflowError):
        return False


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
    """Возвращает пару (статус, пояснение)."""

    parameters = {
        "Расход": flow,
        "Температура": temp,
        "Давление": pressure,
        "Плотность": density,
        "Вязкость": viscosity,
        "Скорость звука": sound_speed,
        "Проводимость": conductivity,
        "Наружный диаметр трубы": pipe_outer_mm,
        "Толщина стенки трубы": pipe_wall_mm,
    }

    for name, value in parameters.items():
        if not _finite(value):
            return (
                STATUS_INCOMPATIBLE,
                f"Параметр «{name}» должен быть конечным числом",
            )

    if flow <= 0:
        return STATUS_INCOMPATIBLE, "Расход должен быть больше 0"

    if temp < -273.15:
        return STATUS_INCOMPATIBLE, "Температура ниже абсолютного нуля"

    if pressure < 0:
        return STATUS_INCOMPATIBLE, "Давление не может быть отрицательным"

    if density <= 0:
        return STATUS_INCOMPATIBLE, "Плотность должна быть больше 0"

    if viscosity <= 0:
        return STATUS_INCOMPATIBLE, "Вязкость должна быть больше 0"

    if sound_speed < 0:
        return STATUS_INCOMPATIBLE, "Скорость звука не может быть отрицательной"

    if conductivity < 0:
        return STATUS_INCOMPATIBLE, "Проводимость не может быть отрицательной"

    if pipe_outer_mm < 0 or pipe_wall_mm < 0:
        return (
            STATUS_INCOMPATIBLE,
            "Размеры трубы не могут быть отрицательными",
        )

    # Проверяем корректность диапазонов в каталоге.
    device_limits = {
        "минимальный расход": device.min_flow,
        "максимальный расход": device.max_flow,
        "минимальная температура": device.min_temp,
        "максимальная температура": device.max_temp,
        "максимальное давление": device.max_pressure,
    }

    for name, value in device_limits.items():
        if not _finite(value):
            return (
                STATUS_LIMITED,
                f"В каталоге не задан корректный параметр: {name}",
            )

    if device.min_flow < 0 or device.max_flow < device.min_flow:
        return STATUS_LIMITED, "Некорректный диапазон расхода в каталоге"

    if device.max_temp < device.min_temp:
        return STATUS_LIMITED, "Некорректный диапазон температуры в каталоге"

    if device.max_pressure < 0:
        return STATUS_LIMITED, "Некорректное максимальное давление в каталоге"

    # 1. Общие ограничения прибора.
    if flow < device.min_flow or flow > device.max_flow:
        return (
            STATUS_INCOMPATIBLE,
            f"Расход {flow:.2f} вне "
            f"[{device.min_flow:g}–{device.max_flow:g}] м³/ч",
        )

    if temp < device.min_temp or temp > device.max_temp:
        return (
            STATUS_INCOMPATIBLE,
            f"Температура {temp:g} °C вне "
            f"[{device.min_temp:g}–{device.max_temp:g}]",
        )

    if pressure > device.max_pressure:
        return (
            STATUS_INCOMPATIBLE,
            f"Давление {pressure:g} бар > {device.max_pressure:g}",
        )

    # 2. Ультразвуковой расходомер.
    if device.type == "ultrasonic":
        lower = device.min_sound_speed
        upper = device.max_sound_speed

        if lower is not None or upper is not None:
            if sound_speed <= 0:
                return (
                    STATUS_LIMITED,
                    "Не задана положительная скорость звука "
                    "для проверки прибора",
                )

            if lower is not None and not _finite(lower):
                return STATUS_LIMITED, "Некорректная нижняя граница скорости звука"

            if upper is not None and not _finite(upper):
                return STATUS_LIMITED, "Некорректная верхняя граница скорости звука"

            if lower is not None and upper is not None and lower > upper:
                return STATUS_LIMITED, "Некорректный диапазон скорости звука в каталоге"

            if lower is not None and sound_speed < lower:
                return (
                    STATUS_LIMITED,
                    f"Скорость звука {sound_speed:g} м/с "
                    f"ниже минимальной {lower:g} м/с",
                )

            if upper is not None and sound_speed > upper:
                return (
                    STATUS_LIMITED,
                    f"Скорость звука {sound_speed:g} м/с "
                    f"выше максимальной {upper:g} м/с",
                )

            if lower is None or upper is None:
                return (
                    STATUS_LIMITED,
                    "Проверка скорости звука неполная: "
                    "в каталоге отсутствует одна из границ",
                )

        return STATUS_OK, "OK"

    # 3. Электромагнитный расходомер.
    if device.type == "electromagnetic":
        minimum = device.min_conductivity

        if minimum is not None:
            if not _finite(minimum) or minimum < 0:
                return STATUS_LIMITED, "Некорректный порог проводимости в каталоге"

            if conductivity < minimum:
                return (
                    STATUS_LIMITED,
                    f"Проводимость {conductivity:g} мкСм/см "
                    f"< {minimum:g} мкСм/см",
                )

        return STATUS_OK, "OK"

    # 4. Вихревой расходомер.
    if device.type == "vortex":
        if pipe_outer_mm <= 0:
            return (
                STATUS_LIMITED,
                "Не задан наружный диаметр трубы — число Рейнольдса не рассчитано",
            )

        inner_mm = pipe_outer_mm - 2 * pipe_wall_mm

        if inner_mm <= 0:
            return (
                STATUS_INCOMPATIBLE,
                "Толщина стенки должна быть меньше половины "
                "наружного диаметра трубы",
            )

        inner_m = inner_mm / 1000.0
        area = math.pi * inner_m**2 / 4.0
        velocity = (flow / 3600.0) / area

        # Входная вязкость задаётся в мПа·с, для расчёта — Па·с.
        dynamic_viscosity = viscosity / 1000.0
        reynolds = density * velocity * inner_m / dynamic_viscosity

        if not math.isfinite(reynolds):
            return (
                STATUS_LIMITED,
                "Не удалось корректно рассчитать число Рейнольдса",
            )

        min_re = device.min_reynolds

        if min_re is None:
            return (
                STATUS_LIMITED,
                "В каталоге не задан минимальный Re для этой модели",
            )

        if not _finite(min_re) or min_re <= 0:
            return (
                STATUS_LIMITED,
                "В каталоге задан некорректный минимальный Re",
            )

        if reynolds < min_re:
            return (
                STATUS_LIMITED,
                f"Re={reynolds:.0f} < {min_re:g}",
            )

        return STATUS_OK, f"Re={reynolds:.0f}"

    # 5. Кориолисовые и другие типы.
    # Для них пока выполняются только общие проверки.
    return STATUS_OK, "OK"