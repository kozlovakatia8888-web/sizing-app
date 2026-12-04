import sqlite3
import pytest

from sizing_app.data import database as db_module


@pytest.fixture
def memory_db(monkeypatch):
    """Подменяет соединение SQLite на in-memory для каждого теста."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    monkeypatch.setattr(db_module._local, "conn", conn, raising=False)
    db_module.init_db()
    yield conn

    conn.close()
    monkeypatch.setattr(db_module._local, "conn", None, raising=False)