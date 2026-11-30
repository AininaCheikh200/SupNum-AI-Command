"""Usage reporting endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store, get_store
from app.api.auth import get_admin_principal, get_store_dep


router = APIRouter(prefix="/v1", tags=["usage"])


class UsageResponse(BaseModel):
    usage: dict


@router.get(
    "/usage",
    response_model=UsageResponse,
    summary="Get usage statistics",
)
def get_usage(
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> UsageResponse:
    """Get usage statistics (placeholder)."""
    # In Phase 2, this would query LiteLLM usage data
    usage_data = {
        "rows": [],
        "total_tokens": 0,
        "total_cost_usd": 0.0,
    }
    return UsageResponse(usage=usage_data)