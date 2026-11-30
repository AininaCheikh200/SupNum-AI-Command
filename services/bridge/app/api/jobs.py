"""Job management endpoints (admin view)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel

from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store, get_store
from app.api.auth import get_admin_principal, get_store_dep


router = APIRouter(prefix="/v1", tags=["jobs"])


class JobResponse(BaseModel):
    job: dict


class JobListResponse(BaseModel):
    jobs: list[dict]
    total: int


class JobActionResponse(BaseModel):
    accepted: bool
    message: str | None = None


@router.get(
    "/jobs",
    response_model=JobListResponse,
    summary="List all jobs",
)
def list_jobs(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> JobListResponse:
    """List all jobs."""
    jobs = store.list_jobs()
    return JobListResponse(jobs=jobs, total=len(jobs))


@router.get(
    "/jobs/{job_id}",
    response_model=JobResponse,
    summary="Get job by ID",
)
def get_job(
    job_id: str,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> JobResponse:
    """Get a job by ID."""
    job = store.get_job(job_id)
    if not job:
        raise ApiProblem(404, "JOB_NOT_FOUND", "Job not found")
    return JobResponse(job=job)


@router.post(
    "/jobs/{job_id}/cancel",
    response_model=JobActionResponse,
    summary="Request job cancellation",
)
def cancel_job(
    job_id: str,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> JobActionResponse:
    """Request cancellation of a job."""
    job = store.get_job(job_id)
    if not job:
        raise ApiProblem(404, "JOB_NOT_FOUND", "Job not found")

    if job.get("status") in ("completed", "failed", "cancelled"):
        return JobActionResponse(
            accepted=True,
            message=f"Job already in terminal state: {job.get('status')}",
        )

    store.update_job(job_id, cancel_requested=True)
    return JobActionResponse(
        accepted=True,
        message="Cancellation requested",
        status="cancelling",
    )


@router.post(
    "/jobs/{job_id}/retry",
    response_model=JobActionResponse,
    summary="Retry a failed or cancelled job",
)
def retry_job(
    job_id: str,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> JobActionResponse:
    """Retry a failed or cancelled job by creating a new attempt."""
    job = store.get_job(job_id)
    if not job:
        raise ApiProblem(404, "JOB_NOT_FOUND", "Job not found")

    if job.get("status") not in ("failed", "cancelled"):
        raise ApiProblem(409, "INVALID_STATE", f"Cannot retry job in state {job.get('status')}")

    import secrets
    from app.core import timeutil

    new_job_id = f"job_{secrets.token_hex(12)}"
    new_attempt = int(job.get("attempt", 1)) + 1

    store.insert_job(
        new_job_id,
        task_id=job.get("task_id"),
        payload=job.get("payload", {}),
    )
    store.update_job(
        new_job_id,
        attempt=new_attempt,
    )

    return JobActionResponse(
        accepted=True,
        message="Job retry created",
        status="queued",
    )