import time

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.dependencies import bearer_scheme
from app.core.metrics import record_request
from app.core.security import decode_access_token
from app.database import SessionLocal
from app.models.user import User


class JWTAuthMiddleware(BaseHTTPMiddleware):
    

    async def dispatch(self, request: Request, call_next):
        # Pass CORS preflight requests through immediately
        if request.method == "OPTIONS":
            return await call_next(request)

        # Define public paths
        path = request.url.path

        # Allow health check without authentication
        if path == "/health":
            return await call_next(request)

        # Allow /metrics without authentication (evaluation reporting)
        if path == "/metrics":
            return await call_next(request)

        # Allow /auth/signup and /auth/login without authentication
        if path == "/auth/signup" or path == "/auth/login":
            return await call_next(request)

        # Allow FastAPI docs without authentication
        if path.startswith("/docs") or path.startswith("/openapi.json") or path.startswith("/redoc"):
            return await call_next(request)

        # For all other paths, require authentication
        try:
            # Extract credentials from Authorization header
            # Use auto_error=False to avoid exception when no credentials
            credentials = await bearer_scheme(request)
        except Exception:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Not authenticated"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not credentials or not credentials.credentials:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Not authenticated"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = credentials.credentials
        email = decode_access_token(token)

        if not email:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid or expired token"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Fetch user and attach to request state
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == email).first()
        finally:
            db.close()

        if not user:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": f"User not found for email: {email}"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        request.state.user = user

        # Token is valid, proceed to the endpoint
        return await call_next(request)


class MetricsMiddleware(BaseHTTPMiddleware):
    """Records per-request latency and status code for /metrics reporting."""

    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        record_request(
            path=request.url.path,
            method=request.method,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )
        return response
