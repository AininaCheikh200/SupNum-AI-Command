"""Admin endpoints for worker management."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store, get_store
from app.api.auth import get_admin_principal, get_store_dep


router = APIRouter(prefix="/v1/admin", tags=["admin"])


class WorkerListResponse(BaseModel):
    workers: list[dict]
    total: int


class WorkerDetailResponse(BaseModel):
    worker: dict


class AdminActionResponse(BaseModel):
    accepted: bool
    message: str | None = None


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

    from app.core import timeutil

    # Mark worker as revoked
    store.update_worker(worker_id, revoked=True, desired_state="revoke", status="revoked")

    # Revoke all associated tokens
    revoked_count = store.revoke_worker_tokens(worker_id)

    return AdminActionResponse(
        accepted=True,
        message=f"Worker revoked ({revoked_count} token(s) invalidated)",
    )