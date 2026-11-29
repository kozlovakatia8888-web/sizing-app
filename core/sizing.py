"""Проверка совместимости расходомеров с условиями эксплуатации."""

import math
from dataclasses import dataclass, field

from sizing_app.core.models import Device


# ============================================================
# КОНСТАНТЫ СТАТУСОВ
# ============================================================
STATUS_OK = "OK"
STATUS_LIMITED = "Ограниченно"
STATUS_INCOMPATIBLE = "Несовместим"

STATUS_LABEL = {
    STATUS_OK: "Совместим",
    STATUS_LIMITED: "Ограниченно",
    STATUS_INCOMPATIBLE: "Несовместим",
}

_SUPPORTED_TYPES = {"ultrasonic", "electromagnetic", "vortex", "coriolis"}


# ============================================================
# РЕЗУЛЬТАТ ПРОВЕРКИ
# ============================================================
@dataclass
class CompatibilityResult:
    """Результат проверки совместимости.

    limitations — конкретные причины ограничения/несовместимости;
    unchecked   — параметры, которые не удалось проверить
                  из-за отсутствия данных в каталоге или на входе.
    """
    status: str
    message: str
    limitations: list[str] = field(default_factory=list)
    unchecked: list[str] = field(default_factory=list)

    def as_tuple(self) -> tuple[str, str]:
        return self.status, self.message


def _incompatible(message: str, **kwargs) -> CompatibilityResult:
    return CompatibilityResult(STATUS_INCOMPATIBLE, message, **kwargs)


def _limited(message: str, **kwargs) -> CompatibilityResult:
    return CompatibilityResult(STATUS_LIMITED, message, **kwargs)


def _ok(message: str = "OK", **kwargs) -> CompatibilityResult:
    return CompatibilityResult(STATUS_OK, message, **kwargs)


def _finite(value) -> bool:
    """True, если значение можно представить конечным числом."""
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError, OverflowError):
        return False


# ============================================================
# ФИЗИЧЕСКИЕ РАСЧЁТЫ (ВЫДЕЛЕНЫ ДЛЯ ТЕСТОВ)
# ============================================================

def calculate_velocity(flow_m3h: float, inner_dia_m: float) -> float:
    """Скорость потока v = Q / A, где A = π·D²/4.

    Параметры:
      flow_m3h — объёмный расход, м³/ч
      inner_dia_m — внутренний диаметр трубы, м
    Возвращает скорость, м/с.
    """
    area = math.pi * inner_dia_m ** 2 / 4.0
    return (flow_m3h / 3600.0) / area


def calculate_reynolds(
    density: float,
    velocity: float,
    inner_dia_m: float,
    dynamic_viscosity_pas: float,
) -> float:
    """Число Рейнольдса Re = ρ·v·D / μ.

    Параметры:
      density — плотность, кг/м³
      velocity — скорость потока, м/с
      inner_dia_m — внутренний диаметр, м
      dynamic_viscosity_pas — динамическая вязкость, Па·с
    Возвращает число Рейнольдса (безразмерное).
    """
    return density * velocity * inner_dia_m / dynamic_viscosity_pas


# ============================================================
# ОСНОВНАЯ ЛОГИКА
# ============================================================

