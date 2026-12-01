import sqlite3
from pathlib import Path

from mohsen_core import store
from mohsen_core.config import settings


def test_initialize_migrates_legacy_tasks_and_notes(tmp_path: Path, monkeypatch):
    database = tmp_path / "legacy.sqlite3"
    monkeypatch.setattr(settings, "database_path", str(database))

    connection = sqlite3.connect(database)
    connection.execute(
        """
        CREATE TABLE tasks (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            due_at TEXT,
            status TEXT NOT NULL DEFAULT 'open',
            created_at TEXT NOT NULL,
            completed_at TEXT
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE notes (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    connection.execute(
        "INSERT INTO tasks(id,title,status,created_at) VALUES('legacy-1','Keep me','open','2026-01-01T00:00:00+00:00')"
    )
    connection.commit()
    connection.close()

    store.initialize()

    with sqlite3.connect(database) as migrated:
        task_columns = {row[1] for row in migrated.execute("PRAGMA table_info(tasks)")}
        version = migrated.execute("PRAGMA user_version").fetchone()[0]
        task = migrated.execute("SELECT title FROM tasks WHERE id='legacy-1'").fetchone()

    assert "reminder_sent_at" in task_columns
    assert version == 2
    assert task == ("Keep me",)
    assert store.list_audit_events() == []
