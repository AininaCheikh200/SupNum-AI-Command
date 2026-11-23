"""Secret redaction used by logs and error reporting.

Nothing in this module may ever depend on a secret being absent; it is a safety net,
not the primary control. Credentials are never logged by design.
"""

from __future__ import annotations

import re
from typing import Iterable, List, Optional, Pattern

REDACTED = "[REDACTED]"

# Patterns are intentionally conservative. They cover the credential shapes this
# daemon and the SUPNUM bridge use, plus common accidental leaks.
_PATTERNS: List[Pattern[str]] = [
    re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[^\s,;\"']+"),
    re.compile(r"(?i)(x-enrollment-token\s*:\s*)[^\s,;\"']+"),
    re.compile(r"(?i)(\"?(?:credential|enrollment_token|lease_token|api_key|secret|password)\"?\s*[:=]\s*\"?)[^\s,;\"'}]+"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{10,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
]


class SecretRedactor:
    """Replace registered secret values and common credential patterns."""

    def __init__(self, secrets: Optional[Iterable[str]] = None) -> None:
        self._secrets = sorted({s for s in (secrets or ()) if s and len(s) >= 4}, key=len, reverse=True)

    def add(self, secret: Optional[str]) -> None:
        if secret and len(secret) >= 4 and secret not in self._secrets:
            self._secrets.append(secret)
            self._secrets.sort(key=len, reverse=True)

    def redact(self, text: object) -> str:
        if text is None:
            return ""
        value = text if isinstance(text, str) else str(text)
        for secret in self._secrets:
            value = value.replace(secret, REDACTED)
        for pattern in _PATTERNS:
            value = pattern.sub(lambda m: (m.group(1) if m.lastindex else "") + REDACTED, value)
        return value


_DEFAULT_REDACTOR = SecretRedactor()


def get_default_redactor() -> SecretRedactor:
    return _DEFAULT_REDACTOR


def redact(text: object) -> str:
    return _DEFAULT_REDACTOR.redact(text)


def tail(text: Optional[str], limit: int = 8000) -> str:
    """Return the last ``limit`` characters of text, redacted."""
    if not text:
        return ""
    return redact(text[-limit:])
