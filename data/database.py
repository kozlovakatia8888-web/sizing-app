import sqlite3
import os
from typing import Optional
from sizing_app import config

_conn: Optional[sqlite3.Connection] = None

SCHEMA = """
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
CREATE INDEX IF NOT EXISTS idx_fluids_name ON fluids(name);

CREATE TABLE IF NOT EXISTS knowledge_articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT DEFAULT 'Общее',
    keywords TEXT DEFAULT '',           -- через запятую
    content TEXT NOT NULL,
    source TEXT DEFAULT '',             -- откуда взято (ГОСТ, каталог)
    priority INTEGER DEFAULT 0,         -- выше = важнее при поиске
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_kb_category ON knowledge_articles(category);
CREATE INDEX IF NOT EXISTS idx_kb_title ON knowledge_articles(title);

-- FTS5 для полнотекстового поиска (опционально)
CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5(
    title, content, keywords,
    content='knowledge_articles', content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);

-- Триггеры для синхронизации FTS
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


def get_connection() -> sqlite3.Connection:
    """Возвращает единственное соединение (singleton)"""
    global _conn
    if _conn is None:
        db_path = config.get("database", "path", "sizing.db")
        # путь относительно папки приложения
        if not os.path.isabs(db_path):
            db_path = os.path.join(os.path.dirname(__file__), "..", db_path)
            db_path = os.path.abspath(db_path)
        _conn = sqlite3.connect(db_path, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA foreign_keys = ON")
    return _conn


def init_db():
    """Создаёт таблицы, если их нет"""
    conn = get_connection()
    conn.executescript(SCHEMA)
    conn.commit()


def close():
    global _conn
    if _conn:
        _conn.close()
        _conn = None