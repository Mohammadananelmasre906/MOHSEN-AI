from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from mohsen_core.config import settings
from mohsen_core.main import app


@pytest.fixture()
def api(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "health.sqlite3"))
    monkeypatch.setattr(settings, "core_api_token", SecretStr(""))
    with TestClient(app) as client:
        yield client


def test_health_reports_model_not_ready(api):
    response = api.get("/health")
    assert response.status_code == 200
    assert response.json()["model_ready"] is False


def test_chat_endpoint_does_not_fake_an_answer(api):
    response = api.post(
        "/api/v1/chat",
        headers={"Authorization": "Bearer example-token"},
        json={"message": "Hello"},
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "Core API token is not configured"
