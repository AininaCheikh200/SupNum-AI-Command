"""Readiness checks for the bridge.

Phase 1 logic: liveness is served by `/health` (no dependency probing) and
readiness by `/ready` (configured dependencies probed). The PostgreSQL probe is
opt-in: while `SUPNUM_DATABASE_URL` is unset the bridge reports
`database=not_configured` rather than pretending a dependency was verified.

Drivers are imported lazily so the bridge (and its test suite) run without any
database driver installed. Phase 2 pins and exercises a real driver.
"""

from __future__ import annotations

import logging
from typing import Any

from app.core.config import Settings

logger = logging.getLogger(__name__)

# Probed in order; first importable module wins.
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
            connection = module.connect(dsn)
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            return ("ok", "reachable")
        except Exception as exc:  # drivers raise their own exception types
            last_error = f"unreachable: {type(exc).__name__}"
            logger.debug("database probe via %s failed", module_name, exc_info=True)
            break
        finally:
            if connection is not None:
                try:
                    connection.close()
                except Exception:  # pragma: no cover - close best effort
                    logger.debug("database probe close failed", exc_info=True)

    return ("error", last_error)
