"""Runtime configuration for the SUPNUM Bridge.

All values come from environment variables; nothing is hardcoded except the
documented defaults. Settings are parsed lazily once per process and can be
reset in tests with :func:`reset_settings_cache`.

Environment variables
---------------------
SUPNUM_ENV
    Deployment environment. ``production`` disables the interactive docs.
SUPNUM_BRIDGE_PORT
    Port used by ``python -m app.main`` (the container CMD reads it too).
SUPNUM_LOG_LEVEL
    Uvicorn log level; lowercase by default and normalized on read.
SUPNUM_DATABASE_URL
    Optional PostgreSQL DSN probed by ``GET /ready``.
SUPNUM_BRIDGE_DB_PATH
    SQLite persistence path. ``:memory:`` selects the in-memory test mode.
    Defaults to ``<service root>/data/bridge.db``.
SUPNUM_BRIDGE_ADMIN_TOKEN
    Bootstrap operator token (stored only as a hash). It is a plain opaque
    secret; roles/capabilities are attached to its hash in the token table.
SUPNUM_ENROLLMENT_TOKEN
    Optional one-time worker enrollment token seeded at startup.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_BRIDGE_PORT = 8787
DEFAULT_LOG_LEVEL = "info"
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DEFAULT_DB_PATH = str(DEFAULT_DATA_DIR / "bridge.db")
DEFAULT_HEARTBEAT_SECONDS = 20
DEFAULT_POLL_SECONDS = 5
DEFAULT_LEASE_SECONDS = 90
DEFAULT_PROBE_CONNECT_TIMEOUT_SECONDS = 2.0
DEFAULT_PROBE_STATEMENT_TIMEOUT_MS = 1000
DEFAULT_READY_TIMEOUT_SECONDS = 3.0


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, str(default))
    try:
        return int(raw)
    except ValueError:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from None


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, str(default))
    try:
        return float(raw)
    except ValueError:
        raise ValueError(f"{name} must be a number, got {raw!r}") from None


@dataclass(frozen=True, slots=True)
class Settings:
    """Resolved bridge settings."""

    env: str = "development"
    database_url: str | None = None
    bridge_port: int = DEFAULT_BRIDGE_PORT
    log_level: str = DEFAULT_LOG_LEVEL
    db_path: str = DEFAULT_DB_PATH
    admin_token: str | None = None
    enrollment_token: str | None = None
    heartbeat_interval_seconds: int = DEFAULT_HEARTBEAT_SECONDS
    poll_interval_seconds: int = DEFAULT_POLL_SECONDS
    lease_seconds: int = DEFAULT_LEASE_SECONDS
    probe_connect_timeout_seconds: float = DEFAULT_PROBE_CONNECT_TIMEOUT_SECONDS
    probe_statement_timeout_ms: int = DEFAULT_PROBE_STATEMENT_TIMEOUT_MS
    ready_timeout_seconds: float = DEFAULT_READY_TIMEOUT_SECONDS
    # Populated by ``from_env``; kept out of the constructor signature so
    # existing callers can build a Settings with keyword overrides.
    _production: bool = field(default=False, compare=False, repr=False)

    @property
    def is_production(self) -> bool:
        return self.env.strip().lower() in {"production", "prod"} or self._production

    @property
    def memory_db(self) -> bool:
        return self.db_path.strip().lower() in {":memory:", "memory"}

    @classmethod
    def from_env(cls) -> "Settings":
        raw_port = os.environ.get("SUPNUM_BRIDGE_PORT", str(DEFAULT_BRIDGE_PORT))
        try:
            bridge_port = int(raw_port)
        except ValueError:
            raise ValueError(
                f"SUPNUM_BRIDGE_PORT must be an integer, got {raw_port!r}"
            ) from None
        raw_db_path = os.environ.get("SUPNUM_BRIDGE_DB_PATH", DEFAULT_DB_PATH)
        return cls(
            env=os.environ.get("SUPNUM_ENV", "development"),
            database_url=os.environ.get("SUPNUM_DATABASE_URL") or None,
            bridge_port=bridge_port,
            log_level=os.environ.get("SUPNUM_LOG_LEVEL", DEFAULT_LOG_LEVEL).strip().lower(),
            db_path=":memory:" if raw_db_path.strip().lower() == "memory" else raw_db_path,
            admin_token=os.environ.get("SUPNUM_BRIDGE_ADMIN_TOKEN") or None,
            enrollment_token=os.environ.get("SUPNUM_ENROLLMENT_TOKEN") or None,
            heartbeat_interval_seconds=_env_int(
                "SUPNUM_HEARTBEAT_SECONDS", DEFAULT_HEARTBEAT_SECONDS
            ),
            poll_interval_seconds=_env_int("SUPNUM_POLL_SECONDS", DEFAULT_POLL_SECONDS),
            lease_seconds=_env_int("SUPNUM_LEASE_SECONDS", DEFAULT_LEASE_SECONDS),
            probe_connect_timeout_seconds=_env_float(
                "SUPNUM_DB_PROBE_CONNECT_TIMEOUT", DEFAULT_PROBE_CONNECT_TIMEOUT_SECONDS
            ),
            probe_statement_timeout_ms=_env_int(
                "SUPNUM_DB_PROBE_STATEMENT_TIMEOUT_MS", DEFAULT_PROBE_STATEMENT_TIMEOUT_MS
            ),
            ready_timeout_seconds=_env_float(
                "SUPNUM_READY_TIMEOUT", DEFAULT_READY_TIMEOUT_SECONDS
            ),
        )


_settings: Settings | None = None


def get_settings() -> Settings:
    """Return process-wide settings, parsed from the environment at most once."""
    global _settings
    if _settings is None:
        _settings = Settings.from_env()
    return _settings


def reset_settings_cache() -> None:
    """Forget the cached settings (test hook for env-dependent behaviour)."""
    global _settings
    _settings = None
