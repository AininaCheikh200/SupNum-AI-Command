"""Liveness and readiness endpoints (PROJECT_SPEC §10.1)."""

from __future__ import annotations

from fastapi import APIRouter, Response, status

from app import __version__
from app.core import health as health_checks
from app.core.config import get_settings
from app.schemas.health import HealthResponse, ReadyResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, operation_id="liveness")
def health() -> HealthResponse:
    """Liveness: the process is running and serving requests.

    Performs no dependency checks: a liveness probe must not depend on
    configured services being reachable.
    """
    return HealthResponse(
        status="ok",
        service="supnum-bridge",
        version=__version__,
    )


@router.get("/ready", response_model=ReadyResponse, operation_id="readiness")
def ready(response: Response) -> ReadyResponse:
    """Readiness: configured dependencies were probed successfully.

    Returns ``unready`` with HTTP 503 when a configured dependency fails its
    probe. The database check is skipped-and-named when
    ``SUPNUM_DATABASE_URL`` is unset (Phase 1 default).
    """
    settings = get_settings()
    state, detail = health_checks.check_database(settings)
    if state == "error":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadyResponse(
            status="unready",
            service="supnum-bridge",
            version=__version__,
            checks={"database": detail},
        )
    checks = {"database": "not_configured" if state == "skipped" else detail}
    return ReadyResponse(
        status="ready",
        service="supnum-bridge",
        version=__version__,
        checks=checks,
    )
