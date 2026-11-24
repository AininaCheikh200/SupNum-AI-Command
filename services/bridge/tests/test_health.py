"""Tests for bridge liveness/readiness and the database probe (Phase 1).

Run from the repository root or this directory; see README.md and STATUS.md.
"""

from __future__ import annotations

import sys
from types import ModuleType

import pytest
from fastapi.testclient import TestClient

from app import __version__
from app.api import health as health_api
from app.core import health as health_checks
from app.core.config import Settings
from app.main import app

client = TestClient(app)


# --- HTTP endpoints -------------------------------------------------------------


def test_health_endpoint_reports_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "supnum-bridge",
        "version": __version__,
    }


def test_ready_reports_not_configured_when_database_url_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(health_api, "get_settings", lambda: Settings(database_url=None))

    response = client.get("/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["checks"]["database"] == "not_configured"


def test_ready_is_unready_when_configured_database_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        health_api, "get_settings", lambda: Settings(database_url="postgresql://example/db")
    )
    monkeypatch.setattr(
        health_checks, "check_database", lambda settings: ("error", "unreachable: FakeError")
    )

    response = client.get("/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "unready"
    assert body["checks"]["database"] == "unreachable: FakeError"


def test_openapi_documents_the_health_endpoints() -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/health" in paths
    assert "/ready" in paths


# --- database probe -------------------------------------------------------------


def _stub_driver(monkeypatch: pytest.MonkeyPatch, connect: object) -> None:
    module = ModuleType("psycopg")
    module.connect = connect  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "psycopg", module)
    monkeypatch.setitem(sys.modules, "psycopg2", None)  # force ImportError


def test_check_database_returns_skipped_without_dsn() -> None:
    assert health_checks.check_database(Settings(database_url=None)) == (
        "skipped",
        "not_configured",
    )


def test_check_database_ok_and_closes_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    closed: list[bool] = []

    class Cursor:
        def __enter__(self) -> "Cursor":
            return self

        def __exit__(self, *exc_info: object) -> None:
            return None

        def execute(self, query: str) -> None:
            assert query == "SELECT 1"

        def fetchone(self) -> tuple[int]:
            return (1,)

    class Connection:
        def cursor(self) -> Cursor:
            return Cursor()

        def close(self) -> None:
            closed.append(True)

    _stub_driver(monkeypatch, lambda dsn: Connection())

    assert health_checks.check_database(Settings(database_url="postgresql://example/db")) == (
        "ok",
        "reachable",
    )
    assert closed == [True]


def test_check_database_reports_connection_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(dsn: str) -> None:
        raise OSError("connection refused")

    _stub_driver(monkeypatch, boom)

    state, detail = health_checks.check_database(Settings(database_url="postgresql://example/db"))
    assert state == "error"
    assert detail == "unreachable: OSError"


def test_check_database_reports_missing_driver(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "psycopg", None)
    monkeypatch.setitem(sys.modules, "psycopg2", None)

    state, detail = health_checks.check_database(Settings(database_url="postgresql://example/db"))
    assert state == "error"
    assert detail == "no supported driver (psycopg or psycopg2)"
