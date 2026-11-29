"""
Наполнение справочников fluids и devices стартовыми данными.
Запуск: python -m sizing_app.data.seed

Это НЕ миграции схемы (они в migrations.py).
Скрипт идемпотентен: существующие записи обновляются,
новые — добавляются.
"""
from sizing_app.data.database import init_db
from sizing_app.data.repositories import FluidRepository, DeviceRepository
from sizing_app.core.models import Fluid, Device


# ────────────────────────────────────────────────────────────
# ЖИДКОСТИ
# conductivity в мкСм/см (типичные значения при 20 °C).
# 0 = органическая среда, для электромагнитных приборов не подходит.
# ────────────────────────────────────────────────────────────
FLUIDS_DB = {
    "Acetic acid":               {"density": 1.049, "viscosity": 1.22, "sound_speed": 1140, "conductivity": 600},
    "Acetone":                   {"density": 0.791, "viscosity": 0.40, "sound_speed": 1174, "conductivity": 0.01},
    "Acetylene tetrabromide":    {"density": 2.966, "viscosity": 1.0,  "sound_speed": 1027, "conductivity": 0},
    "Amyl acetate":              {"density": 0.876, "viscosity": 1.2,  "sound_speed": 1170, "conductivity": 0},
    "Amyl alcohol":              {"density": 0.816, "viscosity": 4.4,  "sound_speed": 1260, "conductivity": 0.5},
    "Aniline":                   {"density": 1.022, "viscosity": 3.63, "sound_speed": 1639, "conductivity": 2.4},
    "Benzene":                   {"density": 0.879, "viscosity": 0.65, "sound_speed": 1320, "conductivity": 0},
    "Benzyl alcohol":            {"density": 1.045, "viscosity": 5.0,  "sound_speed": 1540, "conductivity": 0.1},
    "Bromobenzene":              {"density": 1.495, "viscosity": 1.08, "sound_speed": 1170, "conductivity": 0},
    "Butyl acetate":             {"density": 0.882, "viscosity": 0.87, "sound_speed": 1210, "conductivity": 0},
    "Butyl alcohol":             {"density": 0.810, "viscosity": 2.95, "sound_speed": 1220, "conductivity": 0.6},
    "Butyl benzene":             {"density": 0.861, "viscosity": 1.0,  "sound_speed": 1250, "conductivity": 0},
    "Carbon tetrachloride":      {"density": 1.595, "viscosity": 0.607, "sound_speed": 920, "conductivity": 0},
    "Castor oil":                {"density": 0.969, "viscosity": 670,  "sound_speed": 1480, "conductivity": 0},
    "Chlorobenzene":             {"density": 1.106, "viscosity": 0.80, "sound_speed": 1280, "conductivity": 0},
    "Chloroform":                {"density": 1.489, "viscosity": 0.58, "sound_speed": 985,  "conductivity": 0},
    "Corn oil":                  {"density": 0.922, "viscosity": 46,   "sound_speed": 1460, "conductivity": 0},
    "Creosote":                  {"density": 1.070, "viscosity": 8.0,  "sound_speed": 1430, "conductivity": 0},
    "Cyclohexane":               {"density": 0.779, "viscosity": 1.14, "sound_speed": 1250, "conductivity": 0},
    "Decane":                    {"density": 0.730, "viscosity": 0.92, "sound_speed": 1240, "conductivity": 0},
    "Diesel fuel":               {"density": 0.830, "viscosity": 4.5,  "sound_speed": 1250, "conductivity": 0},
    "Diethyl ether":             {"density": 0.713, "viscosity": 0.31, "sound_speed": 985,  "conductivity": 0},
    "Ethanol":                   {"density": 0.789, "viscosity": 1.20, "sound_speed": 1160, "conductivity": 0.1},
    "Ethyl acetate":             {"density": 0.901, "viscosity": 0.49, "sound_speed": 1085, "conductivity": 0.01},
    "Ethyl benzene":             {"density": 0.867, "viscosity": 0.80, "sound_speed": 1338, "conductivity": 0},
    "Ethylene glycol":           {"density": 1.113, "viscosity": 17.2, "sound_speed": 1658, "conductivity": 1.0},
    "Formic acid":               {"density": 1.220, "viscosity": 1.88, "sound_speed": 1310, "conductivity": 5000},
    "Fuel oil":                  {"density": 0.920, "viscosity": 140,  "sound_speed": 1350, "conductivity": 0},
    "Gasoline":                  {"density": 0.803, "viscosity": 0.60, "sound_speed": 1250, "conductivity": 0},
    "Glycerol":                  {"density": 1.260, "viscosity": 950,  "sound_speed": 1920, "conductivity": 0.1},
    "Heptane":                   {"density": 0.684, "viscosity": 0.53, "sound_speed": 1131, "conductivity": 0},
    "Hexane":                    {"density": 0.659, "viscosity": 0.45, "sound_speed": 1080, "conductivity": 0},
    "Kerosene":                  {"density": 0.810, "viscosity": 1.90, "sound_speed": 1324, "conductivity": 0},
    "Mercury":                   {"density": 13.55, "viscosity": 1.55, "sound_speed": 1450, "conductivity": 100000},
    "Methanol":                  {"density": 0.791, "viscosity": 0.69, "sound_speed": 1120, "conductivity": 0.4},
    "Methyl ethyl ketone":       {"density": 0.805, "viscosity": 0.43, "sound_speed": 1210, "conductivity": 0.02},
    "Naphthalene":               {"density": 1.025, "viscosity": 0.81, "sound_speed": 1440, "conductivity": 0},
    "Nitric acid (conc.)":       {"density": 1.410, "viscosity": 0.89, "sound_speed": 1300, "conductivity": 50000},
    "Nitrobenzene":              {"density": 1.204, "viscosity": 1.51, "sound_speed": 1415, "conductivity": 0.01},
    "Octane":                    {"density": 0.703, "viscosity": 0.73, "sound_speed": 1172, "conductivity": 0},
    "Oil (SAE 20)":              {"density": 0.880, "viscosity": 190,  "sound_speed": 1400, "conductivity": 0},
    "Pentane":                   {"density": 0.626, "viscosity": 0.41, "sound_speed": 1020, "conductivity": 0},
    "Petrol":                    {"density": 0.740, "viscosity": 0.52, "sound_speed": 1200, "conductivity": 0},
    "Propane (liquid)":          {"density": 0.585, "viscosity": 0.15, "sound_speed": 1000, "conductivity": 0},
    "Propyl alcohol":            {"density": 0.804, "viscosity": 2.20, "sound_speed": 1220, "conductivity": 0.4},
    "Pyridine":                  {"density": 0.982, "viscosity": 0.99, "sound_speed": 1415, "conductivity": 1.0},
    "Sea water (3.5%)":          {"density": 1.025, "viscosity": 1.07, "sound_speed": 1531, "conductivity": 45000},
    "Sodium hydroxide 50%":      {"density": 1.530, "viscosity": 12.0, "sound_speed": 1850, "conductivity": 200000},
    "Sulfuric acid 98%":         {"density": 1.841, "viscosity": 25.0, "sound_speed": 1250, "conductivity": 10000},
    "Toluene":                   {"density": 0.867, "viscosity": 0.59, "sound_speed": 1328, "conductivity": 0},
    "Turpentine":                {"density": 0.870, "viscosity": 1.50, "sound_speed": 1255, "conductivity": 0},
    "Water (distilled)":         {"density": 0.998, "viscosity": 1.00, "sound_speed": 1490, "conductivity": 1.0},
    "Water (tap)":               {"density": 1.000, "viscosity": 1.00, "sound_speed": 1480, "conductivity": 500},
    "Xylene":                    {"density": 0.868, "viscosity": 0.75, "sound_speed": 1334, "conductivity": 0},
}


