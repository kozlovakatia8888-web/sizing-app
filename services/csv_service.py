"""Сервис импорта/экспорта CSV (ТЗ п. 3.7)."""
import csv
from dataclasses import dataclass, field
from typing import List

from sizing_app.core.models import Fluid, Device


# ============================================================
# ОТЧЁТ ОБ ИМПОРТЕ
# ============================================================

@dataclass
class ImportRowError:
    row: int
    field: str
    reason: str
    value: str = ""

    def __str__(self) -> str:
        v = f" (значение: {self.value!r})" if self.value else ""
        return f"Строка {self.row}: {self.field} — {self.reason}{v}"


@dataclass
class ImportReport:
    kind: str                                # "fluids" | "devices"
    total: int = 0
    inserted: int = 0
    updated: int = 0
    skipped: int = 0
    errors: List[ImportRowError] = field(default_factory=list)
    missing_columns: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors and not self.missing_columns

    def summary(self) -> str:
        parts = [
            f"Всего строк: {self.total}",
            f"добавлено: {self.inserted}",
            f"обновлено: {self.updated}",
            f"пропущено: {self.skipped}",
        ]
        if self.errors:
            parts.append(f"ошибок: {len(self.errors)}")
        if self.missing_columns:
            parts.append("нет колонок: " + ", ".join(self.missing_columns))
        return " | ".join(parts)

    def text(self, max_errors: int = 20) -> str:
        """Готовый к показу в messagebox текст."""
        lines = [self.summary()]
        if self.errors:
            lines.append("")
            lines.append("Ошибки:")
            for err in self.errors[:max_errors]:
                lines.append(f"  • {err}")
            if len(self.errors) > max_errors:
                lines.append(
                    f"  … и ещё {len(self.errors) - max_errors}"
                )
        return "\n".join(lines)


# ============================================================
# ЖИДКОСТИ
# ============================================================

FLUID_FIELDS = [
    "name", "density", "viscosity", "sound_speed",
    "conductivity", "notes",
]
FLUID_REQUIRED = ("name", "density", "viscosity")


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


def import_fluids_csv(path: str, repo) -> ImportReport:
    """Импортирует жидкости с полным отчётом.

    • Проверяет наличие обязательных колонок.
    • Для каждой строки валидирует поля.
    • Существующие (по name) — обновляет через repo.upsert.
    • Ошибочные строки не пропускает молча, а попадают в report.errors.
    """
    report = ImportReport(kind="fluids")

    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        report.missing_columns = [
            c for c in FLUID_REQUIRED if c not in header
        ]
        if report.missing_columns:
            return report

        for line_no, row in enumerate(reader, start=2):
            report.total += 1
            name = (row.get("name") or "").strip()
            if not name:
                report.skipped += 1
                report.errors.append(
                    ImportRowError(line_no, "name", "пустое название")
                )
                continue

            try:
                density = _parse_float(
                    row.get("density"), line_no, "density", report,
                    required=True,
                )
                viscosity = _parse_float(
                    row.get("viscosity"), line_no, "viscosity", report,
                    required=True,
                )
                if density is None or viscosity is None:
                    report.skipped += 1
                    continue
                if density <= 0:
                    report.skipped += 1
                    report.errors.append(
                        ImportRowError(
                            line_no, "density",
                            "должна быть > 0", str(density),
                        )
                    )
                    continue
                if viscosity <= 0:
                    report.skipped += 1
                    report.errors.append(
                        ImportRowError(
                            line_no, "viscosity",
                            "должна быть > 0", str(viscosity),
                        )
                    )
                    continue

                sound_speed = _parse_float(
                    row.get("sound_speed"), line_no, "sound_speed",
                    report, required=False, default=0.0,
                )
                conductivity = _parse_float(
                    row.get("conductivity"), line_no, "conductivity",
                    report, required=False, default=0.0,
                )

                fl = Fluid(
                    name=name,
                    density=density,
                    viscosity=viscosity,
                    sound_speed=sound_speed or 0.0,
                    conductivity=conductivity or 0.0,
                    notes=(row.get("notes") or "").strip(),
                )

                existing = repo.get_by_name(name)
                repo.upsert(fl)
                if existing:
                    report.updated += 1
                else:
                    report.inserted += 1

            except Exception as e:
                report.skipped += 1
                report.errors.append(
                    ImportRowError(line_no, "—", f"исключение: {e}")
                )

    return report


# ============================================================
# ПРИБОРЫ
# ============================================================

DEVICE_FIELDS = [
    "model", "type", "min_flow", "max_flow",
    "min_temp", "max_temp", "max_pressure",
    "min_sound_speed", "max_sound_speed",
    "min_conductivity", "min_reynolds",
    "accuracy", "description", "manufacturer", "datasheet_url",
]
DEVICE_REQUIRED_COLUMNS = ("model", "type", "min_flow", "max_flow")
DEVICE_VALID_TYPES = {"ultrasonic", "electromagnetic", "vortex", "coriolis"}


