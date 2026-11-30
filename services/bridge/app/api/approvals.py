"""Approval management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store, get_store
from app.api.auth import get_admin_principal, get_store_dep


router = APIRouter(prefix="/v1", tags=["approvals"])


class ApprovalDecisionRequest(BaseModel):
    decision: str  # "approve" | "reject"
    reason: str | None = None


class ApprovalResponse(BaseModel):
    approval: dict


class ApprovalListResponse(BaseModel):
    approvals: list[dict]
    total: int


class ApprovalDecisionResponse(BaseModel):
    accepted: bool
    message: str | None = None


@router.get(
    "/approvals",
    response_model=ApprovalListResponse,
    summary="List all approvals",
)
def list_approvals(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> ApprovalListResponse:
    """List all approval requests."""
    approvals = store.list_approvals()
    return ApprovalListResponse(approvals=approvals, total=len(approvals))


@router.post(
    "/approvals/{approval_id}/decision",
    response_model=ApprovalDecisionResponse,
    summary="Record a decision on an approval",
)
def decide_approval(
    approval_id: str,
    request: ApprovalDecisionRequest,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> ApprovalDecisionResponse:
    """Record an approve/reject decision on an approval request."""
    approval = store.get_approval(approval_id)
    if not approval:
        raise ApiProblem(404, "APPROVAL_NOT_FOUND", "Approval not found")

    if approval.get("status") != "pending":
        raise ApiProblem(409, "INVALID_STATE", f"Approval already {approval.get('status')}")

    decision = request.decision.lower()
    if decision not in ("approve", "reject"):
        raise ApiProblem(400, "INVALID_DECISION", "Decision must be 'approve' or 'reject'")

    new_status = "approved" if decision == "approve" else "rejected"
    store.upsert_approval(
        approval_id,
        {**approval, "decision": decision, "reason": request.reason},
        new_status,
    )

    return ApprovalDecisionResponse(
        accepted=True,
        message=f"Approval {new_status}",
    )