# ────────────────────────────────────────────────────────────
# ПРИБОРЫ
# manufacturer и datasheet_url — для карточки прибора (ТЗ п. 3.2).
# Ссылки ведут на официальные страницы KROHNE.
# ────────────────────────────────────────────────────────────
_KROHNE = "KROHNE"
_BASE = "https://krohne.com/en/products/"

DEVICES_DB = {
    "OPTISONIC 6300": {
        "type": "ultrasonic", "min_flow": 0.5, "max_flow": 2500,
        "min_temp": -40, "max_temp": 200, "max_pressure": 40,
        "min_sound_speed": 800, "max_sound_speed": 2000, "accuracy": 0.5,
        "description": "Clamp-on для жидкостей, до DN300",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "ultrasonic-flowmeters/optisonic-6300",
    },
    "OPTISONIC 6300 P": {
        "type": "ultrasonic", "min_flow": 0.2, "max_flow": 3000,
        "min_temp": -40, "max_temp": 200, "max_pressure": 40,
        "min_sound_speed": 800, "max_sound_speed": 2000, "accuracy": 0.5,
        "description": "Портативный, clamp-on",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "ultrasonic-flowmeters/optisonic-6300",
    },
    "OPTISONIC 3400": {
        "type": "ultrasonic", "min_flow": 1.0, "max_flow": 5000,
        "min_temp": -40, "max_temp": 150, "max_pressure": 25,
        "min_sound_speed": 800, "max_sound_speed": 2000, "accuracy": 1.0,
        "description": "Для больших диаметров до DN500",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "ultrasonic-flowmeters/optisonic-3400",
    },
    "OPTIFLUX 2100": {
        "type": "electromagnetic", "min_flow": 1.5, "max_flow": 6000,
        "min_temp": -20, "max_temp": 180, "max_pressure": 40,
        "min_conductivity": 5, "accuracy": 0.3,
        "description": "Фланцевый, до DN600",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "electromagnetic-flowmeters/optiflux-2100",
    },
    "OPTIFLUX 4300": {
        "type": "electromagnetic", "min_flow": 0.1, "max_flow": 15000,
        "min_temp": -40, "max_temp": 180, "max_pressure": 40,
        "min_conductivity": 5, "accuracy": 0.2,
        "description": "Высокоточный, до DN3000",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "electromagnetic-flowmeters/optiflux-4300",
    },
    "OPTISWIRL 4070": {
        "type": "vortex", "min_flow": 0.5, "max_flow": 800,
        "min_temp": -40, "max_temp": 250, "max_pressure": 40,
        "min_reynolds": 20000, "accuracy": 0.75,
        "description": "Жидкости/газы, фланцевый",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "vortex-flowmeters/optiswirl-4070",
    },
    "OPTISWIRL 4200": {
        "type": "vortex", "min_flow": 2.0, "max_flow": 2000,
        "min_temp": -200, "max_temp": 400, "max_pressure": 160,
        "min_reynolds": 20000, "accuracy": 0.65,
        "description": "Криогенные среды, пар",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "vortex-flowmeters/optiswirl-4200",
    },
    "OPTIMASS 1400": {
        "type": "coriolis", "min_flow": 0, "max_flow": 800,
        "min_temp": -40, "max_temp": 200, "max_pressure": 100,
        "accuracy": 0.1,
        "description": "Массовый расход, до DN150",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "coriolis-mass-flowmeters/optimass-1400",
    },
    "OPTIMASS 3000": {
        "type": "coriolis", "min_flow": 0, "max_flow": 50000,
        "min_temp": -50, "max_temp": 350, "max_pressure": 150,
        "accuracy": 0.05,
        "description": "Трубопроводы до DN300",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "coriolis-mass-flowmeters/optimass-3000",
    },
    "ALTOSONIC V12": {
        "type": "ultrasonic", "min_flow": 0.5, "max_flow": 12000,
        "min_temp": -40, "max_temp": 120, "max_pressure": 25,
        "min_sound_speed": 800, "max_sound_speed": 1800, "accuracy": 0.25,
        "description": "Ультразвуковой 12-лучевой",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "ultrasonic-flowmeters/altosonic-v12",
    },
    "TIDALFLUX 4300": {
        "type": "electromagnetic", "min_flow": 0.05, "max_flow": 800,
        "min_temp": -10, "max_temp": 80, "max_pressure": 10,
        "min_conductivity": 5, "accuracy": 0.5,
        "description": "Для открытых каналов",
        "manufacturer": _KROHNE, "datasheet_url": _BASE + "electromagnetic-flowmeters/tidalflux-4300",
    },
}


