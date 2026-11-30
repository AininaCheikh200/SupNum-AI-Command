"""Worker enrollment endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.errors import ApiProblem
from app.core.security import hash_token, issue_token
from app.core.store import Store, get_store


router = APIRouter(prefix="/v1/workers", tags=["enrollment"])


class EnrollmentRequest(BaseModel):
    enrollment_token: str = Field(..., description="One-time enrollment token")
    profile: dict = Field(
        default_factory=dict,
        description="Worker profile: name, hostname, os, os_version, architecture, daemon_version, capabilities",
    )


class EnrollmentResponse(BaseModel):
    credential: str
    worker_id: str
    heartbeat_interval_seconds: int
    poll_interval_seconds: int
    lease_seconds: int


@router.post(
    "/enroll",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Enroll a worker and receive a long-lived credential",
)
def enroll_worker(
    request: EnrollmentRequest,
    store: Store = Depends(get_store),
    settings = Depends(get_settings),
) -> EnrollmentResponse:
    """Consume an enrollment token and issue a worker credential.

    The enrollment token is single-use; on success a JWT-like credential is
    returned containing the worker's roles and capabilities. The credential
    must be presented as a Bearer token on all subsequent worker endpoints.
    """
    # Atomically consume the enrollment token
    label = store.consume_enrollment_token(request.enrollment_token)
    if label is None:
        raise ApiProblem(401, "INVALID_ENROLLMENT_TOKEN", "Enrollment token invalid, expired, or already used")

    # Generate a new worker ID and credential
    import secrets
    worker_id = f"w_{secrets.token_hex(12)}"
    credential = issue_token(
        subject=f"worker:{worker_id}",
        kind="worker",
        roles=("worker",),
        caps=("jobs:lease", "jobs:renew", "jobs:progress", "jobs:complete", "jobs:fail"),
    )
    credential_hash = hash_token(credential)

    # Persist worker record
    store.insert_worker(worker_id, credential_hash=credential_hash, profile=request.profile)

    return EnrollmentResponse(
        credential=credential,
        worker_id=worker_id,
        heartbeat_interval_seconds=settings.heartbeat_interval_seconds,
        poll_interval_seconds=settings.poll_interval_seconds,
        lease_seconds=settings.lease_seconds,
    )