def analyze_compatibility(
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
) -> CompatibilityResult:
    """Полный анализ совместимости с перечнем ограничений.

    Единицы измерения:
      flow — м³/ч;  temp — °C;  pressure — бар;
      density — кг/м³;  viscosity — мПа·с;
      sound_speed — м/с;  conductivity — мкСм/см;
      pipe_outer_mm, pipe_wall_mm — мм.
    """

    # 1. Валидация входных параметров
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
            return _incompatible(
                f"Параметр «{name}» должен быть конечным числом"
            )

    if flow <= 0:
        return _incompatible("Расход должен быть больше 0")
    if temp < -273.15:
        return _incompatible("Температура ниже абсолютного нуля")
    if pressure < 0:
        return _incompatible("Давление не может быть отрицательным")
    if density <= 0:
        return _incompatible("Плотность должна быть больше 0")
    if viscosity <= 0:
        return _incompatible("Вязкость должна быть больше 0")
    if sound_speed < 0:
        return _incompatible("Скорость звука не может быть отрицательной")
    if conductivity < 0:
        return _incompatible("Проводимость не может быть отрицательной")
    if pipe_outer_mm < 0 or pipe_wall_mm < 0:
        return _incompatible("Размеры трубы не могут быть отрицательными")

    # 2. Проверка корректности данных каталога
    device_limits = {
        "минимальный расход": device.min_flow,
        "максимальный расход": device.max_flow,
        "минимальная температура": device.min_temp,
        "максимальная температура": device.max_temp,
        "максимальное давление": device.max_pressure,
    }
    for name, value in device_limits.items():
        if not _finite(value):
            return _limited(
                f"В каталоге не задан корректный параметр: {name}",
                unchecked=[name],
            )

    if device.min_flow < 0 or device.max_flow < device.min_flow:
        return _limited("Некорректный диапазон расхода в каталоге")
    if device.max_temp < device.min_temp:
        return _limited("Некорректный диапазон температуры в каталоге")
    if device.max_pressure < 0:
        return _limited("Некорректное максимальное давление в каталоге")

    # 3. Общие диапазоны — собираем ВСЕ нарушения сразу
    general_issues: list[str] = []
    if flow < device.min_flow or flow > device.max_flow:
        general_issues.append(
            f"расход {flow:g} м³/ч вне "
            f"[{device.min_flow:g}–{device.max_flow:g}]"
        )
    if temp < device.min_temp or temp > device.max_temp:
        general_issues.append(
            f"температура {temp:g} °C вне "
            f"[{device.min_temp:g}–{device.max_temp:g}]"
        )
    if pressure > device.max_pressure:
        general_issues.append(
            f"давление {pressure:g} бар > {device.max_pressure:g}"
        )
    if general_issues:
        return _incompatible(
            "Несовместим: " + "; ".join(general_issues),
            limitations=general_issues,
        )

    # 4. Тип-специфичные проверки
    if device.type not in _SUPPORTED_TYPES:
        return _limited(
            f"Тип прибора «{device.type or '—'}» "
            f"не поддерживается расчётным ядром",
            unchecked=["тип прибора"],
        )

    if device.type == "ultrasonic":
        return _check_ultrasonic(device, sound_speed)
    if device.type == "electromagnetic":
        return _check_electromagnetic(device, conductivity)
    if device.type == "vortex":
        return _check_vortex(
            device, flow, density, viscosity,
            pipe_outer_mm, pipe_wall_mm,
        )

    # coriolis — пока только общие диапазоны
    return _ok("Проверены общие диапазоны прибора")


# ============================================================
# СПЕЦИФИЧНЫЕ ПРОВЕРКИ
# ============================================================

def _check_ultrasonic(
    device: Device, sound_speed: float
) -> CompatibilityResult:
    lower = device.min_sound_speed
    upper = device.max_sound_speed

    # Обе границы отсутствуют → LIMITED (ТЗ п. 3.1.2)
    if lower is None and upper is None:
        return _limited(
            "В каталоге не заданы границы скорости звука",
            unchecked=["скорость звука"],
        )

    if lower is not None and not _finite(lower):
        return _limited("Некорректная нижняя граница скорости звука")
    if upper is not None and not _finite(upper):
        return _limited("Некорректная верхняя граница скорости звука")
    if lower is not None and upper is not None and lower > upper:
        return _limited(
            "Некорректный диапазон скорости звука в каталоге"
        )

    unchecked: list[str] = []
    if lower is None or upper is None:
        unchecked.append("скорость звука (в каталоге одна из границ)")

    if sound_speed <= 0:
        return _limited(
            "Не задана положительная скорость звука для проверки прибора",
            unchecked=unchecked + ["скорость звука"],
        )

    limitations: list[str] = []
    if lower is not None and sound_speed < lower:
        limitations.append(
            f"скорость звука {sound_speed:g} м/с < {lower:g} м/с"
        )
    if upper is not None and sound_speed > upper:
        limitations.append(
            f"скорость звука {sound_speed:g} м/с > {upper:g} м/с"
        )

    if limitations:
        return _limited(
            "; ".join(limitations),
            limitations=limitations,
            unchecked=unchecked,
        )
    if unchecked:
        return _limited(
            "Проверка скорости звука неполная: "
            "в каталоге отсутствует одна из границ",
            unchecked=unchecked,
        )
    return _ok("OK")


