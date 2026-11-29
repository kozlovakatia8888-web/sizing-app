import atexit
import os
import sqlite3
import threading
from typing import Optional

from sizing_app import config


# Отдельное соединение на каждый поток — безопасно при работе ИИ/почты
# в фоновых потоках (ТЗ п. 7.9) без check_same_thread=False.
_local = threading.local()

SCHEMA_VERSION = 1


SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS fluids (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    density REAL NOT NULL DEFAULT 0,
    viscosity REAL NOT NULL DEFAULT 0,
    sound_speed REAL NOT NULL DEFAULT 0,
    conductivity REAL NOT NULL DEFAULT 0,
    notes TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model TEXT UNIQUE NOT NULL,
    type TEXT NOT NULL,
    min_flow REAL DEFAULT 0,
    max_flow REAL DEFAULT 0,
    min_temp REAL DEFAULT -273,
    max_temp REAL DEFAULT 1000,
    max_pressure REAL DEFAULT 0,
    min_sound_speed REAL,
    max_sound_speed REAL,
    min_conductivity REAL,
    min_reynolds REAL,
    accuracy REAL DEFAULT 0,
    description TEXT DEFAULT '',
    manufacturer TEXT DEFAULT '',
    datasheet_url TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    customer TEXT,
    created_at TEXT,
    updated_at TEXT,
    data_json TEXT
);

CREATE TABLE IF NOT EXISTS sizing_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    device_id INTEGER,
    device_model TEXT,
    device_type TEXT,
    status TEXT,
    message TEXT,
    flow REAL,
    temp REAL,
    pressure REAL,
    FOREIGN KEY(project_id) REFERENCES projects(id),
    FOREIGN KEY(device_id) REFERENCES devices(id)
);

CREATE INDEX IF NOT EXISTS idx_devices_type ON devices(type);
CREATE INDEX IF NOT EXISTS idx_devices_model ON devices(model);
CREATE INDEX IF NOT EXISTS idx_fluids_name ON fluids(name);
CREATE INDEX IF NOT EXISTS idx_projects_name ON projects(name);
CREATE INDEX IF NOT EXISTS idx_results_project ON sizing_results(project_id);

CREATE TABLE IF NOT EXISTS knowledge_articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT DEFAULT 'Общее',
    keywords TEXT DEFAULT '',
    content TEXT NOT NULL,
    source TEXT DEFAULT '',
    priority INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_kb_category ON knowledge_articles(category);
CREATE INDEX IF NOT EXISTS idx_kb_title ON knowledge_articles(title);
"""


# FTS5 создаётся отдельно: если сборка SQLite её не поддерживает,
# приложение продолжает работать без полнотекстового поиска.
FTS_SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5(
    title, content, keywords,
    content='knowledge_articles', content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);

CREATE TRIGGER IF NOT EXISTS kb_ai AFTER INSERT ON knowledge_articles BEGIN
    INSERT INTO knowledge_fts(rowid, title, content, keywords)
    VALUES (new.id, new.title, new.content, new.keywords);
END;

CREATE TRIGGER IF NOT EXISTS kb_ad AFTER DELETE ON knowledge_articles BEGIN
    INSERT INTO knowledge_fts(knowledge_fts, rowid, title, content, keywords)
    VALUES ('delete', old.id, old.title, old.content, old.keywords);
END;

CREATE TRIGGER IF NOT EXISTS kb_au AFTER UPDATE ON knowledge_articles BEGIN
    INSERT INTO knowledge_fts(knowledge_fts, rowid, title, content, keywords)
    VALUES ('delete', old.id, old.title, old.content, old.keywords);
    INSERT INTO knowledge_fts(rowid, title, content, keywords)
    VALUES (new.id, new.title, new.content, new.keywords);
END;
"""


_fts_available: Optional[bool] = None


def _db_path() -> str:
    db_path = config.get("database", "path", "sizing.db")
    if not os.path.isabs(db_path):
        db_path = os.path.join(os.path.dirname(__file__), "..", db_path)
        db_path = os.path.abspath(db_path)
    return db_path


def get_connection() -> sqlite3.Connection:
    """Соединение для текущего потока."""
    conn = getattr(_local, "conn", None)
    if conn is None:
        conn = sqlite3.connect(_db_path())
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        # WAL позволяет читать БД во время записи (ИИ/почта в фоне).
        try:
            conn.execute("PRAGMA journal_mode = WAL")
        except sqlite3.DatabaseError:
            # Например, БД лежит на сетевом диске.
            pass
        _local.conn = conn
    return conn


def _current_version(conn: sqlite3.Connection) -> int:
    try:
        row = conn.execute(
            "SELECT MAX(version) AS v FROM schema_version"
        ).fetchone()
        return int(row["v"]) if row and row["v"] is not None else 0
    except sqlite3.OperationalError:
        return 0


def _ensure_column(
    conn: sqlite3.Connection,
    table: str,
    column: str,
    definition: str,
) -> None:
    """Добавляет колонку, если её ещё нет (простая миграция)."""
    cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db() -> None:
    """Создаёт/обновляет схему. Безопасно для существующих БД."""
    global _fts_available

    conn = get_connection()
    conn.executescript(SCHEMA)

    # --- простые миграции колонок для старых БД ---
    _ensure_column(conn, "projects", "updated_at", "TEXT")

    # --- версия схемы ---
    cur = _current_version(conn)
    if cur == 0:
        conn.execute(
            "INSERT INTO schema_version(version) VALUES (?)",
            (SCHEMA_VERSION,),
        )
    elif cur < SCHEMA_VERSION:
        # Здесь будут миграции v1→v2, v2→v3 и т.д.
        conn.execute(
            "INSERT INTO schema_version(version) VALUES (?)",
            (SCHEMA_VERSION,),
        )

    # --- FTS5 (опционально) ---
    if _fts_available is None:
        try:
            conn.executescript(FTS_SCHEMA)
            _fts_available = True
        except sqlite3.OperationalError:
            _fts_available = False
    elif _fts_available:
        conn.executescript(FTS_SCHEMA)

    conn.commit()


def fts_available() -> bool:
    """True, если FTS5 доступен в этой сборке SQLite."""
    return bool(_fts_available)


def close() -> None:
    """Закрывает соединение текущего потока."""
    conn = getattr(_local, "conn", None)
    if conn is not None:
        try:
            conn.close()
        except sqlite3.Error:
            pass
        _local.conn = None


# Закрываем соединение главного потока при выходе из приложения.
atexit.register(close)