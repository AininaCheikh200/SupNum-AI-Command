"""SUPNUM Bridge entrypoint (FastAPI).

Run locally with::

    uvicorn app.main:app --host 0.0.0.0 --port 8787

The Docker image (``services/bridge/Dockerfile``) uses the same app object; the
compose service publishes no host port (private network only).
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import __version__
from app.api import (
    admin as admin_api,
    agents as agents_api,
    approvals as approvals_api,
    auth,
    divisions as divisions_api,
    enrollment as enrollment_api,
    health as health_api,
    jobs as jobs_api,
    models as models_api,
    objectives as objectives_api,
    system as system_api,
    tasks as tasks_api,
    usage as usage_api,
    workers as workers_api,
)
from app.core.config import get_settings, reset_settings_cache
from app.core.errors import install_exception_handlers
from app.core.store import Store, get_store, set_store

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
    _store = Store(settings=settings)
    set_store(_store)
    try:
        yield
    finally:
        _store.close()
        _store = None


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

    return application


app = create_app()