def _check_electromagnetic(
    device: Device, conductivity: float
) -> CompatibilityResult:
    minimum = device.min_conductivity

    # Порог не задан → LIMITED, а не OK (ТЗ п. 3.1.2)
    if minimum is None:
        return _limited(
            "В каталоге не задан порог проводимости",
            unchecked=["проводимость"],
        )

    if not _finite(minimum) or minimum < 0:
        return _limited("Некорректный порог проводимости в каталоге")

    if conductivity < minimum:
        return _limited(
            f"проводимость {conductivity:g} мкСм/см "
            f"< {minimum:g} мкСм/см",
            limitations=[
                f"проводимость ниже порога {minimum:g} мкСм/см"
            ],
        )
    return _ok("OK")


def _check_vortex(
    device: Device,
    flow: float,
    density: float,
    viscosity: float,
    pipe_outer_mm: float,
    pipe_wall_mm: float,
) -> CompatibilityResult:
    if pipe_outer_mm <= 0:
        return _limited(
            "Не задан наружный диаметр трубы — "
            "число Рейнольдса не рассчитано",
            unchecked=["число Рейнольдса"],
        )

    inner_mm = pipe_outer_mm - 2 * pipe_wall_mm
    if inner_mm <= 0:
        return _incompatible(
            "Толщина стенки должна быть меньше половины "
            "наружного диаметра трубы"
        )

    inner_m = inner_mm / 1000.0
    velocity = calculate_velocity(flow, inner_m)
    # Входная вязкость в мПа·с, для расчёта — Па·с
    dynamic_viscosity = viscosity / 1000.0
    reynolds = calculate_reynolds(density, velocity, inner_m, dynamic_viscosity)

    if not math.isfinite(reynolds):
        return _limited(
            "Не удалось корректно рассчитать число Рейнольдса",
            unchecked=["число Рейнольдса"],
        )

    min_re = device.min_reynolds
    if min_re is None:
        return _limited(
            "В каталоге не задан минимальный Re для этой модели",
            unchecked=["число Рейнольдса"],
        )
    if not _finite(min_re) or min_re <= 0:
        return _limited("В каталоге задан некорректный минимальный Re")

    if reynolds < min_re:
        return _limited(
            f"Re={reynolds:.0f} < {min_re:g}",
            limitations=[
                f"Re {reynolds:.0f} ниже минимума {min_re:g}"
            ],
        )
    return _ok(f"Re={reynolds:.0f}")


# ============================================================
# ОБЁРТКА ДЛЯ ОБРАТНОЙ СОВМЕСТИМОСТИ
# ============================================================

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
    """Совместимость в виде (статус, пояснение).

    Сохранено для обратной совместимости с UI и тестами.
    Для получения перечня ограничений используйте
    analyze_compatibility().
    """
    return analyze_compatibility(
        device=device,
        flow=flow,
        temp=temp,
        pressure=pressure,
        density=density,
        viscosity=viscosity,
        sound_speed=sound_speed,
        conductivity=conductivity,
        pipe_outer_mm=pipe_outer_mm,
        pipe_wall_mm=pipe_wall_mm,
    ).as_tuple()