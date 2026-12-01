"""Model catalog and routing endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.auth import get_admin_principal, get_store_dep
from app.core.model_router import TASK_TYPES, get_router
from app.core.security import Principal
from app.core.store import Store

router = APIRouter(prefix="/v1", tags=["models"])


class ModelListResponse(BaseModel):
    models: list[dict]
    total: int


class RouteRequest(BaseModel):
    objective: str = Field(..., min_length=1, max_length=20000)
    task_type: str | None = Field(None, description="planning|code|review|design|docs|general")
    prefer: str | None = Field(None, description="Force an alias")


class RouteResponse(BaseModel):
    task_type: str
    alias: str
    provider: str
    model: str
    tier: str
    reason: str
    latency_ms: float | None = None
    fallbacks: list[dict] = Field(default_factory=list)


@router.get(
    "/models",
    response_model=ModelListResponse,
    summary="List all available models",
)
def list_models(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> ModelListResponse:
    """List all available models from the catalog."""
    models = store.list_catalog("model")
    return ModelListResponse(models=models, total=len(models))


@router.post(
    "/models/route",
    response_model=RouteResponse,
    summary="Preview the router's model choice for an objective",
)
def route_model(
    request: RouteRequest,
    principal: Principal = Depends(get_admin_principal),
) -> RouteResponse:
    """Return the model the router would choose, without creating a job.

    Useful for debugging routing policy and for the dashboard's "why this
    model?" explanation.
    """
    task_type = request.task_type if request.task_type in TASK_TYPES else None
    decision = get_router().select(request.objective, task_type, request.prefer)
    return RouteResponse(**decision.to_dict())


@router.get(
    "/models/router",
    summary="Router state: daily budget, latency EWMA and cooldowns",
)
def router_state(principal: Principal = Depends(get_admin_principal)) -> dict:
    """Expose router health so operators can see fast/healthy models."""
    return get_router().snapshot()
