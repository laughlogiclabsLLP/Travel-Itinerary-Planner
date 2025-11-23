"""FastAPI application entry point."""

from fastapi import FastAPI

from app.services.health import get_health_status

app = FastAPI(title="Travel Itinerary Planner", version="0.1.0")


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    """Return API health and version information."""
    return get_health_status()
