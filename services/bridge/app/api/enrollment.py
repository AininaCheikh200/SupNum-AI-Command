"""Worker enrollment endpoint."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, Header, status
from pydantic import BaseModel, ConfigDict, Field

from app.core import timeutil
from app.core.config import get_settings
from app.core.errors import ApiProblem
from app.core.security import hash_token
from app.core.store import Store, get_store

router = APIRouter(prefix="/v1/workers", tags=["enrollment"])


class EnrollmentRequest(BaseModel):
    """Enrollment payload.

    Accepts both the nested ``profile`` form and the worker daemon's flat form
    (``name``/``hostname``/``os``/... at the top level), so the real daemon and
    the generated client can both enroll against the same endpoint.
    """

    model_config = ConfigDict(extra="allow")

    enrollment_token: str | None = Field(default=None, description="One-time enrollment token")
    profile: dict = Field(
        default_factory=dict,
        description="Worker profile: name, hostname, os, os_version, architecture, daemon_version, capabilities",
    )

    def resolved_profile(self) -> dict:
        profile = dict(self.profile or {})
        for key in (
            "name",
            "hostname",
            "os",
            "os_version",
            "architecture",
            "daemon_version",
            "capabilities",
            "labels",
        ):
            value = (self.model_extra or {}).get(key)
            if value is not None and key not in profile:
                profile[key] = value
        return profile


class EnrollmentResponse(BaseModel):
    credential: str
    worker_id: str
    heartbeat_interval_seconds: int
    poll_interval_seconds: int
    lease_seconds: int
    hub_time: str | None = None
    credential_expires_at: str | None = None


@router.post(
    "/enroll",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Enroll a worker and receive a long-lived credential",
)
def enroll_worker(
    request: EnrollmentRequest,
    x_enrollment_token: str | None = Header(default=None, alias="X-Enrollment-Token"),
    store: Store = Depends(get_store),
    settings=Depends(get_settings),
) -> EnrollmentResponse:
    """Consume an enrollment token and issue a worker credential.

    The token may be supplied in the JSON body or the ``X-Enrollment-Token``
    header (the worker daemon sends both). It is single-use: a reused token is
    rejected with 401.
    """
    token = (request.enrollment_token or x_enrollment_token or "").strip()
    if not token:
        raise ApiProblem(422, "VALIDATION_ERROR", "enrollment_token is required")

    label = store.consume_enrollment_token(token)
    if label is None:
        raise ApiProblem(401, "INVALID_ENROLLMENT_TOKEN", "Enrollment token invalid, expired, or already used")

    worker_id = f"w_{secrets.token_hex(12)}"
    # Store-backed issue_token persists the hash; without the token row every
    # subsequent worker request would be rejected as an unknown credential.
    credential = store.issue_token(
        subject=f"worker:{worker_id}",
        kind="worker",
        roles=("worker",),
        caps=("jobs:lease", "jobs:renew", "jobs:progress", "jobs:complete", "jobs:fail"),
    )
    credential_hash = hash_token(credential)

    store.insert_worker(worker_id, credential_hash=credential_hash, profile=request.resolved_profile())

    return EnrollmentResponse(
        credential=credential,
        worker_id=worker_id,
        heartbeat_interval_seconds=settings.heartbeat_interval_seconds,
        poll_interval_seconds=settings.poll_interval_seconds,
        lease_seconds=settings.lease_seconds,
        hub_time=timeutil.iso(),
        credential_expires_at=None,
    )
