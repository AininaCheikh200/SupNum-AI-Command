"""SUPNUM Bridge entrypoint (FastAPI).

Run locally with::

    uvicorn app.main:app --host 0.0.0.0 --port 8787

The Docker image (``services/bridge/Dockerfile``) uses the same app object; the
compose service publishes no host port (private network only).
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from time import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import __version__
from app.api import (
    admin as admin_api,
)
from app.api import (
    agents as agents_api,
)
from app.api import (
    approvals as approvals_api,
)
from app.api import (
    divisions as divisions_api,
)
from app.api import (
    enrollment as enrollment_api,
)
from app.api import (
    health as health_api,
)
from app.api import (
    jobs as jobs_api,
)
from app.api import (
    models as models_api,
)
from app.api import (
    objectives as objectives_api,
)
from app.api import (
    paperclip as paperclip_api,
)
from app.api import (
    system as system_api,
)
from app.api import (
    tasks as tasks_api,
)
from app.api import (
    usage as usage_api,
)
from app.api import (
    workers as workers_api,
)
from app.core.config import get_settings, reset_settings_cache
from app.core.errors import install_exception_handlers
from app.core.store import Store, set_store

DESCRIPTION = """SUPNUM Bridge — worker protocol and execution integration for SUPNUM AI COMMAND.

Endpoints:
- ``GET /health`` — liveness probe (no dependencies)
- ``GET /ready`` — readiness probe (checks configured dependencies)
- ``POST /v1/workers/enroll`` — one-time worker enrollment
- ``POST /v1/workers/heartbeat`` — worker heartbeat with desired state
- ``GET /v1/workers/next-job`` — poll for next job lease
- ``POST /v1/workers/jobs/{id}/renew`` — renew job lease
- ``POST /v1/workers/jobs/{id}/progress`` — report job progress
- ``POST /v1/workers/jobs/{id}/complete`` — complete job
- ``POST /v1/workers/jobs/{id}/fail`` — fail job
- ``POST /v1/workers/jobs/{id}/cancel-ack`` — acknowledge cancellation
- ``GET /v1/admin/workers`` — list workers
- ``GET /v1/admin/workers/{id}`` — get worker
- ``POST /v1/admin/workers/{id}/pause`` — pause worker
- ``POST /v1/admin/workers/{id}/revoke`` — revoke worker
- ``GET /v1/tasks`` — list tasks
- ``POST /v1/tasks`` — create task
- ``GET /v1/tasks/{id}`` — get task
- ``GET /v1/jobs`` — list jobs
- ``GET /v1/jobs/{id}`` — get job
- ``POST /v1/jobs/{id}/cancel`` — cancel job
- ``POST /v1/jobs/{id}/retry`` — retry job
- ``GET /v1/agents`` — list agents
- ``GET /v1/divisions`` — list divisions
- ``GET /v1/models`` — list models
- ``GET /v1/usage`` — usage statistics
- ``GET /v1/approvals`` — list approvals
- ``POST /v1/approvals/{id}/decision`` — decide approval
- ``POST /v1/objectives`` — submit objective
- ``GET /v1/system`` — system info
- ``GET /v1/system/hub`` — hub configuration
- ``GET /v1/system/events`` — system events
- ``POST /v1/system/emergency-stop`` — emergency stop

All ``/v1/*`` endpoints require a valid Bearer token. Worker endpoints require
a ``kind=worker`` credential; admin endpoints require ``kind=admin`` with the
``admin`` or ``captain`` role. Privileged actions (revoke, emergency-stop)
require the corresponding capability.
"""


_store: Store | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialize and close the store."""
    global _store
    settings = get_settings()
    _store = Store(
        settings=settings,
        bootstrap_admin_token=settings.admin_token,
        bootstrap_enrollment_token=settings.enrollment_token,
    )
    set_store(_store)
    try:
        yield
    finally:
        _store.close()
        _store = None


# Rate limiting storage (in-memory, for single instance; use Redis for distributed)
_rate_limit_storage: dict[str, list[float]] = {}

# Request size limit (10 MB)
MAX_REQUEST_SIZE = 10 * 1024 * 1024

# Rate limit: 100 requests per minute per IP
RATE_LIMIT = 100
RATE_WINDOW = 60  # seconds


def _get_client_ip(request: Request) -> str:
    """Extract client IP from request."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def _rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware."""
    if request.url.path.startswith("/health") or request.url.path.startswith("/ready"):
        return await call_next(request)

    client_ip = _get_client_ip(request)
    now = time()

    # Clean old entries, and periodically drop empty buckets so a long-running
    # process cannot grow the map without bound.
    if client_ip in _rate_limit_storage:
        _rate_limit_storage[client_ip] = [t for t in _rate_limit_storage[client_ip] if now - t < RATE_WINDOW]
    else:
        _rate_limit_storage[client_ip] = []
        if len(_rate_limit_storage) > 10_000:
            for key in [k for k, stamps in _rate_limit_storage.items() if not stamps]:
                _rate_limit_storage.pop(key, None)

    if len(_rate_limit_storage[client_ip]) >= RATE_LIMIT:
        return JSONResponse(
            status_code=429,
            content={"error": {"code": "RATE_LIMITED", "message": "Too many requests. Please slow down."}},
            headers={"Retry-After": str(RATE_WINDOW)},
        )

    _rate_limit_storage[client_ip].append(now)
    return await call_next(request)


async def _request_size_middleware(request: Request, call_next):
    """Request size limit middleware."""
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_REQUEST_SIZE:
        return JSONResponse(
            status_code=413,
            content={"error": {"code": "PAYLOAD_TOO_LARGE", "message": f"Request body exceeds {MAX_REQUEST_SIZE} bytes limit."}},
        )
    return await call_next(request)


def create_app() -> FastAPI:
    """Build a fresh application instance (kept testable and reusable)."""
    # Reset settings cache for tests that monkeypatch env vars
    reset_settings_cache()

    settings = get_settings()
    docs_disabled = settings.is_production

    application = FastAPI(
        title="SUPNUM Bridge",
        summary="Worker protocol and execution integration for SUPNUM AI COMMAND.",
        version=__version__,
        description=DESCRIPTION,
        lifespan=lifespan,
        docs_url=None if docs_disabled else "/docs",
        redoc_url=None if docs_disabled else "/redoc",
        openapi_url=None if docs_disabled else "/openapi.json",
    )

    # Install exception handlers for consistent error envelopes
    install_exception_handlers(application)

    # Add middleware (order matters: size limit first, then rate limit)
    application.middleware("http")(_request_size_middleware)
    application.middleware("http")(_rate_limit_middleware)

    # Include routers
    application.include_router(health_api.router)
    application.include_router(enrollment_api.router)
    application.include_router(workers_api.router)
    application.include_router(admin_api.router)
    application.include_router(tasks_api.router)
    application.include_router(jobs_api.router)
    application.include_router(agents_api.router)
    application.include_router(divisions_api.router)
    application.include_router(models_api.router)
    application.include_router(usage_api.router)
    application.include_router(approvals_api.router)
    application.include_router(objectives_api.router)
    application.include_router(system_api.router)
    application.include_router(paperclip_api.router)

    return application


app = create_app()