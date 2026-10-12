"""Сервис импорта/экспорта CSV"""
import csv
from typing import List

from sizing_app.core.models import Fluid, Device


# ---------------- ЖИДКОСТИ ----------------
FLUID_FIELDS = ["name", "density", "viscosity", "sound_speed",
                "conductivity", "notes"]


def export_fluids_csv(path: str, fluids: List[Fluid]) -> int:
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FLUID_FIELDS)
        w.writeheader()
        for fl in fluids:
            w.writerow({
                "name": fl.name,
                "density": fl.density,
                "viscosity": fl.viscosity,
                "sound_speed": fl.sound_speed,
                "conductivity": fl.conductivity,
                "notes": fl.notes or "",
            })
    return len(fluids)


def import_fluids_csv(path: str, repo) -> int:
    inserted = 0
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = (row.get("name") or "").strip()
            if not name:
                continue
            try:
                fl = Fluid(
                    name=name,
                    density=_f(row.get("density")),
                    viscosity=_f(row.get("viscosity")),
                    sound_speed=_f(row.get("sound_speed")),
                    conductivity=_f(row.get("conductivity")),
                    notes=(row.get("notes") or "").strip(),
                )
                repo.add(fl)
                inserted += 1
            except Exception:
                continue
    return inserted


# ---------------- ПРИБОРЫ ----------------
DEVICE_FIELDS = [
    "model", "type", "min_flow", "max_flow",
    "min_temp", "max_temp", "max_pressure",
    "min_sound_speed", "max_sound_speed",
    "min_conductivity", "min_reynolds",
    "accuracy", "description", "manufacturer", "datasheet_url",
]


def export_devices_csv(path: str, devices: List[Device]) -> int:
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=DEVICE_FIELDS)
        w.writeheader()
        for d in devices:
            w.writerow({k: getattr(d, k, "") for k in DEVICE_FIELDS})
    return len(devices)


def import_devices_csv(path: str, repo) -> int:
    inserted = 0
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            model = (row.get("model") or "").strip()
            if not model:
                continue
            try:
                d = Device(
                    model=model,
                    type=(row.get("type") or "ultrasonic").strip(),
                    min_flow=_f(row.get("min_flow")),
                    max_flow=_f(row.get("max_flow")),
                    min_temp=_f(row.get("min_temp"), -273.0),
                    max_temp=_f(row.get("max_temp"), 1000.0),
                    max_pressure=_f(row.get("max_pressure")),
                    min_sound_speed=_fn(row.get("min_sound_speed")),
                    max_sound_speed=_fn(row.get("max_sound_speed")),
                    min_conductivity=_fn(row.get("min_conductivity")),
                    min_reynolds=_fn(row.get("min_reynolds")),
                    accuracy=_f(row.get("accuracy")),
                    description=(row.get("description") or "").strip(),
                    manufacturer=(row.get("manufacturer") or "").strip(),
                    datasheet_url=(row.get("datasheet_url") or "").strip(),
                )
                repo.add(d)
                inserted += 1
            except Exception:
                continue
    return inserted


# ---------------- ВСПОМОГАТЕЛЬНОЕ ----------------
def _f(value, default=0.0):
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return default


def _fn(value):
    """Вернуть float или None"""
    if value is None or str(value).strip() == "":
        return None
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None