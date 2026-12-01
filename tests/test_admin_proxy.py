from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from mohsen_admin import main as admin_main


@pytest.fixture()
def admin_client(monkeypatch: pytest.MonkeyPatch):
    calls: list[tuple[str, str, dict[str, Any] | None]] = []

    async def fake_core_request(
        method: str,
        endpoint: str,
        payload: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], int]:
        calls.append((method, endpoint, payload))
        return {"ok": True, "items": [], "count": 0}, 200

    monkeypatch.setattr(admin_main, "core_request", fake_core_request)
    return TestClient(admin_main.app), calls


def test_admin_health_and_dashboard_are_available(admin_client):
    client, _ = admin_client

    health = client.get("/health")
    dashboard = client.get("/")

    assert health.status_code == 200
    assert health.json()["status"] == "online"
    assert dashboard.status_code == 200
    assert "MOHSEN ADMIN" in dashboard.text


def test_admin_proxy_routes_forward_supported_core_requests(admin_client):
    client, calls = admin_client

    assert client.get("/api/core/status").status_code == 200
    assert client.get("/api/tasks").status_code == 200
    assert client.post("/api/tasks", json={"title": "Proxy task"}).status_code == 200
    assert client.get("/api/notes?q=needle").status_code == 200
    assert client.post(
        "/api/notes",
        json={"title": "Proxy note", "content": "content"},
    ).status_code == 200
    assert client.post(
        "/api/assistant/message",
        json={"message": "list tasks"},
    ).status_code == 200
    assert client.delete("/api/tasks/task-123").status_code == 200

    assert calls == [
        ("GET", "/api/v1/status", None),
        ("GET", "/api/v1/tasks?status=open", None),
        ("POST", "/api/v1/tasks", {"title": "Proxy task"}),
        ("GET", "/api/v1/notes?q=needle", None),
        ("POST", "/api/v1/notes", {"title": "Proxy note", "content": "content"}),
        ("POST", "/api/v1/assistant/message", {"message": "list tasks"}),
        ("DELETE", "/api/v1/tasks/task-123", None),
    ]


def test_admin_proxy_preserves_core_error_status(admin_client, monkeypatch):
    client, _ = admin_client

    async def unauthorized_core_request(
        method: str,
        endpoint: str,
        payload: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], int]:
        return {"detail": "Invalid or missing bearer token"}, 401

    monkeypatch.setattr(admin_main, "core_request", unauthorized_core_request)

    response = client.get("/api/tasks")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or missing bearer token"
