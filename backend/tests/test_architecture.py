"""Integration tests for API errors and CORS configuration."""

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_configured_version_and_cors() -> None:
    app = create_app(Settings(app_version="2.0", cors_origins=["https://client.example"]))
    with TestClient(app) as client:
        response = client.get("/api/v1/health", headers={"Origin": "https://client.example"})
        assert response.json()["version"] == "2.0"
        assert response.headers["access-control-allow-origin"] == "https://client.example"
        denied = client.get("/api/v1/health", headers={"Origin": "https://other.example"})
        assert "access-control-allow-origin" not in denied.headers
        assert client.get("/api/v1/openapi.json").status_code == 200
        assert client.get("/api/v1/docs").status_code == 200
        assert client.get("/api/v1/redoc").status_code == 200
        assert client.get("/openapi.json").status_code == 404


def test_http_validation_and_unexpected_errors() -> None:
    app = create_app(Settings())

    @app.get("/api/v1/private")
    def private() -> None:
        raise HTTPException(status_code=401, headers={"WWW-Authenticate": "Bearer"})

    @app.get("/api/v1/validate")
    def validate(value: int) -> int:
        return value

    @app.get("/api/v1/crash")
    def crash() -> None:
        raise RuntimeError("sensitive internal details")

    with TestClient(app, raise_server_exceptions=False) as client:
        unauthorized = client.get("/api/v1/private")
        assert unauthorized.status_code == 401
        assert unauthorized.headers["www-authenticate"] == "Bearer"
        assert unauthorized.json() == {"error": {"code": "HTTP_401", "message": "Unauthorized"}}
        invalid = client.get("/api/v1/validate", params={"value": "not-an-int"})
        assert invalid.status_code == 422
        assert invalid.json() == {
            "error": {"code": "VALIDATION_ERROR", "message": "Invalid request"}
        }
        failure = client.get("/api/v1/crash")
        assert failure.status_code == 500
        assert failure.json() == {
            "error": {"code": "INTERNAL_ERROR", "message": "Internal server error"}
        }