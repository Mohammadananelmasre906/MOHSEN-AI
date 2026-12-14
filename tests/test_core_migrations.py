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


def test_restore_waits_for_active_database_operation(tmp_path: Path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    database = tmp_path / "restore.sqlite3"
    monkeypatch.setattr(settings, "database_path", str(database))
    store.initialize()
    original = store.create_task("preserve this task")
    backup = store.create_backup()

    lock_entered = Event()
    release_lock = Event()
    restore_started = Event()

    def hold_database_lock():
        with store._DATABASE_LOCK:
            lock_entered.set()
            assert release_lock.wait(timeout=5)

    def restore():
        restore_started.set()
        return store.restore_backup(backup["id"])

    with ThreadPoolExecutor(max_workers=2) as executor:
        holder = executor.submit(hold_database_lock)
        assert lock_entered.wait(timeout=2)

        restore_future = executor.submit(restore)
        assert restore_started.wait(timeout=2)
        # The restore must block until the in-flight database operation ends.
        assert not restore_future.done()

        release_lock.set()
        holder.result(timeout=5)
        assert restore_future.result(timeout=5) is True

    with sqlite3.connect(database) as restored:
        integrity = restored.execute("PRAGMA integrity_check").fetchone()[0]
    assert integrity == "ok"
    assert any(task["id"] == original["id"] for task in store.list_tasks("open"))
    assert any(
        event["event_type"] == "system.backup_restored"
        for event in store.list_audit_events()
    )
