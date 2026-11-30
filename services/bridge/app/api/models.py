"""Model catalog endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store, get_store
from app.api.auth import get_admin_principal, get_store_dep


router = APIRouter(prefix="/v1", tags=["models"])


class ModelListResponse(BaseModel):
    models: list[dict]
    total: int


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