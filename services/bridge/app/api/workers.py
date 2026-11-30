"""Worker protocol endpoints: heartbeat, lease, job lifecycle."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from typing import Annotated, Optional

from app.core.config import get_settings
from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store, get_store
from app.api.auth import get_worker_principal, get_store_dep


router = APIRouter(prefix="/v1/workers", tags=["workers"])


# ---------- Models ----------

class HeartbeatRequest(BaseModel):
    status: str = Field(default="online", description="Worker status: online, busy, offline")
    report: dict = Field(default_factory=dict, description="Worker self-reported status")
    current_job_id: str | None = None


class HeartbeatResponse(BaseModel):
    desired_state: str = Field(default="active", description="Desired state: active, paused, revoke")
    config: dict = Field(default_factory=dict, description="Configuration overrides from server")
    server_time: str


class NextJobResponse(BaseModel):
    job_id: str
    task_id: str | None
    payload: dict
    lease_expires_at: str
    lease_hash: str


class JobActionRequest(BaseModel):
    progress: dict | None = None
    result: dict | None = None
    failure: dict | None = None
    ack: bool | None = None


class JobActionResponse(BaseModel):
    accepted: bool
    message: str | None = None
    status: str | None = None


# ---------- Heartbeat ----------

@router.post(
    "/heartbeat",
    response_model=HeartbeatResponse,
    summary="Worker heartbeat — returns desired state and config",
)
def worker_heartbeat(
    request: HeartbeatRequest,
    principal: Principal = Depends(get_worker_principal),
    store: Store = Depends(get_store_dep),
) -> HeartbeatResponse:
    """Receive a worker heartbeat and return desired state/config.

    The worker must present its credential as a Bearer token. The response
    includes the desired state (active/paused/revoke) and any configuration
    overrides the hub wants to apply.
    """
    worker_id = principal.worker_id
    if not worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Worker ID not associated with credential")

    import secrets
    from app.core import timeutil

    # Update worker status and last heartbeat
    store.update_worker(
        worker_id,
        status=request.status,
        report=request.report,
        last_heartbeat_at=timeutil.iso(),
        current_job_id=request.current_job_id,
    )

    worker = store.get_worker(worker_id)
    if not worker:
        raise ApiProblem(404, "WORKER_NOT_FOUND", "Worker record not found")

    # Check if worker was revoked
    if worker.get("revoked"):
        return HeartbeatResponse(
            desired_state="revoke",
            config={},
            server_time=timeutil.iso(),
        )

    # Return desired state from worker record
    desired_state = worker.get("desired_state", "active")
    return HeartbeatResponse(
        desired_state=desired_state,
        config={},  # Could include config overrides in the future
        server_time=timeutil.iso(),
    )


# ---------- Next Job (lease) ----------

@router.get(
    "/next-job",
    response_model=NextJobResponse | None,
    status_code=status.HTTP_200_OK,
    summary="Poll for the next available job lease",
)
def worker_next_job(
    principal: Principal = Depends(get_worker_principal),
    store: Store = Depends(get_store_dep),
) -> NextJobResponse | None:
    """Get the next available job for this worker.

    Returns 204 No Content when no work is available. Otherwise returns
    a job with a lease_hash and lease_expires_at.
    """
    worker_id = principal.worker_id
    if not worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Worker ID not associated with credential")

    import secrets
    from app.core import timeutil

    # Find a queued job (not assigned to any worker, or assigned to this worker)
    with store.transaction() as conn:
        row = conn.execute(
            """
            SELECT * FROM jobs
            WHERE status = 'queued'
              AND (worker_id IS NULL OR worker_id = ?)
            ORDER BY created_at, id
            LIMIT 1
            """,
            (worker_id,),
        ).fetchone()

    if not row:
        return None

    job = store._job_dict(row)
    lease_hash = secrets.token_hex(16)
    lease_expires_at = timeutil.in_seconds(get_settings().lease_seconds)

    # Assign job to this worker with lease
    store.update_job(
        job["id"],
        status="leased",
        worker_id=worker_id,
        lease_hash=lease_hash,
        lease_expires_at=lease_expires_at,
    )

    # Update worker current job
    store.update_worker(worker_id, current_job_id=job["id"], status="busy")

    return NextJobResponse(
        job_id=job["id"],
        task_id=job.get("task_id"),
        payload=job["payload"],
        lease_expires_at=lease_expires_at,
        lease_hash=lease_hash,
    )


# ---------- Job Actions (separate paths, not nested keys) ----------

@router.post(
    "/jobs/{job_id}/renew",
    response_model=JobActionResponse,
    summary="Renew the lease on a job",
)
def renew_job(
    job_id: str,
    principal: Principal = Depends(get_worker_principal),
    store: Store = Depends(get_store_dep),
) -> JobActionResponse:
    """Extend the lease on the current job."""
    worker_id = principal.worker_id
    if not worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Worker ID not associated with credential")

    job = store.get_job(job_id)
    if not job:
        raise ApiProblem(404, "JOB_NOT_FOUND", "Job not found")
    if job.get("worker_id") != worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Job not leased by this worker")
    if job.get("status") not in ("leased", "running"):
        raise ApiProblem(409, "INVALID_STATE", f"Cannot renew job in state {job.get('status')}")

    from app.core import timeutil
    import secrets

    new_lease_hash = secrets.token_hex(16)
    new_lease_expires = timeutil.in_seconds(get_settings().lease_seconds)

    store.update_job(
        job_id,
        lease_hash=new_lease_hash,
        lease_expires_at=new_lease_expires,
        status="running",
    )

    return JobActionResponse(
        accepted=True,
        message="Lease renewed",
        status="running",
    )


@router.post(
    "/jobs/{job_id}/progress",
    response_model=JobActionResponse,
    summary="Report job progress",
)
def report_progress(
    job_id: str,
    request: JobActionRequest,
    principal: Principal = Depends(get_worker_principal),
    store: Store = Depends(get_store_dep),
) -> JobActionResponse:
    """Report progress on a running job (idempotent per attempt)."""
    worker_id = principal.worker_id
    if not worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Worker ID not associated with credential")

    job = store.get_job(job_id)
    if not job:
        raise ApiProblem(404, "JOB_NOT_FOUND", "Job not found")
    if job.get("worker_id") != worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Job not leased by this worker")
    if job.get("status") not in ("leased", "running"):
        raise ApiProblem(409, "INVALID_STATE", f"Cannot report progress on job in state {job.get('status')}")

    progress = request.progress or {}
    existing_progress = job.get("progress", [])
    if not isinstance(existing_progress, list):
        existing_progress = []

    # Append progress event
    from app.core import timeutil
    existing_progress.append({
        "at": timeutil.iso(),
        **progress,
    })

    store.update_job(job_id, progress=existing_progress, status="running")

    return JobActionResponse(
        accepted=True,
        message="Progress recorded",
        status="running",
    )


@router.post(
    "/jobs/{job_id}/complete",
    response_model=JobActionResponse,
    summary="Complete a job successfully",
)
def complete_job(
    job_id: str,
    request: JobActionRequest,
    principal: Principal = Depends(get_worker_principal),
    store: Store = Depends(get_store_dep),
) -> JobActionResponse:
    """Mark a job as completed with a result (idempotent)."""
    worker_id = principal.worker_id
    if not worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Worker ID not associated with credential")

    job = store.get_job(job_id)
    if not job:
        raise ApiProblem(404, "JOB_NOT_FOUND", "Job not found")
    if job.get("worker_id") != worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Job not leased by this worker")

    # Idempotent: if already completed, accept
    if job.get("status") == "completed":
        return JobActionResponse(
            accepted=True,
            message="Already completed",
            status="completed",
        )

    if job.get("status") not in ("leased", "running"):
        raise ApiProblem(409, "INVALID_STATE", f"Cannot complete job in state {job.get('status')}")

    from app.core import timeutil
    import secrets

    result = request.result or {}
    completion_key = secrets.token_hex(16)

    store.update_job(
        job_id,
        status="completed",
        result=result,
        completion_key=completion_key,
        finished_at=timeutil.iso(),
    )
    store.update_worker(worker_id, current_job_id=None, status="online")

    return JobActionResponse(
        accepted=True,
        message="Job completed",
        status="completed",
    )


@router.post(
    "/jobs/{job_id}/fail",
    response_model=JobActionResponse,
    summary="Report job failure",
)
def fail_job(
    job_id: str,
    request: JobActionRequest,
    principal: Principal = Depends(get_worker_principal),
    store: Store = Depends(get_store_dep),
) -> JobActionResponse:
    """Mark a job as failed with a failure reason (idempotent)."""
    worker_id = principal.worker_id
    if not worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Worker ID not associated with credential")

    job = store.get_job(job_id)
    if not job:
        raise ApiProblem(404, "JOB_NOT_FOUND", "Job not found")
    if job.get("worker_id") != worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Job not leased by this worker")

    # Idempotent: if already failed, accept
    if job.get("status") == "failed":
        return JobActionResponse(
            accepted=True,
            message="Already failed",
            status="failed",
        )

    if job.get("status") not in ("leased", "running"):
        raise ApiProblem(409, "INVALID_STATE", f"Cannot fail job in state {job.get('status')}")

    from app.core import timeutil

    failure = request.failure or {"message": "Job failed without detail"}

    store.update_job(
        job_id,
        status="failed",
        failure=failure,
        finished_at=timeutil.iso(),
    )
    store.update_worker(worker_id, current_job_id=None, status="online")

    return JobActionResponse(
        accepted=True,
        message="Job failed",
        status="failed",
    )


@router.post(
    "/jobs/{job_id}/cancel-ack",
    response_model=JobActionResponse,
    summary="Acknowledge job cancellation",
)
def acknowledge_cancel(
    job_id: str,
    principal: Principal = Depends(get_worker_principal),
    store: Store = Depends(get_store_dep),
) -> JobActionResponse:
    """Acknowledge that the worker received a cancellation request."""
    worker_id = principal.worker_id
    if not worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Worker ID not associated with credential")

    job = store.get_job(job_id)
    if not job:
        raise ApiProblem(404, "JOB_NOT_FOUND", "Job not found")
    if job.get("worker_id") != worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Job not leased by this worker")

    if not job.get("cancel_requested"):
        raise ApiProblem(409, "INVALID_STATE", "No cancellation requested for this job")

    if job.get("cancel_acked"):
        return JobActionResponse(
            accepted=True,
            message="Already acknowledged",
            status=job.get("status"),
        )

    from app.core import timeutil

    store.update_job(
        job_id,
        cancel_acked=True,
        finished_at=timeutil.iso(),
    )
    store.update_worker(worker_id, current_job_id=None, status="online")

    return JobActionResponse(
        accepted=True,
        message="Cancellation acknowledged",
        status="cancelled",
    )