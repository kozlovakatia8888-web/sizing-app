import pytest
import sqlite3
from sizing_app.data import database

@pytest.fixture
def memory_db(monkeypatch):
    """Подменяет БД на in-memory SQLite для каждого теста."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    
    monkeypatch.setattr(database, "_get_connection", lambda: conn)
    database.init_db()
    yield conn
    conn.close()