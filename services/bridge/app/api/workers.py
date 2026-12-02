"""Worker protocol endpoints: heartbeat, lease, job lifecycle."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, Field

from app.api.auth import get_store_dep, get_worker_principal
from app.core.config import get_settings
from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store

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
    # Worker-daemon compatible progress fields
    phase: str | None = None
    message: str | None = None
    percent: int | None = None
    lease_token: str | None = None
    idempotency_key: str | None = None


class JobActionResponse(BaseModel):
    accepted: bool
    message: str | None = None
    status: str | None = None
    lease_expires_at: str | None = None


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

    # Map the stored state to the worker daemon's protocol vocabulary
    # (active | pause | drain | revoke). "paused" is *not* a valid value there.
    stored_state = worker.get("desired_state", "active")
    desired_state = {
        "paused": "pause",
        "draining": "drain",
        "revoked": "revoke",
    }.get(stored_state, stored_state)
    if desired_state not in ("active", "pause", "drain", "revoke"):
        desired_state = "active"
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


def _worker_job_payload(job: dict) -> dict:
    """Shape a stored job into the worker daemon's Job contract.

    The worker validates every field (`protocol.Job.from_dict`), so the bridge
    must emit a complete object rather than a loose payload dict.
    """
    payload = job.get("payload") or {}
    context = payload.get("context", "")
    if not isinstance(context, str):
        context = json.dumps(context, ensure_ascii=False)
    execution = payload.get("execution")
    if not isinstance(execution, dict) or not execution.get("mode"):
        execution = {
            "mode": "local",
            "command": ["python", "-c", "print('supnum job acknowledged')"],
        }
    return {
        "job_id": job["id"],
        "task_id": str(job.get("task_id") or job["id"]),
        "attempt": int(job.get("attempt") or 1),
        "idempotency_key": str(job.get("completion_key") or f"{job['id']}:1"),
        "objective": str(payload.get("objective") or "Untitled SUPNUM job"),
        "execution": execution,
        "agent_role": str(payload.get("agent_role") or "unassigned"),
        "context": context,
        "acceptance_criteria": list(payload.get("acceptance_criteria") or []),
        "repository": payload.get("repository") or {},
        "allowed_tools": list(payload.get("allowed_tools") or []),
        "allowed_network": list(payload.get("allowed_network") or []),
        "time_limit_seconds": int(payload.get("time_limit_seconds") or 1800),
        "model_alias": payload.get("model_alias"),
        "resource_limits": payload.get("resource_limits") or {},
    }


@router.get(
    "/jobs/next",
    summary="Worker-daemon compatible poll (returns job + lease, or 204)",
)
def worker_next_job_compat(
    timeout_seconds: int = 0,
    principal: Principal = Depends(get_worker_principal),
    store: Store = Depends(get_store_dep),
) -> Response:
    """Poll for the next job using the worker daemon's native wire shape.

    Returns ``204 No Content`` when no work is available, or
    ``{"job": {...}, "lease": {"token", "expires_at"}}``.
    """
    worker_id = principal.worker_id
    if not worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Worker ID not associated with credential")

    import secrets

    from app.core import timeutil

    worker = store.get_worker(worker_id)
    if worker and worker.get("desired_state") in ("paused", "revoke"):
        return Response(status_code=204)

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
        return Response(status_code=204)

    job = store._job_dict(row)
    lease_token = secrets.token_hex(16)
    lease_expires_at = timeutil.in_seconds(get_settings().lease_seconds)

    store.update_job(
        job["id"],
        status="leased",
        worker_id=worker_id,
        lease_hash=lease_token,
        lease_expires_at=lease_expires_at,
    )
    store.update_worker(worker_id, current_job_id=job["id"], status="busy")

    body = {
        "job": _worker_job_payload(job),
        "lease": {"token": lease_token, "expires_at": lease_expires_at},
        "job_id": job["id"],
    }
    return Response(
        content=json.dumps(body),
        media_type="application/json",
        status_code=200,
    )


@router.get(
    "/me",
    summary="Current worker profile",
)
def worker_me(
    principal: Principal = Depends(get_worker_principal),
    store: Store = Depends(get_store_dep),
) -> dict:
    """Return the authenticated worker's record."""
    worker_id = principal.worker_id
    if not worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Worker ID not associated with credential")
    worker = store.get_worker(worker_id)
    if not worker:
        raise ApiProblem(404, "WORKER_NOT_FOUND", "Worker record not found")
    return {"worker": worker}


@router.post(
    "/revoke",
    summary="Worker self-revocation",
)
def worker_self_revoke(
    principal: Principal = Depends(get_worker_principal),
    store: Store = Depends(get_store_dep),
) -> JobActionResponse:
    """Revoke the calling worker's own credential (used by `supnum-worker revoke`)."""
    worker_id = principal.worker_id
    if not worker_id:
        raise ApiProblem(403, "FORBIDDEN", "Worker ID not associated with credential")
    store.update_worker(worker_id, revoked=True, desired_state="revoke", status="revoked")
    revoked = store.revoke_worker_tokens(worker_id)
    return JobActionResponse(accepted=True, message=f"Worker revoked ({revoked} token(s))")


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

    import secrets

    from app.core import timeutil

    # Extend the existing lease. Do NOT rotate the token: the worker keeps using
    # the one it already holds, and rotating it would invalidate its next
    # progress/complete call.
    lease_token = job.get("lease_hash") or secrets.token_hex(16)
    new_lease_expires = timeutil.in_seconds(get_settings().lease_seconds)

    store.update_job(
        job_id,
        lease_hash=lease_token,
        lease_expires_at=new_lease_expires,
        status="running",
    )

    return JobActionResponse(
        accepted=True,
        message="Lease renewed",
        status="running",
        lease_expires_at=new_lease_expires,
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

    progress = dict(request.progress or {})
    if request.phase is not None:
        progress.setdefault("phase", request.phase)
    if request.message is not None:
        progress.setdefault("message", request.message)
    if request.percent is not None:
        progress.setdefault("percent", max(0, min(100, int(request.percent))))

    existing_progress = job.get("progress", [])
    if not isinstance(existing_progress, list):
        existing_progress = []

    # Append progress event
    from app.core import timeutil
    existing_progress.append({
        "at": timeutil.iso(),
        **progress,
    })
    # Bound the event list so a long job cannot grow the row without limit.
    existing_progress = existing_progress[-200:]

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

    import secrets

    from app.core import timeutil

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