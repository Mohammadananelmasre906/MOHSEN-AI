from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from mohsen_core.config import settings
from mohsen_core.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "mohsen-test.sqlite3"))
    monkeypatch.setattr(settings, "core_api_token", SecretStr("test-owner-token"))
    monkeypatch.setattr(settings, "reminder_poll_seconds", 0.25)
    with TestClient(app) as api:
        yield api, {"Authorization": "Bearer test-owner-token"}


def test_task_lifecycle(client):
    api, headers = client
    created = api.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Review lecture"},
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    listed = api.get("/api/v1/tasks?status=open", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["count"] == 1

    completed = api.post(f"/api/v1/tasks/{task_id}/complete", headers=headers)
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"


def test_notes_can_be_saved_searched_updated_and_deleted(client):
    api, headers = client
    saved = api.post(
        "/api/v1/notes",
        headers=headers,
        json={"title": "Project idea", "content": "Build a bilingual assistant"},
    )
    assert saved.status_code == 201
    note_id = saved.json()["id"]

    results = api.get("/api/v1/notes?q=bilingual", headers=headers)
    assert results.status_code == 200
    assert results.json()["count"] == 1
    assert results.json()["items"][0]["title"] == "Project idea"

    updated = api.put(
        f"/api/v1/notes/{note_id}",
        headers=headers,
        json={"title": "Updated idea", "content": "Build a local-first assistant"},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated idea"

    deleted = api.delete(f"/api/v1/notes/{note_id}", headers=headers)
    assert deleted.status_code == 200
    assert api.get("/api/v1/notes", headers=headers).json()["count"] == 0


def test_arabic_and_english_assistant_commands(client):
    api, headers = client
    arabic = api.post(
        "/api/v1/assistant/message",
        headers=headers,
        json={"message": "أضف مهمة: مراجعة المحاضرة"},
    )
    assert arabic.status_code == 200
    assert arabic.json()["action"] == "task_created"

    english = api.post(
        "/api/v1/assistant/message",
        headers=headers,
        json={"message": "list tasks"},
    )
    assert english.status_code == 200
    assert english.json()["action"] == "tasks_listed"


def test_free_form_message_does_not_fake_model_response(client):
    api, headers = client
    response = api.post(
        "/api/v1/assistant/message",
        headers=headers,
        json={"message": "Explain quantum mechanics"},
    )
    assert response.status_code == 503
    assert response.json()["mode"] == "model_unavailable"


def test_protected_endpoints_reject_missing_token(client):
    api, _ = client
    response = api.get("/api/v1/tasks")
    assert response.status_code == 401


def test_due_dates_require_a_timezone(client):
    api, headers = client
    response = api.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Invalid date", "due_at": "2026-12-04T08:00:00"},
    )
    assert response.status_code == 422


def test_scheduler_queues_due_reminder_once(client):
    from datetime import datetime, timedelta, timezone

    api, headers = client
    due_at = (datetime.now(timezone.utc) - timedelta(seconds=2)).isoformat()
    created = api.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Due task", "due_at": due_at},
    )
    assert created.status_code == 201

    reminders = {"count": 0}
    for _ in range(30):
        reminders = api.get("/api/v1/reminders", headers=headers).json()
        if reminders["count"]:
            break
        import time
        time.sleep(0.1)

    assert reminders["count"] == 1
    task_id = created.json()["id"]
    task = api.get("/api/v1/tasks?status=open", headers=headers).json()["items"][0]
    assert task["id"] == task_id
    assert task["reminder_sent_at"] is not None
    assert api.get("/api/v1/reminders", headers=headers).json()["count"] == 1


def test_cancelled_task_is_not_reminded(client):
    from datetime import datetime, timedelta, timezone

    from mohsen_core import store

    api, headers = client
    due_at = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    created = api.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Cancel this reminder", "due_at": due_at},
    )
    task_id = created.json()["id"]
    cancelled = api.post(f"/api/v1/tasks/{task_id}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    future_cutoff = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    assert store.claim_due_tasks(now=future_cutoff) == []


def test_audit_and_resource_endpoints(client):
    api, headers = client
    api.post("/api/v1/tasks", headers=headers, json={"title": "Audit me"})
    audit = api.get("/api/v1/audit", headers=headers)
    assert audit.status_code == 200
    assert any(item["event_type"] == "task.created" for item in audit.json()["items"])

    resources = api.get("/api/v1/system/resources", headers=headers)
    assert resources.status_code == 200
    assert resources.json()["scheduler_active"] is True
    assert resources.json()["cpu_count"]


def test_backup_restore_round_trip(client):
    api, headers = client
    first = api.post(
        "/api/v1/notes",
        headers=headers,
        json={"title": "Before backup", "content": "Keep this note"},
    )
    assert first.status_code == 201

    backup = api.post("/api/v1/system/backups", headers=headers)
    assert backup.status_code == 201
    backup_id = backup.json()["id"]

    api.post(
        "/api/v1/notes",
        headers=headers,
        json={"title": "After backup", "content": "This should disappear after restore"},
    )
    assert api.get("/api/v1/notes", headers=headers).json()["count"] == 2

    restored = api.post(
        f"/api/v1/system/backups/{backup_id}/restore",
        headers=headers,
    )
    assert restored.status_code == 200
    notes = api.get("/api/v1/notes", headers=headers).json()["items"]
    assert [note["title"] for note in notes] == ["Before backup"]


def test_backup_restore_rejects_path_traversal(client):
    api, headers = client
    response = api.post(
        "/api/v1/system/backups/../../outside/restore",
        headers=headers,
    )
    assert response.status_code in {404, 422}