def export_devices_csv(path: str, devices: List[Device]) -> int:
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=DEVICE_FIELDS)
        w.writeheader()
        for d in devices:
            w.writerow({
                k: ("" if getattr(d, k, None) is None
                    else getattr(d, k, ""))
                for k in DEVICE_FIELDS
            })
    return len(devices)


def import_devices_csv(path: str, repo) -> ImportReport:
    report = ImportReport(kind="devices")

    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        report.missing_columns = [
            c for c in DEVICE_REQUIRED_COLUMNS if c not in header
        ]
        if report.missing_columns:
            return report

        for line_no, row in enumerate(reader, start=2):
            report.total += 1
            model = (row.get("model") or "").strip()
            if not model:
                report.skipped += 1
                report.errors.append(
                    ImportRowError(line_no, "model", "пустая модель")
                )
                continue

            dtype = (row.get("type") or "").strip().lower()
            if dtype not in DEVICE_VALID_TYPES:
                report.skipped += 1
                report.errors.append(
                    ImportRowError(
                        line_no, "type",
                        "ожидается ultrasonic/electromagnetic/"
                        "vortex/coriolis",
                        dtype,
                    )
                )
                continue

            try:
                min_flow = _parse_float(
                    row.get("min_flow"), line_no, "min_flow",
                    report, required=True,
                )
                max_flow = _parse_float(
                    row.get("max_flow"), line_no, "max_flow",
                    report, required=True,
                )
                if min_flow is None or max_flow is None:
                    report.skipped += 1
                    continue
                if min_flow < 0 or max_flow < min_flow:
                    report.skipped += 1
                    report.errors.append(
                        ImportRowError(
                            line_no, "min_flow/max_flow",
                            "некорректный диапазон расхода",
                            f"{min_flow}..{max_flow}",
                        )
                    )
                    continue

                min_temp = _parse_float(
                    row.get("min_temp"), line_no, "min_temp",
                    report, required=False, default=-273.0,
                )
                max_temp = _parse_float(
                    row.get("max_temp"), line_no, "max_temp",
                    report, required=False, default=1000.0,
                )
                if (
                    min_temp is not None and max_temp is not None
                    and max_temp < min_temp
                ):
                    report.skipped += 1
                    report.errors.append(
                        ImportRowError(
                            line_no, "min_temp/max_temp",
                            "некорректный диапазон температуры",
                        )
                    )
                    continue

                max_pressure = _parse_float(
                    row.get("max_pressure"), line_no, "max_pressure",
                    report, required=False, default=0.0,
                )

                d = Device(
                    model=model,
                    type=dtype,
                    min_flow=min_flow,
                    max_flow=max_flow,
                    min_temp=min_temp if min_temp is not None else -273.0,
                    max_temp=max_temp if max_temp is not None else 1000.0,
                    max_pressure=max_pressure or 0.0,
                    min_sound_speed=_parse_optional(
                        row.get("min_sound_speed"), line_no,
                        "min_sound_speed", report,
                    ),
                    max_sound_speed=_parse_optional(
                        row.get("max_sound_speed"), line_no,
                        "max_sound_speed", report,
                    ),
                    min_conductivity=_parse_optional(
                        row.get("min_conductivity"), line_no,
                        "min_conductivity", report,
                    ),
                    min_reynolds=_parse_optional(
                        row.get("min_reynolds"), line_no,
                        "min_reynolds", report,
                    ),
                    accuracy=_parse_float(
                        row.get("accuracy"), line_no, "accuracy",
                        report, required=False, default=0.0,
                    ) or 0.0,
                    description=(row.get("description") or "").strip(),
                    manufacturer=(row.get("manufacturer") or "").strip(),
                    datasheet_url=(row.get("datasheet_url") or "").strip(),
                )

                existing = repo.get_by_model(model)
                repo.upsert(d)
                if existing:
                    report.updated += 1
                else:
                    report.inserted += 1

            except Exception as e:
                report.skipped += 1
                report.errors.append(
                    ImportRowError(line_no, "—", f"исключение: {e}")
                )

    return report


# ============================================================
# ВСПОМОГАТЕЛЬНОЕ
# ============================================================

def _normalize(value) -> str:
    return "" if value is None else str(value).strip()


def _parse_float(
    value, line_no: int, field_name: str, report: ImportReport,
    required: bool = False, default: float = 0.0,
):
    """Разбирает число. Возвращает None при ошибке."""
    s = _normalize(value).replace(",", ".")
    if not s:
        if required:
            report.errors.append(
                ImportRowError(line_no, field_name, "обязательное поле пустое")
            )
            return None
        return default
    try:
        return float(s)
    except ValueError:
        report.errors.append(
            ImportRowError(
                line_no, field_name, "не является числом", s,
            )
        )
        return None


def _parse_optional(
    value, line_no: int, field_name: str, report: ImportReport,
):
    """Возвращает float, None (пусто) или None+ошибка (не число)."""
    s = _normalize(value).replace(",", ".")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        report.errors.append(
            ImportRowError(
                line_no, field_name,
                "не является числом (пустая ячейка допустима, "
                "текст — нет)",
                s,
            )
        )
        return None