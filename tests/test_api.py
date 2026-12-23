"""Health response contracts; simulated failures do not stop the real database."""

from unittest.mock import patch

import psycopg
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_health_success():
    with patch("backend.main.check_database", return_value=("test", "1.0.0")):
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "connected",
        "pgvector": "enabled",
    }


def test_health_database_failure_is_sanitized():
    with patch(
        "backend.main.check_database", side_effect=psycopg.OperationalError("private")
    ):
        response = client.get("/health")
    assert response.status_code == 503
    assert "private" not in response.text


def test_health_missing_extension():
    with patch("backend.main.check_database", side_effect=ValueError("missing vector")):
        response = client.get("/health")
    assert response.status_code == 503


def test_openapi_contains_health():
    assert "/health" in client.get("/openapi.json").json()["paths"]
