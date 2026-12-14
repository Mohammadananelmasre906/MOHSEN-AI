from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from uuid import uuid4

from .config import settings


# Serialize SQLite lifecycle operations inside the Core process. In particular,
# restore must not replace or rewrite the database while API requests or the
# reminder scheduler hold connections to it.
_DATABASE_LOCK = threading.RLock()


def _database_path() -> Path:
    path = Path(settings.database_path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _connect(path: Path | None = None) -> sqlite3.Connection:
    connection = sqlite3.connect(path or _database_path(), timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=15000")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


@contextmanager
def _db() -> Iterator[sqlite3.Connection]:
    with _DATABASE_LOCK:
        connection = _connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _normalize_due_at(value: str | None) -> str | None:
    if value is None or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("due_at must be a valid ISO-8601 datetime") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("due_at must include a timezone offset")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")


def _write_event(
    db: sqlite3.Connection,
    event_type: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
    payload: dict[str, Any] | None = None,
) -> None:
    db.execute(
        """
        INSERT INTO audit_events(id,event_type,entity_type,entity_id,payload_json,created_at)
        VALUES(?,?,?,?,?,?)
        """,
        (
            str(uuid4()),
            event_type,
            entity_type,
            entity_id,
            json.dumps(payload or {}, ensure_ascii=False, sort_keys=True),
            _now(),
        ),
    )


def initialize() -> None:
    """Create the current schema and apply additive SQLite migrations."""
    with _db() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                due_at TEXT,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        task_columns = {
            row["name"] for row in db.execute("PRAGMA table_info(tasks)").fetchall()
        }
        if "reminder_sent_at" not in task_columns:
            db.execute("ALTER TABLE tasks ADD COLUMN reminder_sent_at TEXT")
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_events (
                id TEXT PRIMARY KEY,
                event_type TEXT NOT NULL,
                entity_type TEXT,
                entity_id TEXT,
                payload_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            )
            """
        )
        db.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_due ON tasks(status,due_at,reminder_sent_at)"
        )
        db.execute(
            "CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_events(created_at DESC)"
        )
        db.execute("PRAGMA user_version=2")


def create_task(title: str, due_at: str | None = None) -> dict[str, Any]:
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Task title is required")
    normalized_due = _normalize_due_at(due_at)
    task_id, now = str(uuid4()), _now()
    with _db() as db:
        db.execute(
            """
            INSERT INTO tasks(id,title,due_at,status,created_at)
            VALUES(?,?,?,'open',?)
            """,
            (task_id, clean_title, normalized_due, now),
        )
        _write_event(
            db, "task.created", "task", task_id,
            {"title": clean_title, "due_at": normalized_due},
        )
        row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    return dict(row)


def list_tasks(status: str | None = None) -> list[dict[str, Any]]:
    with _db() as db:
        if status:
            rows = db.execute(
                """
                SELECT * FROM tasks WHERE status=?
                ORDER BY due_at IS NULL,due_at,created_at DESC
                """,
                (status,),
            ).fetchall()
        else:
            rows = db.execute(
                """
                SELECT * FROM tasks
                ORDER BY status, due_at IS NULL, due_at, created_at DESC
                """
            ).fetchall()
    return [dict(row) for row in rows]


def complete_task(task_id: str) -> dict[str, Any] | None:
    with _db() as db:
        cursor = db.execute(
            """
            UPDATE tasks SET status='completed',completed_at=?
            WHERE id=? AND status='open'
            """,
            (_now(), task_id),
        )
        row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if cursor.rowcount and row:
            _write_event(db, "task.completed", "task", task_id, {"title": row["title"]})
        if row and row["status"] == "cancelled":
            return None
    return dict(row) if row else None


def cancel_task(task_id: str) -> dict[str, Any] | None:
    with _db() as db:
        cursor = db.execute(
            "UPDATE tasks SET status='cancelled' WHERE id=? AND status='open'",
            (task_id,),
        )
        row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if cursor.rowcount and row:
            _write_event(db, "task.cancelled", "task", task_id, {"title": row["title"]})
        if row and row["status"] not in {"cancelled", "open"}:
            return None
    return dict(row) if row else None


def delete_task(task_id: str) -> bool:
    with _db() as db:
        row = db.execute("SELECT title FROM tasks WHERE id=?", (task_id,)).fetchone()
        if row is None:
            return False
        _write_event(db, "task.deleted", "task", task_id, {"title": row["title"]})
        db.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    return True


def create_note(title: str, content: str) -> dict[str, Any]:
    clean_title, clean_content = title.strip(), content.strip()
    if not clean_title or not clean_content:
        raise ValueError("Note title and content are required")
    note_id, now = str(uuid4()), _now()
    with _db() as db:
        db.execute(
            """
            INSERT INTO notes(id,title,content,created_at,updated_at)
            VALUES(?,?,?,?,?)
            """,
            (note_id, clean_title, clean_content, now, now),
        )
        _write_event(db, "note.created", "note", note_id, {"title": clean_title})
        row = db.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
    return dict(row)


def update_note(note_id: str, title: str, content: str) -> dict[str, Any] | None:
    clean_title, clean_content = title.strip(), content.strip()
    if not clean_title or not clean_content:
        raise ValueError("Note title and content are required")
    with _db() as db:
        cursor = db.execute(
            "UPDATE notes SET title=?,content=?,updated_at=? WHERE id=?",
            (clean_title, clean_content, _now(), note_id),
        )
        if not cursor.rowcount:
            return None
        _write_event(db, "note.updated", "note", note_id, {"title": clean_title})
        row = db.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
    return dict(row)


def delete_note(note_id: str) -> bool:
    with _db() as db:
        row = db.execute("SELECT title FROM notes WHERE id=?", (note_id,)).fetchone()
        if row is None:
            return False
        _write_event(db, "note.deleted", "note", note_id, {"title": row["title"]})
        db.execute("DELETE FROM notes WHERE id=?", (note_id,))
    return True


def list_notes(query: str | None = None) -> list[dict[str, Any]]:
    with _db() as db:
        if query and query.strip():
            needle = f"%{query.strip()}%"
            rows = db.execute(
                """
                SELECT * FROM notes WHERE title LIKE ? OR content LIKE ?
                ORDER BY updated_at DESC
                """,
                (needle, needle),
            ).fetchall()
        else:
            rows = db.execute("SELECT * FROM notes ORDER BY updated_at DESC").fetchall()
    return [dict(row) for row in rows]


def claim_due_tasks(now: str | None = None) -> list[dict[str, Any]]:
    """Atomically mark due tasks as queued so each reminder is emitted once."""
    cutoff = _normalize_due_at(now) if now else _now()
    due: list[dict[str, Any]] = []
    with _db() as db:
        db.execute("BEGIN IMMEDIATE")
        rows = db.execute(
            """
            SELECT id,title,due_at FROM tasks
            WHERE status='open' AND due_at IS NOT NULL
              AND due_at<=? AND reminder_sent_at IS NULL
            ORDER BY due_at,created_at
            """,
            (cutoff,),
        ).fetchall()
        for row in rows:
            db.execute(
                "UPDATE tasks SET reminder_sent_at=? WHERE id=? AND reminder_sent_at IS NULL",
                (cutoff, row["id"]),
            )
            _write_event(
                db,
                "task.reminder_due",
                "task",
                row["id"],
                {"title": row["title"], "due_at": row["due_at"]},
            )
            due.append(dict(row))
    return due


def list_audit_events(
    limit: int = 100, event_type: str | None = None
) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 500))
    with _db() as db:
        if event_type:
            rows = db.execute(
                """
                SELECT * FROM audit_events WHERE event_type=?
                ORDER BY created_at DESC LIMIT ?
                """,
                (event_type, safe_limit),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM audit_events ORDER BY created_at DESC LIMIT ?",
                (safe_limit,),
            ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["payload"] = json.loads(item.pop("payload_json"))
        result.append(item)
    return result


def _backup_directory() -> Path:
    directory = _database_path().parent / "backups"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def create_backup() -> dict[str, Any]:
    # Keep the snapshot and its audit event ordered with respect to writes and
    # restores made by the API or reminder scheduler in this process.
    with _DATABASE_LOCK:
        initialize()
        backup_id = uuid4().hex
        target = _backup_directory() / f"mohsen-{backup_id}.sqlite3"
        source_db = sqlite3.connect(_database_path(), timeout=15)
        target_db = sqlite3.connect(target)
        try:
            source_db.backup(target_db)
            check = target_db.execute("PRAGMA integrity_check").fetchone()[0]
            if check != "ok":
                raise sqlite3.DatabaseError("Backup integrity check failed")
        finally:
            target_db.close()
            source_db.close()
        os.chmod(target, 0o600)
        result = {
            "id": backup_id,
            "created_at": datetime.fromtimestamp(target.stat().st_mtime, timezone.utc).isoformat(),
            "size_bytes": target.stat().st_size,
        }
        with _db() as db:
            _write_event(db, "system.backup_created", "backup", backup_id, result)
        return result


def list_backups() -> list[dict[str, Any]]:
    directory = _backup_directory()
    backups = []
    for path in directory.glob("mohsen-*.sqlite3"):
        match = re.fullmatch(r"mohsen-([0-9a-f]{32})\.sqlite3", path.name)
        if not match or not path.is_file():
            continue
        backups.append(
            {
                "id": match.group(1),
                "created_at": datetime.fromtimestamp(
                    path.stat().st_mtime, timezone.utc
                ).isoformat(),
                "size_bytes": path.stat().st_size,
            }
        )
    return sorted(backups, key=lambda item: item["created_at"], reverse=True)


def restore_backup(backup_id: str) -> bool:
    if not re.fullmatch(r"[0-9a-f]{32}", backup_id):
        return False

    # Do not swap the database file on disk: open SQLite connections and WAL
    # sidecars can otherwise continue referencing the old database. The
    # SQLite backup API restores into the existing database file instead.
    with _DATABASE_LOCK:
        backup_path = _backup_directory() / f"mohsen-{backup_id}.sqlite3"
        if not backup_path.is_file():
            return False

        source = sqlite3.connect(f"file:{backup_path}?mode=ro", uri=True, timeout=15)
        target: sqlite3.Connection | None = None
        try:
            integrity = source.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                return False

            target = sqlite3.connect(_database_path(), timeout=15)
            target.execute("PRAGMA busy_timeout=15000")
            source.backup(target, pages=128, sleep=0.05)
            restored_integrity = target.execute("PRAGMA integrity_check").fetchone()[0]
            if restored_integrity != "ok":
                raise sqlite3.DatabaseError("Restored database integrity check failed")
        finally:
            if target is not None:
                target.close()
            source.close()

        initialize()
        with _db() as db:
            _write_event(db, "system.backup_restored", "backup", backup_id, {})
        return True


def resource_status(scheduler_active: bool) -> dict[str, Any]:
    database = _database_path()
    usage = shutil.disk_usage(database.parent)
    return {
        "cpu_count": os.cpu_count(),
        "disk_total_bytes": usage.total,
        "disk_free_bytes": usage.free,
        "database_size_bytes": database.stat().st_size if database.exists() else 0,
        "scheduler_active": scheduler_active,
    }
