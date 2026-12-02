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
    # Dashboard-friendly aggregates (the UI parser reads these directly).
    project: dict = {}
    tasks: dict = {}
    workers: dict = {}
    agents: dict = {}
    models: dict = {}
    usage: dict = {}
    hub: dict = {}
    critical_events: list[dict] = []
    updated_at: str | None = None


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
    """Get system-level overview information for the dashboard."""
    from app.core import timeutil

    workers = store.list_workers()
    tasks = store.list_tasks()
    jobs = store.list_jobs()
    approvals = store.list_approvals()
    events = store.list_events(limit=8)
    objectives = store.list_objectives()

    now = timeutil.parse(timeutil.iso())
    online = 0
    execution_ready = 0
    for worker in workers:
        if worker.get("revoked"):
            continue
        last = timeutil.parse(worker.get("last_heartbeat_at"))
        if last is not None and now is not None and (now - last).total_seconds() <= 90:
            online += 1
        capabilities = worker.get("capabilities") or {}
        if isinstance(capabilities, dict) and capabilities.get("execution_ready"):
            execution_ready += 1

    def _status(item: dict) -> str:
        return str(item.get("status") or "").lower()

    # Paperclip jobs are the unit of work when no separate task rows exist, so
    # derive dashboard counts from jobs in that case instead of showing zeros.
    work_items = tasks if tasks else jobs
    total_work = len(work_items)
    active = sum(1 for item in work_items if _status(item) in ("queued", "leased", "running", "active", "in_progress"))
    completed = sum(1 for item in work_items if _status(item) in ("completed", "succeeded", "done"))
    blocked = sum(1 for item in work_items if _status(item) in ("blocked", "failed", "needs_human", "cancelled"))
    pending_approval = sum(1 for item in approvals if str(item.get("status") or "").lower() == "pending")

    latest_objective = objectives[-1] if objectives else None
    project_name = None
    if isinstance(latest_objective, dict):
        project_name = (
            latest_objective.get("name")
            or latest_objective.get("title")
            or latest_objective.get("objective")
        )
    if not project_name:
        # Fall back to the most recent job objective so the dashboard has a
        # mission statement even when it is driven entirely by Paperclip jobs.
        for job in sorted(jobs, key=lambda item: str(item.get("created_at") or ""), reverse=True):
            candidate = (job.get("payload") or {}).get("objective")
            if candidate:
                project_name = str(candidate)
                break

    critical = [
        {
            "id": event.get("id"),
            "at": event.get("at"),
            "severity": event.get("severity"),
            "message": event.get("message"),
        }
        for event in events
        if str(event.get("severity") or "").lower() in ("critical", "error", "warning")
    ][:5]

    return SystemInfoResponse(
        version=__import__("app").__version__,
        environment=settings.env,
        bridge_port=settings.bridge_port,
        uptime_seconds=time.monotonic() - _START_TIME,
        database_configured=settings.database_url is not None,
        worker_count=len(workers),
        task_count=len(tasks),
        job_count=len(jobs),
        project={"name": project_name, "objective": project_name, "status": None, "phase": None},
        tasks={
            "active": active,
            "completed": completed,
            "blocked": blocked,
            "total": total_work,
            "pending_approval": pending_approval,
            "pendingApproval": pending_approval,
        },
        workers={
            "online": online,
            "offline": max(0, len(workers) - online),
            "execution_ready": execution_ready,
            "executionReady": execution_ready,
            "total": len(workers),
        },
        agents={"active": None, "total": len(store.list_catalog("agent"))},
        models={"healthy": None, "degraded": None, "total": len(store.list_catalog("model"))},
        usage={"estimated_cost_usd": None, "budget_remaining_usd": None, "tokens_total": None},
        hub={"status": "ok", "version": __import__("app").__version__, "uptime_seconds": time.monotonic() - _START_TIME},
        critical_events=critical,
        updated_at=timeutil.iso(),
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