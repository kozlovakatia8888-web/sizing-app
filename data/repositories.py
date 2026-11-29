import json
import sqlite3
from typing import List, Optional

from sizing_app.data.database import get_connection
from sizing_app.core.models import Fluid, Device, Project, SizingResult


# ============================================================
# ЖИДКОСТИ
# ============================================================
class FluidRepository:
    def __init__(self):
        self.conn = get_connection()

    def _row_to_fluid(self, row: sqlite3.Row) -> Fluid:
        return Fluid(
            id=row["id"],
            name=row["name"],
            density=row["density"],
            viscosity=row["viscosity"],
            sound_speed=row["sound_speed"],
            conductivity=row["conductivity"],
            notes=row["notes"] or "",
        )

    def get_all(self) -> List[Fluid]:
        rows = self.conn.execute(
            "SELECT * FROM fluids ORDER BY name"
        ).fetchall()
        return [self._row_to_fluid(r) for r in rows]

    def search(self, query: str) -> List[Fluid]:
        """Поиск по названию (регистронезависимый, частичный)."""
        q = f"%{(query or '').strip()}%"
        rows = self.conn.execute(
            "SELECT * FROM fluids WHERE name LIKE ? COLLATE NOCASE "
            "ORDER BY name",
            (q,),
        ).fetchall()
        return [self._row_to_fluid(r) for r in rows]

    def get_by_name(self, name: str) -> Optional[Fluid]:
        row = self.conn.execute(
            "SELECT * FROM fluids WHERE name = ?", (name,)
        ).fetchone()
        return self._row_to_fluid(row) if row else None

    def get_by_id(self, fluid_id: int) -> Optional[Fluid]:
        row = self.conn.execute(
            "SELECT * FROM fluids WHERE id = ?", (fluid_id,)
        ).fetchone()
        return self._row_to_fluid(row) if row else None

    def add(self, fluid: Fluid) -> int:
        """Строгая вставка. При дубликате по name — IntegrityError."""
        with self.conn:
            cur = self.conn.execute(
                """INSERT INTO fluids
                   (name, density, viscosity, sound_speed, conductivity, notes)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (fluid.name, fluid.density, fluid.viscosity,
                 fluid.sound_speed, fluid.conductivity, fluid.notes)
            )
            return cur.lastrowid

    def upsert(self, fluid: Fluid) -> int:
        """Вставка или обновление по name. Возвращает id записи."""
        with self.conn:
            self.conn.execute(
                """INSERT INTO fluids
                   (name, density, viscosity, sound_speed, conductivity, notes)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(name) DO UPDATE SET
                       density      = excluded.density,
                       viscosity    = excluded.viscosity,
                       sound_speed  = excluded.sound_speed,
                       conductivity = excluded.conductivity,
                       notes        = excluded.notes""",
                (fluid.name, fluid.density, fluid.viscosity,
                 fluid.sound_speed, fluid.conductivity, fluid.notes)
            )
            row = self.conn.execute(
                "SELECT id FROM fluids WHERE name = ?", (fluid.name,)
            ).fetchone()
            return int(row["id"])

    def update(self, fluid: Fluid) -> None:
        if fluid.id is None:
            raise ValueError("Нельзя обновить жидкость без id")
        with self.conn:
            self.conn.execute(
                """UPDATE fluids SET name=?, density=?, viscosity=?,
                   sound_speed=?, conductivity=?, notes=? WHERE id=?""",
                (fluid.name, fluid.density, fluid.viscosity,
                 fluid.sound_speed, fluid.conductivity, fluid.notes, fluid.id)
            )

    def delete(self, fluid_id: int) -> None:
        with self.conn:
            self.conn.execute(
                "DELETE FROM fluids WHERE id = ?", (fluid_id,)
            )

    def count(self) -> int:
        return self.conn.execute(
            "SELECT COUNT(*) FROM fluids"
        ).fetchone()[0]

    def bulk_insert(self, fluids: List[Fluid]) -> int:
        """Идемпотентный upsert по name.

        Возвращает число записей, реально затронутых
        (вставленных или обновлённых).
        """
        inserted = 0
        for f in fluids:
            try:
                self.upsert(f)
                inserted += 1
            except sqlite3.DatabaseError:
                pass
        return inserted


# ============================================================
# УСТРОЙСТВА
# ============================================================
class DeviceRepository:
    def __init__(self):
        self.conn = get_connection()

    def _row_to_device(self, row: sqlite3.Row) -> Device:
        return Device(
            id=row["id"],
            model=row["model"],
            type=row["type"],
            min_flow=row["min_flow"],
            max_flow=row["max_flow"],
            min_temp=row["min_temp"],
            max_temp=row["max_temp"],
            max_pressure=row["max_pressure"],
            min_sound_speed=row["min_sound_speed"],
            max_sound_speed=row["max_sound_speed"],
            min_conductivity=row["min_conductivity"],
            min_reynolds=row["min_reynolds"],
            accuracy=row["accuracy"],
            description=row["description"] or "",
            manufacturer=row["manufacturer"] or "",
            datasheet_url=row["datasheet_url"] or "",
        )

    def get_all(self) -> List[Device]:
        rows = self.conn.execute(
            "SELECT * FROM devices ORDER BY model"
        ).fetchall()
        return [self._row_to_device(r) for r in rows]

    def search(
        self,
        query: str = "",
        device_type: str = "",
        sort_by: str = "model",
    ) -> List[Device]:
        """Поиск и фильтрация каталога.

        sort_by: 'model' | 'type' | 'accuracy' (по возрастанию точности,
        т.е. лучшие первыми).
        """
        allowed_sorts = {
            "model": "model ASC",
            "type": "type ASC, model ASC",
            "accuracy": "accuracy ASC, model ASC",
        }
        order = allowed_sorts.get(sort_by, "model ASC")

        clauses = []
        params: list = []
        if (query or "").strip():
            clauses.append(
                "(model LIKE ? COLLATE NOCASE "
                " OR manufacturer LIKE ? COLLATE NOCASE)"
            )
            q = f"%{query.strip()}%"
            params.extend([q, q])
        if device_type:
            clauses.append("type = ?")
            params.append(device_type)

        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self.conn.execute(
            f"SELECT * FROM devices {where} ORDER BY {order}",
            tuple(params),
        ).fetchall()
        return [self._row_to_device(r) for r in rows]

    def get_by_type(self, device_type: str) -> List[Device]:
        rows = self.conn.execute(
            "SELECT * FROM devices WHERE type = ? ORDER BY model",
            (device_type,),
        ).fetchall()
        return [self._row_to_device(r) for r in rows]

    def get_by_model(self, model: str) -> Optional[Device]:
        row = self.conn.execute(
            "SELECT * FROM devices WHERE model = ?", (model,)
        ).fetchone()
        return self._row_to_device(row) if row else None

    def get_by_id(self, device_id: int) -> Optional[Device]:
        row = self.conn.execute(
            "SELECT * FROM devices WHERE id = ?", (device_id,)
        ).fetchone()
        return self._row_to_device(row) if row else None

    def add(self, d: Device) -> int:
        with self.conn:
            cur = self.conn.execute(
                """INSERT INTO devices
                   (model, type, min_flow, max_flow, min_temp, max_temp,
                    max_pressure, min_sound_speed, max_sound_speed,
                    min_conductivity, min_reynolds, accuracy, description,
                    manufacturer, datasheet_url)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (d.model, d.type, d.min_flow, d.max_flow, d.min_temp,
                 d.max_temp, d.max_pressure, d.min_sound_speed,
                 d.max_sound_speed, d.min_conductivity, d.min_reynolds,
                 d.accuracy, d.description, d.manufacturer, d.datasheet_url)
            )
            return cur.lastrowid

    def upsert(self, d: Device) -> int:
        """Вставка или обновление по model."""
        with self.conn:
            self.conn.execute(
                """INSERT INTO devices
                   (model, type, min_flow, max_flow, min_temp, max_temp,
                    max_pressure, min_sound_speed, max_sound_speed,
                    min_conductivity, min_reynolds, accuracy, description,
                    manufacturer, datasheet_url)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(model) DO UPDATE SET
                       type             = excluded.type,
                       min_flow         = excluded.min_flow,
                       max_flow         = excluded.max_flow,
                       min_temp         = excluded.min_temp,
                       max_temp         = excluded.max_temp,
                       max_pressure     = excluded.max_pressure,
                       min_sound_speed  = excluded.min_sound_speed,
                       max_sound_speed  = excluded.max_sound_speed,
                       min_conductivity = excluded.min_conductivity,
                       min_reynolds     = excluded.min_reynolds,
                       accuracy         = excluded.accuracy,
                       description      = excluded.description,
                       manufacturer     = excluded.manufacturer,
                       datasheet_url    = excluded.datasheet_url""",
                (d.model, d.type, d.min_flow, d.max_flow, d.min_temp,
                 d.max_temp, d.max_pressure, d.min_sound_speed,
                 d.max_sound_speed, d.min_conductivity, d.min_reynolds,
                 d.accuracy, d.description, d.manufacturer, d.datasheet_url)
            )
            row = self.conn.execute(
                "SELECT id FROM devices WHERE model = ?", (d.model,)
            ).fetchone()
            return int(row["id"])

    def update(self, d: Device) -> None:
        if d.id is None:
            raise ValueError("Нельзя обновить прибор без id")
        with self.conn:
            self.conn.execute(
                """UPDATE devices SET model=?, type=?, min_flow=?, max_flow=?,
                   min_temp=?, max_temp=?, max_pressure=?, min_sound_speed=?,
                   max_sound_speed=?, min_conductivity=?, min_reynolds=?,
                   accuracy=?, description=?, manufacturer=?, datasheet_url=?
                   WHERE id=?""",
                (d.model, d.type, d.min_flow, d.max_flow, d.min_temp,
                 d.max_temp, d.max_pressure, d.min_sound_speed,
                 d.max_sound_speed, d.min_conductivity, d.min_reynolds,
                 d.accuracy, d.description, d.manufacturer,
                 d.datasheet_url, d.id)
            )

    def delete(self, device_id: int) -> None:
        with self.conn:
            self.conn.execute(
                "DELETE FROM devices WHERE id = ?", (device_id,)
            )

    def count(self) -> int:
        return self.conn.execute(
            "SELECT COUNT(*) FROM devices"
        ).fetchone()[0]

    def bulk_insert(self, devices: List[Device]) -> int:
        """Идемпотентный upsert по model.

        Возвращает число записей, реально затронутых
        (вставленных или обновлённых).
        """
        inserted = 0
        for d in devices:
            try:
                self.upsert(d)
                inserted += 1
            except sqlite3.DatabaseError:
                pass
        return inserted


