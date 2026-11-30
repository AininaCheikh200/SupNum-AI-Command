"""Authentication and authorization dependencies for the bridge."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request

from app.core.config import get_settings
from app.core.errors import ApiProblem
from app.core.security import (
    Principal,
    claims_match,
    decode_claims,
    hash_token,
    has_capability,
    require_capability,
)
from app.core.store import Store, get_store


def get_store_dep() -> Store:
    """FastAPI dependency for the SQLite store."""
    return get_store()


async def get_current_principal(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    store: Store = Depends(get_store_dep),
) -> Principal:
    """Extract and validate a bearer token from the Authorization header."""
    if not authorization:
        raise ApiProblem(401, "UNAUTHORIZED", "Missing Authorization header")
    if not authorization.startswith("Bearer "):
        raise ApiProblem(401, "UNAUTHORIZED", "Authorization header must be Bearer token")

    token = authorization[7:]  # strip "Bearer "
    token_hash = hash_token(token)

    record = store.token_record(token)
    if record is None:
        raise ApiProblem(401, "UNAUTHORIZED", "Invalid or unknown bearer token")
    if record.get("revoked"):
        raise ApiProblem(401, "UNAUTHORIZED", "Token has been revoked")

    # Verify embedded claims match the stored record
    if not claims_match(token, record):
        raise ApiProblem(401, "UNAUTHORIZED", "Token claims do not match server record")

    claims = decode_claims(token)
    if claims is None:
        # Opaque operator token: roles/caps stored server-side only
        roles = frozenset(json.loads(record.get("roles_json") or "[]"))
        caps = frozenset(json.loads(record.get("caps_json") or "[]"))
    else:
        roles = frozenset(claims.get("roles") or [])
        caps = frozenset(claims.get("caps") or [])

    return Principal(
        subject=record["subject"],
        kind=record["kind"],
        worker_id=record.get("worker_id"),
        roles=roles,
        caps=caps,
        token_hash=token_hash,
    )


async def get_worker_principal(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    store: Store = Depends(get_store_dep),
) -> Principal:
    """Extract and validate a worker bearer token (kind=worker)."""
    principal = await get_current_principal(request, authorization, store)
    if principal.kind != "worker":
        raise ApiProblem(403, "FORBIDDEN", "Worker credential required")
    return principal


async def get_admin_principal(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    store: Store = Depends(get_store_dep),
) -> Principal:
    """Extract and validate an admin bearer token (kind=admin with admin role)."""
    principal = await get_current_principal(request, authorization, store)
    if principal.kind != "admin" or not (principal.roles & {"admin", "captain"}):
        raise ApiProblem(403, "FORBIDDEN", "Admin credential required")
    return principal


def require_worker_capability(capability: str):
    """Dependency factory for endpoints requiring a specific worker capability."""
    async def checker(principal: Principal = Depends(get_worker_principal)) -> Principal:
        require_capability(principal, capability)
        return principal
    return Depends(checker)


def require_admin_capability(capability: str):
    """Dependency factory for endpoints requiring a specific admin capability."""
    async def checker(principal: Principal = Depends(get_admin_principal)) -> Principal:
        require_capability(principal, capability)
        return principal
    return Depends(checker)

# Need to import json
import json