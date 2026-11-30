"""Division catalog endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store, get_store
from app.api.auth import get_admin_principal, get_store_dep


router = APIRouter(prefix="/v1", tags=["divisions"])


class DivisionListResponse(BaseModel):
    divisions: list[dict]
    total: int


@router.get(
    "/divisions",
    response_model=DivisionListResponse,
    summary="List all divisions",
)
def list_divisions(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> DivisionListResponse:
    """List all divisions from the catalog."""
    divisions = store.list_catalog("division")
    return DivisionListResponse(divisions=divisions, total=len(divisions))