# ============================================================
# ПРОЕКТЫ
# ============================================================
class ProjectRepository:
    def __init__(self):
        self.conn = get_connection()

    def _row_to_project(self, row: sqlite3.Row) -> Project:
        project = Project(
            id=row["id"],
            name=row["name"] or "",
            customer=row["customer"] or "",
            created_at=row["created_at"] or "",
            data=json.loads(row["data_json"]) if row["data_json"] else {},
        )
        # updated_at может отсутствовать в старых моделях/схемах.
        try:
            project.updated_at = (
                row["updated_at"] or project.created_at
            )
        except (IndexError, AttributeError, TypeError):
            pass
        return project

    def get_all(self) -> List[Project]:
        rows = self.conn.execute(
            "SELECT * FROM projects "
            "ORDER BY COALESCE(updated_at, created_at) DESC"
        ).fetchall()
        return [self._row_to_project(r) for r in rows]

    def search(self, query: str) -> List[Project]:
        """Поиск по названию проекта и клиенту."""
        q = f"%{(query or '').strip()}%"
        rows = self.conn.execute(
            "SELECT * FROM projects "
            "WHERE name LIKE ? COLLATE NOCASE "
            "   OR customer LIKE ? COLLATE NOCASE "
            "ORDER BY COALESCE(updated_at, created_at) DESC",
            (q, q),
        ).fetchall()
        return [self._row_to_project(r) for r in rows]

    def get_by_id(self, project_id: int) -> Optional[Project]:
        row = self.conn.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        return self._row_to_project(row) if row else None

    def save(self, project: Project) -> int:
        """Вставка или обновление.

        При UPDATE:
        • created_at НЕ перезаписывается (дата создания иммутабельна);
        • updated_at ставится в текущее время;
        • если записи с таким id нет — делается INSERT
            (защита от «тихого» UPDATE в пустоту).
        """
        from datetime import datetime
        data_json = json.dumps(project.data, ensure_ascii=False)
        now = datetime.now().isoformat(timespec="seconds")

        if project.id is None:
            with self.conn:
                cur = self.conn.execute(
                    """INSERT INTO projects
                    (name, customer, created_at, updated_at, data_json)
                    VALUES (?, ?, ?, ?, ?)""",
                    (project.name, project.customer,
                    project.created_at or now, now, data_json)
                )
                project.id = cur.lastrowid
                project.updated_at = now
                return project.id

        with self.conn:
            cur = self.conn.execute(
                """UPDATE projects
                SET name=?, customer=?, updated_at=?, data_json=?
                WHERE id=?""",
                (project.name, project.customer, now, data_json, project.id)
            )
            if cur.rowcount == 0:
                # Запись исчезла (например, БД пересоздали) — вставляем заново.
                cur = self.conn.execute(
                    """INSERT INTO projects
                    (name, customer, created_at, updated_at, data_json)
                    VALUES (?, ?, ?, ?, ?)""",
                    (project.name, project.customer,
                    project.created_at or now, now, data_json)
                )
                project.id = cur.lastrowid
            project.updated_at = now
            return project.id

    def delete(self, project_id: int) -> None:
        """Удаляет проект и связанные результаты в одной транзакции."""
        with self.conn:
            self.conn.execute(
                "DELETE FROM sizing_results WHERE project_id = ?",
                (project_id,)
            )
            self.conn.execute(
                "DELETE FROM projects WHERE id = ?", (project_id,)
            )

    def count(self) -> int:
        return self.conn.execute(
            "SELECT COUNT(*) FROM projects"
        ).fetchone()[0]


# ============================================================
# РЕЗУЛЬТАТЫ
# ============================================================
class ResultRepository:
    def __init__(self):
        self.conn = get_connection()

    def save_batch(
        self, project_id: int, results: List[SizingResult]
    ) -> None:
        """Перезаписывает все результаты для проекта (транзакционно)."""
        with self.conn:
            self.conn.execute(
                "DELETE FROM sizing_results WHERE project_id = ?",
                (project_id,)
            )
            self.conn.executemany(
                """INSERT INTO sizing_results
                   (project_id, device_id, device_model, device_type,
                    status, message, flow, temp, pressure)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                [
                    (
                        project_id, r.device_id, r.device_model,
                        r.device_type, r.status, r.message,
                        r.flow, r.temp, r.pressure,
                    )
                    for r in results
                ],
            )

    def get_by_project(self, project_id: int) -> List[dict]:
        rows = self.conn.execute(
            "SELECT * FROM sizing_results WHERE project_id = ?",
            (project_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def clear_all(self) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM sizing_results")