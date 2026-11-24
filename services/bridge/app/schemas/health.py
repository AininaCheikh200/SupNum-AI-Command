"""Pydantic response models for the bridge HTTP surface.

Phase 1 models the health endpoints only; the draft contract in
``packages/contracts/openapi.yaml`` defines the wider surface (not implemented).
"""

from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Liveness payload returned by ``GET /health``."""

    status: str
    service: str
    version: str


class ReadyResponse(BaseModel):
    """Readiness payload returned by ``GET /ready``.

    ``checks`` reports each probed dependency explicitly; an unset optional
    dependency is named, not hidden.
    """

    status: str
    service: str
    version: str
    checks: dict[str, str]
