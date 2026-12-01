"""System-level endpoints: hub info, events, emergency stop."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.auth import get_admin_principal, get_store_dep
from app.core.config import get_settings
from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store

router = APIRouter(prefix="/v1/system", tags=["system"])


class SystemInfoResponse(BaseModel):
    version: str
    environment: str
    bridge_port: int
    uptime_seconds: float
    database_configured: bool
    worker_count: int
    task_count: int
    job_count: int


class HubInfoResponse(BaseModel):
    hub: dict


class EventListResponse(BaseModel):
    events: list[dict]
    total: int


class EmergencyStopResponse(BaseModel):
    accepted: bool
    message: str | None = None


# Module-level variable for uptime tracking
import time

_START_TIME = time.monotonic()


@router.get(
    "",
    response_model=SystemInfoResponse,
    summary="Get system overview",
)
def get_system_info(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
    settings = Depends(get_settings),
) -> SystemInfoResponse:
    """Get system-level overview information."""
    workers = store.list_workers()
    tasks = store.list_tasks()
    jobs = store.list_jobs()

    return SystemInfoResponse(
        version=__import__("app").__version__,
        environment=settings.env,
        bridge_port=settings.bridge_port,
        uptime_seconds=time.monotonic() - _START_TIME,
        database_configured=settings.database_url is not None,
        worker_count=len(workers),
        task_count=len(tasks),
        job_count=len(jobs),
    )


@router.get(
    "/hub",
    response_model=HubInfoResponse,
    summary="Get hub configuration details",
)
def get_hub_info(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
    settings = Depends(get_settings),
) -> HubInfoResponse:
    """Get hub configuration details for the dashboard."""
    hub_data = {
        "version": __import__("app").__version__,
        "environment": settings.env,
        "database": "configured" if settings.database_url else "not_configured",
        "bridge_port": settings.bridge_port,
        "heartbeat_seconds": settings.heartbeat_interval_seconds,
        "poll_seconds": settings.poll_interval_seconds,
        "lease_seconds": settings.lease_seconds,
    }
    return HubInfoResponse(hub=hub_data)


@router.get(
    "/events",
    response_model=EventListResponse,
    summary="List recent system events",
)
def list_events(
    limit: int = 100,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> EventListResponse:
    """List recent system events."""
    events = store.list_events(limit=limit)
    return EventListResponse(events=events, total=len(events))


@router.post(
    "/emergency-stop",
    response_model=EmergencyStopResponse,
    summary="Trigger emergency stop — halts all worker activity",
)
def emergency_stop(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> EmergencyStopResponse:
    """Emergency stop: immediately pause all workers and cancel all running jobs.

    Requires the 'emergency_stop' capability or admin role.
    """
    # Emergency stop requires the explicit capability or a privileged role.
    if (
        "emergency_stop" not in principal.caps
        and "*" not in principal.caps
        and not (principal.roles & {"admin", "captain"})
    ):
        raise ApiProblem(
            403,
            "FORBIDDEN",
            "Missing required capability: emergency_stop",
        )

    from app.core import timeutil

    # Pause all workers
    workers = store.list_workers()
    for worker in workers:
        if not worker.get("revoked"):
            store.update_worker(worker["id"], desired_state="paused", status="paused")

    # Cancel all running/leased jobs
    with store.transaction() as conn:
        conn.execute(
            """
            UPDATE jobs
            SET status = 'cancelled', cancel_requested = 1, finished_at = ?
            WHERE status IN ('queued', 'leased', 'running', 'cancelling')
            """,
            (timeutil.iso(),),
        )

    # Log the event
    store.insert_event(
        message="Emergency stop triggered",
        severity="critical",
        event_type="emergency_stop",
        actor=principal.subject,
    )

    return EmergencyStopResponse(
        accepted=True,
        message=f"Emergency stop executed: {len(workers)} workers paused, running jobs cancelled",
    )