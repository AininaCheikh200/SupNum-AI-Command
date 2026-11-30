"""Objective submission endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store, get_store
from app.api.auth import get_admin_principal, get_store_dep


router = APIRouter(prefix="/v1", tags=["objectives"])


class ObjectiveCreate(BaseModel):
    data: dict


class ObjectiveResponse(BaseModel):
    objective: dict


@router.post(
    "/objectives",
    response_model=ObjectiveResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new objective",
)
def create_objective(
    request: ObjectiveCreate,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> ObjectiveResponse:
    """Submit a new high-level objective for planning."""
    import secrets
    from app.core import timeutil

    objective_id = f"obj_{secrets.token_hex(12)}"
    store.insert_objective(objective_id, request.data)

    # Also emit an event
    store.insert_event(
        message="New objective submitted",
        severity="info",
        event_type="objective_created",
        actor=principal.subject,
        objective_id=objective_id,
    )

    objective_data = store.list_objectives()
    objective = next((o for o in objective_data if o.get("id") == objective_id), None)
    if objective is None:
        objective = {"id": objective_id, **request.data}

    return ObjectiveResponse(objective=objective)