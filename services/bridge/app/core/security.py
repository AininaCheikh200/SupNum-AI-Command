"""Token creation, hashing and capability checks.

Stored tokens are SHA-256 hashes only. Issued tokens carry their claims in a
base64url segment so a token is self-describing; the same claims are stored next
to the hash and are compared at authentication time, so tampering with the
segment makes the hash unknown (401). Operator bootstrap tokens may be plain
opaque secrets whose claims live only in the token table.

No token value is ever logged; :func:`redact` is available for any diagnostic
message that might otherwise include a secret.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import secrets
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from app.core.errors import ApiProblem

TOKEN_PREFIX = "sup1."
ADMIN_ROLES = frozenset({"admin", "captain"})
_REDACTED = "***redacted***"
_SECRET_RE = re.compile(
    r"(?i)(authorization|credential|enrollment_token|lease_token|token|secret|password)(\s*[:=]\s*)([^\s,;}\"']+)"
)


@dataclass(frozen=True, slots=True)
class Principal:
    """Authenticated caller derived from a token record."""

    subject: str
    kind: str
    worker_id: str | None
    roles: frozenset[str]
    caps: frozenset[str]
    token_hash: str

    def has_capability(self, capability: str) -> bool:
        return has_capability(self, capability)


def hash_token(token: str) -> str:
    """Hash a bearer token with SHA-256 (never store the raw value)."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def redact(value: Any) -> str:
    """Remove credential-looking values from a diagnostic string."""
    text = str(value)
    return _SECRET_RE.sub(lambda match: match.group(1) + match.group(2) + _REDACTED, text)


def issue_token(
    subject: str,
    *,
    kind: str = "admin",
    roles: Iterable[str] = (),
    caps: Iterable[str] = (),
) -> str:
    """Create a self-describing bearer token (returned once to the caller)."""
    claims: dict[str, Any] = {
        "v": 1,
        "sub": subject,
        "kind": kind,
        "roles": sorted(set(roles)),
        "caps": sorted(set(caps)),
        "nonce": secrets.token_urlsafe(16),
    }
    encoded = base64.urlsafe_b64encode(
        json.dumps(claims, separators=(",", ":"), sort_keys=True).encode("utf-8")
    ).decode("ascii").rstrip("=")
    return f"{TOKEN_PREFIX}{encoded}"


def decode_claims(token: str) -> dict[str, Any] | None:
    """Return embedded claims for an issued token, or ``None`` for opaque ones.

    Malformed issued tokens are rejected by the caller as invalid credentials.
    """
    if not token.startswith(TOKEN_PREFIX):
        return None
    raw = token[len(TOKEN_PREFIX) :]
    try:
        padded = raw + "=" * (-len(raw) % 4)
        claims = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
    except (ValueError, UnicodeDecodeError, TypeError):
        raise ApiProblem(401, "INVALID_TOKEN", "Invalid bearer credential") from None
    if not isinstance(claims, dict) or claims.get("v") != 1:
        raise ApiProblem(401, "INVALID_TOKEN", "Invalid bearer credential")
    for key in ("sub", "kind"):
        if not isinstance(claims.get(key), str) or not claims[key]:
            raise ApiProblem(401, "INVALID_TOKEN", "Invalid bearer credential")
    for key in ("roles", "caps"):
        value = claims.get(key)
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ApiProblem(401, "INVALID_TOKEN", "Invalid bearer credential")
    return claims


def claims_match(token: str, record: dict[str, Any]) -> bool:
    """Check embedded claims against the stored token record."""
    claims = decode_claims(token)
    if claims is None:
        # Opaque operator token: claims are server-side only, nothing to verify here
        # The token hash already matched in get_current_principal
        return True
    return (
        claims["sub"] == record.get("subject")
        and claims["kind"] == record.get("kind")
        and set(claims["roles"]) == set(json.loads(record.get("roles_json") or "[]"))
        and set(claims["caps"]) == set(json.loads(record.get("caps_json") or "[]"))
    )


def has_capability(principal: Principal, capability: str) -> bool:
    """Capability check used by privileged endpoints.

    A distinct capability OR a privileged role (``admin``/``captain``) is
    required. An ordinary worker credential never satisfies these checks.
    """
    if capability in principal.caps or "*" in principal.caps:
        return True
    return bool(ADMIN_ROLES & principal.roles)


def require_capability(principal: Principal, capability: str) -> None:
    if not has_capability(principal, capability):
        raise ApiProblem(
            403,
            "FORBIDDEN",
            f"Missing required capability: {capability}",
        )
