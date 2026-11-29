"""Единицы измерения и преобразования (ТЗ п. 3.3).

Конвенции:
  • БД fluids — density: г/см³ (1.0 = 1000 кг/м³), viscosity: мПа·с.
  • UI (страница «Жидкость») — density: кг/м³, viscosity: мПа·с.
  • Расчётное ядро (sizing.py) — density: кг/м³, viscosity: мПа·с.

Преобразования выполняются ТОЛЬКО через функции этого модуля —
чтобы не забыть про ×1000 в новом коде.
"""

# --- Плотность ---
DENSITY_DB_UNIT = "г/см³"
DENSITY_SI_UNIT = "кг/м³"


def density_db_to_si(value: float) -> float:
    """г/см³ → кг/м³ (×1000)."""
    return float(value) * 1000.0


def density_si_to_db(value: float) -> float:
    """кг/м³ → г/см³ (÷1000)."""
    return float(value) / 1000.0


# --- Вязкость ---
VISCOSITY_DB_UNIT = "мПа·с"
VISCOSITY_SI_UNIT = "Па·с"


def viscosity_db_to_si(value: float) -> float:
    """мПа·с → Па·с (÷1000)."""
    return float(value) / 1000.0


def viscosity_si_to_db(value: float) -> float:
    """Па·с → мПа·с (×1000)."""
    return float(value) * 1000.0


# --- Давление ---
PRESSURE_DB_UNIT = "бар"


def bar_to_pa(value: float) -> float:
    """1 бар = 100 000 Па."""
    return float(value) * 100_000.0