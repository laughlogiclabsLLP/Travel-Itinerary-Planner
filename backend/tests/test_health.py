"""Integration tests for the API health endpoint."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_is_available() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0"}


def test_health_endpoint_is_public() -> None:
    response = client.get("/api/v1/health", headers={"Authorization": "Bearer absent"})

    assert response.status_code == 200
