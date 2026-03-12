"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.v1.activities import router as activities_router
from app.api.v1.authentication import router as authentication_router
from app.api.v1.current_user import router as current_user_router
from app.api.v1.features import router as features_router
from app.api.v1.health import router as health_router
from app.api.v1.registration import router as registration_router
from app.api.v1.trips import router as trips_router
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import AuthRateLimitMiddleware, SecurityHeadersMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create an application using the provided or cached environment settings."""
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        openapi_url="/api/v1/openapi.json",
        docs_url="/api/v1/docs",
        redoc_url="/api/v1/redoc",
    )
    application.state.limiter = Limiter(
        key_func=get_remote_address, default_limits=["5/minute"], headers_enabled=True
    )
    application.add_middleware(AuthRateLimitMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(SecurityHeadersMiddleware)
    register_exception_handlers(application)
    application.include_router(health_router, prefix="/api/v1")
    application.include_router(features_router, prefix="/api/v1")
    application.include_router(registration_router, prefix="/api/v1")
    application.include_router(authentication_router, prefix="/api/v1")
    application.include_router(current_user_router, prefix="/api/v1")
    application.include_router(trips_router, prefix="/api/v1")
    application.include_router(activities_router, prefix="/api/v1")
    if settings.env == "test":
        from app.api.v1.testing import router as testing_router

        application.include_router(testing_router, prefix="/api/v1")
    return application


app = create_app()
