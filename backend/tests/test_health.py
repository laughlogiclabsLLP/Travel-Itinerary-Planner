"""Integration tests for the API health endpoint."""

from fastapi.testclient import TestClient


def test_health_endpoint_is_available(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0"}


def test_health_endpoint_is_public(client: TestClient) -> None:
    response = client.get("/api/v1/health", headers={"Authorization": "Bearer absent"})

    assert response.status_code == 200


def test_unknown_route_returns_not_found(client: TestClient) -> None:
    response = client.get("/api/v1/missing")

    assert response.status_code == 404
    assert response.json() == {"error": {"code": "HTTP_404", "message": "Not Found"}}
