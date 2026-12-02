"""Readiness checks for the bridge.

Liveness is served by ``/health`` (no dependency probing) and readiness by
``/ready`` (configured dependencies probed). The PostgreSQL probe is opt-in:
while ``SUPNUM_DATABASE_URL`` is unset the bridge reports
``database=not_configured`` rather than pretending a dependency was verified.

Drivers are imported lazily so the bridge and its test suite run without a
database driver installed. Both supported drivers are tried in order: a
``psycopg`` import that succeeds but cannot connect must still fall back to
``psycopg2``. Connection and statement timeouts bound every attempt.
"""

from __future__ import annotations

import logging
from typing import Any

from app.core.config import Settings

logger = logging.getLogger(__name__)

# Probed in order; every importable driver gets a connection attempt.
_DRIVERS = ("psycopg", "psycopg2")


def check_database(settings: Settings) -> tuple[str, str]:
    """Probe the configured PostgreSQL database.

    Returns ``(state, detail)`` where state is ``"ok"``, ``"skipped"`` (no DSN
    configured) or ``"error"`` (driver missing or connection failed). Failures
    are reported, never swallowed silently.
    """
    dsn = settings.database_url
    if not dsn:
        return ("skipped", "not_configured")

    last_error = "no supported driver (psycopg or psycopg2)"
    for module_name in _DRIVERS:
        try:
            module: Any = __import__(module_name)
        except ImportError:
            continue
        connection = None
        try:
            connection = _connect(
                module,
                dsn,
                connect_timeout=settings.probe_connect_timeout_seconds,
                statement_timeout_ms=settings.probe_statement_timeout_ms,
            )
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            return ("ok", "reachable")
        except Exception as exc:  # drivers raise their own exception types
            last_error = f"unreachable: {type(exc).__name__}"
            logger.debug("database probe via %s failed", module_name, exc_info=True)
            continue  # try the next driver even if this import succeeded
        finally:
            if connection is not None:
                try:
                    connection.close()
                except Exception:  # pragma: no cover - close best effort
                    logger.debug("database probe close failed", exc_info=True)

    return ("error", last_error)


def _connect(module: Any, dsn: str, *, connect_timeout: float, statement_timeout_ms: int) -> Any:
    """Connect with bounded timeouts, tolerating minimal driver stubs."""
    options = f"-c statement_timeout={int(statement_timeout_ms)}"
    kwargs = {"connect_timeout": connect_timeout, "options": options}
    try:
        return module.connect(dsn, **kwargs)
    except TypeError:
        # Some drivers/stubs accept only the DSN; never let probe kwargs make
        # an otherwise usable driver look broken.
        return module.connect(dsn)
