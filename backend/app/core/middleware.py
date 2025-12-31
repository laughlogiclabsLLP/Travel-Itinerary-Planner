"""Authentication rate limiting and response security headers."""

from fastapi import Request
from slowapi import Limiter
from slowapi.middleware import sync_check_limits
from starlette.datastructures import MutableHeaders
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response


def add_security_headers(headers: MutableHeaders, scheme: str) -> None:
    """Set defensive defaults without advertising HSTS over HTTP."""
    headers.setdefault("X-Content-Type-Options", "nosniff")
    headers.setdefault("X-Frame-Options", "DENY")
    headers.setdefault("Referrer-Policy", "no-referrer")
    headers.setdefault("Content-Security-Policy", "frame-ancestors 'none'")
    if scheme == "https":
        headers.setdefault("Strict-Transport-Security", "max-age=31536000")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Apply security headers to responses, including handled errors."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        add_security_headers(response.headers, request.url.scheme)
        return response


class AuthRateLimitMiddleware(BaseHTTPMiddleware):
    """Restrict SlowAPI's default limit to authentication routes."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not request.url.path.startswith("/api/v1/auth/"):
            return await call_next(request)
        limiter: Limiter = request.app.state.limiter
        if not limiter.enabled:
            return await call_next(request)
        # SlowAPI's route lookup does not descend into newer FastAPI included routers.
        error, _ = sync_check_limits(limiter, request, None, request.app)
        if error is not None:
            return error
        return await call_next(request)