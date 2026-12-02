"""End-to-end worker protocol tests against the real FastAPI app.

These tests exercise the exact wire shapes the Python worker daemon sends, so a
contract drift between bridge and daemon fails here instead of in production.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

ADMIN_TOKEN = "test-admin-token"
ENROLL_TOKEN = "test-enroll-token"


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("SUPNUM_BRIDGE_DB_PATH", ":memory:")
    monkeypatch.setenv("SUPNUM_BRIDGE_ADMIN_TOKEN", ADMIN_TOKEN)
    monkeypatch.setenv("SUPNUM_ENROLLMENT_TOKEN", ENROLL_TOKEN)
    monkeypatch.setenv("SUPNUM_ENV", "development")

    from app.core.config import reset_settings_cache
    from app.main import create_app

    reset_settings_cache()
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def _enroll(client) -> tuple[str, str]:
    response = client.post(
        "/v1/workers/enroll",
        json={
            "name": "integration-worker",
            "hostname": "test-host",
            "os": "linux",
            "os_version": "24.04",
            "architecture": "x86_64",
            "daemon_version": "0.1.0",
            "capabilities": {"execution_ready": True},
            "labels": ["test"],
        },
        headers={"X-Enrollment-Token": ENROLL_TOKEN},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["worker_id"].startswith("w_")
    assert body["credential"].startswith("sup1.")
    assert body["hub_time"]
    return body["worker_id"], body["credential"]


def _admin_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {ADMIN_TOKEN}"}


def test_admin_can_mint_additional_enrollment_tokens(client):
    _enroll(client)  # consume the bootstrap token
    minted = client.post(
        "/v1/admin/enrollment-tokens",
        json={"label": "second-laptop"},
        headers=_admin_headers(),
    )
    assert minted.status_code == 200, minted.text
    token = minted.json()["token"]
    assert token

    second = client.post(
        "/v1/workers/enroll",
        json={"name": "worker-two"},
        headers={"X-Enrollment-Token": token},
    )
    assert second.status_code == 201
    assert second.json()["worker_id"].startswith("w_")


def test_system_overview_feeds_dashboard_shape(client):
    _worker_id, credential = _enroll(client)
    client.post(
        "/v1/workers/heartbeat",
        json={"status": "online"},
        headers={"Authorization": f"Bearer {credential}"},
    )
    client.post(
        "/v1/paperclip/invoke",
        json={"task_id": "task-sys", "objective": "Implement the dashboard feed"},
        headers=_admin_headers(),
    )
    response = client.get("/v1/system", headers=_admin_headers())
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["workers"]["total"] == 1
    assert body["workers"]["online"] == 1
    assert body["tasks"]["total"] >= 1
    assert body["tasks"]["pending_approval"] == 0
    assert body["project"]["objective"]
    assert body["updated_at"]


def test_paperclip_auto_routes_model(client):
    _enroll(client)
    created = client.post(
        "/v1/paperclip/invoke",
        json={"task_id": "task-route", "objective": "Review this module for security issues"},
        headers=_admin_headers(),
    )
    assert created.status_code == 202, created.text
    body = created.json()
    assert body["model_alias"] == "review-independent"
    assert body["routing"]["task_type"] == "review"
    assert body["routing"]["model"]


def test_enrollment_token_is_single_use(client):
    _enroll(client)
    response = client.post(
        "/v1/workers/enroll",
        json={"enrollment_token": ENROLL_TOKEN},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_ENROLLMENT_TOKEN"


def test_worker_me_and_heartbeat(client):
    worker_id, credential = _enroll(client)
    headers = {"Authorization": f"Bearer {credential}"}

    me = client.get("/v1/workers/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["worker"]["id"] == worker_id

    beat = client.post(
        "/v1/workers/heartbeat",
        json={"status": "online", "report": {"load": 0.1}},
        headers=headers,
    )
    assert beat.status_code == 200
    assert beat.json()["desired_state"] == "active"


def test_job_lifecycle_worker_contract_shape(client):
    _worker_id, credential = _enroll(client)
    worker_headers = {"Authorization": f"Bearer {credential}"}

    created = client.post(
        "/v1/paperclip/invoke",
        json={
            "task_id": "task-int-1",
            "objective": "Prove the worker loop",
            "execution": {
                "mode": "local",
                "command": ["python", "-c", "print('hello from worker')"],
            },
        },
        headers=_admin_headers(),
    )
    assert created.status_code == 202, created.text
    job_id = created.json()["job_id"]

    # Worker-native poll path must return {job, lease}.
    poll = client.get("/v1/workers/jobs/next", headers=worker_headers)
    assert poll.status_code == 200, poll.text
    body = poll.json()
    assert body["job"]["job_id"] == job_id
    assert body["job"]["execution"]["mode"] == "local"
    assert isinstance(body["lease"]["token"], str)
    assert body["lease"]["expires_at"]

    # No more work -> 204 (not a JSON null).
    empty = client.get("/v1/workers/jobs/next", headers=worker_headers)
    assert empty.status_code == 204

    progress = client.post(
        f"/v1/workers/jobs/{job_id}/progress",
        json={"phase": "executing", "message": "running", "percent": 40},
        headers=worker_headers,
    )
    assert progress.status_code == 200

    complete = client.post(
        f"/v1/workers/jobs/{job_id}/complete",
        json={
            "lease_token": body["lease"]["token"],
            "idempotency_key": body["job"]["idempotency_key"],
            # Worker-daemon result wire: list test_results, singular exit_code,
            # logs_tail, artifacts and a boolean human_decision_requested.
            "result": {
                "summary": "ok",
                "changed_files": ["app.py"],
                "branch": "supnum/job-1",
                "test_commands": ["pytest"],
                "test_results": [{"command": "pytest", "passed": True, "exit_code": 0}],
                "exit_code": 0,
                "logs_tail": "all good",
                "artifacts": [],
                "usage": {"duration_seconds": 1.2},
                "started_at": "2026-12-01T00:00:00Z",
                "finished_at": "2026-12-01T00:00:02Z",
                "human_decision_requested": False,
            },
        },
        headers=worker_headers,
    )
    assert complete.status_code == 200
    assert complete.json()["status"] == "completed"

    # Duplicate completion is idempotent.
    again = client.post(
        f"/v1/workers/jobs/{job_id}/complete",
        json={"result": {"summary": "ok"}},
        headers=worker_headers,
    )
    assert again.status_code == 200

    # Paperclip can fetch the structured result.
    result = client.get(f"/v1/paperclip/jobs/{job_id}/result", headers=_admin_headers())
    assert result.status_code == 200
    assert result.json()["status"] == "completed"


def test_paused_worker_receives_no_work(client):
    worker_id, credential = _enroll(client)
    worker_headers = {"Authorization": f"Bearer {credential}"}

    client.post(
        "/v1/paperclip/invoke",
        json={"task_id": "task-paused", "objective": "should wait"},
        headers=_admin_headers(),
    )
    pause = client.post(f"/v1/admin/workers/{worker_id}/pause", headers=_admin_headers())
    assert pause.status_code == 200

    poll = client.get("/v1/workers/jobs/next", headers=worker_headers)
    assert poll.status_code == 204


def test_revoked_worker_is_rejected(client):
    worker_id, credential = _enroll(client)
    revoke = client.post(f"/v1/admin/workers/{worker_id}/revoke", headers=_admin_headers())
    assert revoke.status_code == 200

    me = client.get(
        "/v1/workers/me",
        headers={"Authorization": f"Bearer {credential}"},
    )
    assert me.status_code == 401
