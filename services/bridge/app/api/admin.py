"""Admin endpoints for worker management."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.auth import get_admin_principal, get_store_dep
from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store

router = APIRouter(prefix="/v1/admin", tags=["admin"])


class WorkerListResponse(BaseModel):
    workers: list[dict]
    total: int


class WorkerDetailResponse(BaseModel):
    worker: dict


class AdminActionResponse(BaseModel):
    accepted: bool
    message: str | None = None


class EnrollmentTokenRequest(BaseModel):
    label: str = "worker"


class EnrollmentTokenResponse(BaseModel):
    token: str
    label: str
    note: str = "Single-use. Shown once; the bridge stores only a hash."


@router.post(
    "/enrollment-tokens",
    response_model=EnrollmentTokenResponse,
    summary="Mint a single-use worker enrollment token",
)
def create_enrollment_token(
    request: EnrollmentTokenRequest,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> EnrollmentTokenResponse:
    """Create a one-time enrollment token for a new worker.

    The bootstrap token from the environment is single-use; use this endpoint to
    add more workers (e.g. a second laptop for the live test). The raw token is
    returned once and only its hash is stored.
    """
    token = store.create_enrollment_token(label=request.label or "worker")
    store.insert_event(
        message=f"Enrollment token created ({request.label})",
        severity="info",
        event_type="enrollment_token_created",
        actor=principal.subject,
    )
    return EnrollmentTokenResponse(token=token, label=request.label)


@router.get(
    "/workers",
    response_model=WorkerListResponse,
    summary="List all enrolled workers",
)
def list_workers(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> WorkerListResponse:
    """List all workers with their current state."""
    workers = store.list_workers()
    return WorkerListResponse(workers=workers, total=len(workers))


@router.get(
    "/workers/{worker_id}",
    response_model=WorkerDetailResponse,
    summary="Get detailed worker information",
)
def get_worker(
    worker_id: str,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> WorkerDetailResponse:
    """Get detailed information about a specific worker."""
    worker = store.get_worker(worker_id)
    if not worker:
        raise ApiProblem(404, "WORKER_NOT_FOUND", "Worker not found")
    return WorkerDetailResponse(worker=worker)


@router.post(
    "/workers/{worker_id}/pause",
    response_model=AdminActionResponse,
    summary="Pause a worker (set desired_state to paused)",
)
def pause_worker(
    worker_id: str,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> AdminActionResponse:
    """Pause a worker — it will stop receiving new jobs but keep its credential."""
    worker = store.get_worker(worker_id)
    if not worker:
        raise ApiProblem(404, "WORKER_NOT_FOUND", "Worker not found")

    if worker.get("desired_state") == "paused":
        return AdminActionResponse(accepted=True, message="Already paused")

    store.update_worker(worker_id, desired_state="paused")
    return AdminActionResponse(accepted=True, message="Worker paused")


@router.post(
    "/workers/{worker_id}/revoke",
    response_model=AdminActionResponse,
    summary="Revoke a worker credential permanently",
)
def revoke_worker(
    worker_id: str,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> AdminActionResponse:
    """Revoke a worker's credential — irreversible, requires re-enrollment."""
    worker = store.get_worker(worker_id)
    if not worker:
        raise ApiProblem(404, "WORKER_NOT_FOUND", "Worker not found")

    if worker.get("revoked"):
        return AdminActionResponse(accepted=True, message="Already revoked")


    # Mark worker as revoked
    store.update_worker(worker_id, revoked=True, desired_state="revoke", status="revoked")

    # Revoke all associated tokens
    revoked_count = store.revoke_worker_tokens(worker_id)

    return AdminActionResponse(
        accepted=True,
        message=f"Worker revoked ({revoked_count} token(s) invalidated)",
    )