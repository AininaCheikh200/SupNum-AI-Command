"""Agent catalog endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store, get_store
from app.api.auth import get_admin_principal, get_store_dep


router = APIRouter(prefix="/v1", tags=["agents"])


class AgentListResponse(BaseModel):
    agents: list[dict]
    total: int


@router.get(
    "/agents",
    response_model=AgentListResponse,
    summary="List all agent definitions",
)
def list_agents(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> AgentListResponse:
    """List all agent definitions from the catalog."""
    agents = store.list_catalog("agent")
    return AgentListResponse(agents=agents, total=len(agents))