"""Consistent and non-sensitive JSON error responses."""

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.middleware import add_security_headers
from app.integrations.registry import FeatureNotConfiguredError

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """Register HTTP, request-validation, and unexpected error handlers."""

    @app.exception_handler(FeatureNotConfiguredError)
    async def feature_not_configured(
        _request: Request, _exc: FeatureNotConfiguredError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={
                "error": {"code": "FEATURE_NOT_CONFIGURED", "message": "Feature not configured"}
            },
        )

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, exc: HTTPException) -> JSONResponse:
        try:
            message = HTTPStatus(exc.status_code).phrase
        except ValueError:
            message = "HTTP error"
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": f"HTTP_{exc.status_code}", "message": message}},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, _exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "VALIDATION_ERROR", "message": "Invalid request"}},
        )

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, _exc: Exception) -> JSONResponse:
        logger.exception("Unhandled application exception")
        response = JSONResponse(
            status_code=500,
            content={"error": {"code": "INTERNAL_ERROR", "message": "Internal server error"}},
        )
        add_security_headers(response.headers, request.url.scheme)
        return response