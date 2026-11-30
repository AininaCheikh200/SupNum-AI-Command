"""SUPNUM Bridge entrypoint (FastAPI).

Run locally with::

    uvicorn app.main:app --host 0.0.0.0 --port 8787

The Docker image (``services/bridge/Dockerfile``) uses the same app object; the
compose service publishes no host port (private network only).
"""

from __future__ import annotations

from fastapi import FastAPI

from app import __version__
from app.api import health as health_api

DESCRIPTION = """Phase 1 exposes GET /health (liveness) and GET /ready (readiness).

The wider endpoint roadmap lives in packages/contracts/openapi.yaml
(v0.1.0-draft, status markers per operation) and PROJECT_SPEC.md §10; endpoints
marked planned there are reserved but not implemented.
"""


def create_app() -> FastAPI:
    """Build a fresh application instance (kept testable and reusable)."""
    application = FastAPI(
        title="SUPNUM Bridge",
        summary="Worker protocol and execution integration for SUPNUM AI COMMAND.",
        version=__version__,
        description=DESCRIPTION,
    )
    application.include_router(health_api.router)
    return application


app = create_app()