def seed():
    print("→ Инициализация БД…")
    init_db()

    fluid_repo = FluidRepository()
    device_repo = DeviceRepository()

    # ---- Жидкости ----
    print(f"→ Жидкостей в наборе: {len(FLUIDS_DB)}")
    fluids = [
        Fluid(
            name=name,
            density=data["density"],
            viscosity=data["viscosity"],
            sound_speed=data["sound_speed"],
            conductivity=data.get("conductivity", 0.0),
        )
        for name, data in FLUIDS_DB.items()
    ]
    inserted_f = fluid_repo.bulk_insert(fluids)
    print(f"  Добавлено новых: {inserted_f}, всего в БД: {fluid_repo.count()}")

    # ---- Приборы ----
    print(f"→ Приборов в наборе: {len(DEVICES_DB)}")
    devices = [
        Device(
            model=model,
            type=data["type"],
            min_flow=data.get("min_flow", 0.0),
            max_flow=data.get("max_flow", 0.0),
            min_temp=data.get("min_temp", -273.0),
            max_temp=data.get("max_temp", 1000.0),
            max_pressure=data.get("max_pressure", 0.0),
            min_sound_speed=data.get("min_sound_speed"),
            max_sound_speed=data.get("max_sound_speed"),
            min_conductivity=data.get("min_conductivity"),
            min_reynolds=data.get("min_reynolds"),
            accuracy=data.get("accuracy", 0.0),
            description=data.get("description", ""),
            manufacturer=data.get("manufacturer", ""),
            datasheet_url=data.get("datasheet_url", ""),
        )
        for model, data in DEVICES_DB.items()
    ]
    inserted_d = device_repo.bulk_insert(devices)
    print(f"  Добавлено новых: {inserted_d}, всего в БД: {device_repo.count()}")

    print("\n✓ Наполнение завершено.")


if __name__ == "__main__":
    seed()