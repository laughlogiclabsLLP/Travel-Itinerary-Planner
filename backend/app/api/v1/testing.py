"""Reset endpoint for explicitly configured, in-memory E2E servers only."""

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_engine
from app.services.testing import reset_database

router = APIRouter(include_in_schema=False)


@router.post("/testing/reset", status_code=204)
def reset() -> Response:
    """Never reset a persistent database, even with test mode enabled."""
    settings = get_settings()
    url = make_url(settings.database_url)
    if (
        settings.env != "test"
        or url.get_backend_name() != "sqlite"
        or url.database not in (None, "", ":memory:")
        or url.query
    ):
        raise HTTPException(status_code=404, detail="Not found")
    engine = get_engine()
    if engine.url != url:
        raise HTTPException(status_code=404, detail="Not found")
    reset_database(engine, Base.metadata)
    return Response(status_code=204)