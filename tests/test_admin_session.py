from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from mohsen_admin import main as admin_main
from mohsen_admin.config import settings
from mohsen_admin.session import (
    SESSION_COOKIE_NAME,
    create_session,
    reset_login_rate_limits_for_tests,
    verify_session,
)


@pytest.fixture()
def admin_client(monkeypatch):
    monkeypatch.setattr(settings, "admin_password", SecretStr("a-long-owner-password-2026"))
    monkeypatch.setattr(
        settings,
        "admin_session_secret",
        SecretStr("session-signing-key-with-at-least-32-characters"),
    )
    reset_login_rate_limits_for_tests()
    with TestClient(admin_main.app, follow_redirects=False) as client:
        yield client
    reset_login_rate_limits_for_tests()


def test_admin_fails_closed_when_password_or_signing_key_is_missing(monkeypatch):
    monkeypatch.setattr(settings, "admin_password", SecretStr(""))
    monkeypatch.setattr(settings, "admin_session_secret", SecretStr(""))
    with TestClient(admin_main.app, follow_redirects=False) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/login").status_code == 503
        assert client.get("/").status_code == 503
        assert client.get("/api/tasks").status_code == 503


def test_dashboard_and_api_require_a_session(admin_client):
    assert admin_client.get("/").status_code == 303
    assert admin_client.get("/").headers["location"] == "/login"
    response = admin_client.get("/api/tasks")
    assert response.status_code == 401
    assert response.json()["detail"] == "Admin login required"


def test_login_rejects_wrong_password_and_cross_origin(admin_client):
    cross_origin = admin_client.post(
        "/login",
        data={"password": "a-long-owner-password-2026"},
        headers={"Origin": "http://attacker.example"},
    )
    assert cross_origin.status_code == 403

    rejected = admin_client.post("/login", data={"password": "incorrect-password"})
    assert rejected.status_code == 401
    assert SESSION_COOKIE_NAME not in rejected.cookies

    accepted = admin_client.post("/login", data={"password": "a-long-owner-password-2026"})
    assert accepted.status_code == 303
    cookie_header = accepted.headers["set-cookie"].lower()
    assert "httponly" in cookie_header
    assert "samesite=strict" in cookie_header
    assert "max-age=28800" in cookie_header


def test_dashboard_csrf_protects_mutations_and_logout(admin_client, monkeypatch):
    async def fake_core_request(method, endpoint, payload=None):
        return {"ok": True, "method": method, "endpoint": endpoint}, 201

    monkeypatch.setattr(admin_main, "core_request", fake_core_request)
    login_response = admin_client.post(
        "/login",
        data={"password": "a-long-owner-password-2026"},
    )
    assert login_response.status_code == 303
    assert SESSION_COOKIE_NAME in admin_client.cookies

    dashboard = admin_client.get("/")
    assert dashboard.status_code == 200
    match = re.search(r'<meta name="csrf-token" content="([^"]+)"', dashboard.text)
    assert match is not None
    csrf_token = match.group(1)
    assert csrf_token

    rejected = admin_client.post("/api/tasks", json={"title": "test"})
    assert rejected.status_code == 403

    accepted = admin_client.post(
        "/api/tasks",
        json={"title": "test"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert accepted.status_code == 201
    assert accepted.json()["ok"] is True

    logout = admin_client.post("/logout", headers={"X-CSRF-Token": csrf_token})
    assert logout.status_code == 303
    assert logout.headers["location"] == "/login"
    assert admin_client.get("/").status_code == 303


def test_signed_sessions_expire_and_tampering_is_rejected(admin_client):
    cookie, csrf_token = create_session(now=1_000)
    assert verify_session(cookie, now=1_001) == {"csrf": csrf_token}
    assert verify_session(cookie, now=1_000 + 8 * 60 * 60) is None

    replacement = "A" if cookie[-1] != "A" else "B"
    tampered = cookie[:-1] + replacement
    assert verify_session(tampered, now=1_001) is None


def test_login_is_rate_limited_after_five_failures(admin_client):
    for _ in range(5):
        response = admin_client.post("/login", data={"password": "wrong-owner-password"})
        assert response.status_code == 401
    limited = admin_client.post("/login", data={"password": "a-long-owner-password-2026"})
    assert limited.status_code == 429
