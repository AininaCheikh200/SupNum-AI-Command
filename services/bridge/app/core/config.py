"""Runtime configuration for the SUPNUM Bridge.

All values come from environment variables (see ../../.env.example). Nothing is
hardcoded except documented defaults. The optional database URL is read here and
consumed only by the readiness probe.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_BRIDGE_PORT = 8787


@dataclass(frozen=True, slots=True)
class Settings:
    """Resolved bridge settings."""

    env: str = "development"
    database_url: str | None = None
    bridge_port: int = DEFAULT_BRIDGE_PORT
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> "Settings":
        raw_port = os.environ.get("SUPNUM_BRIDGE_PORT", str(DEFAULT_BRIDGE_PORT))
        try:
            bridge_port = int(raw_port)
        except ValueError:
            raise ValueError(
                f"SUPNUM_BRIDGE_PORT must be an integer, got {raw_port!r}"
            ) from None
        return cls(
            env=os.environ.get("SUPNUM_ENV", "development"),
            database_url=os.environ.get("SUPNUM_DATABASE_URL") or None,
            bridge_port=bridge_port,
            log_level=os.environ.get("SUPNUM_LOG_LEVEL", "INFO"),
        )


_settings: Settings | None = None


def get_settings() -> Settings:
    """Return process-wide settings, parsed from the environment at most once."""
    global _settings
    if _settings is None:
        _settings = Settings.from_env()
    return _settings

