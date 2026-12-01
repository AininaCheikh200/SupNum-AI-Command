"""Cross-component wire-contract test: bridge output -> worker parser.

The bridge and the worker live in separate packages with separate test suites.
This test imports the worker's strict protocol parsers and feeds them real
bridge output, so a shape drift fails here rather than at runtime.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
WORKER_ROOT = REPO_ROOT / "workers" / "daemon"
if str(WORKER_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKER_ROOT))

from supnum_worker.protocol import (
    EnrollResponse,
    HeartbeatResponse,
    Job,
)

from app.api.workers import _worker_job_payload


def _stored_job(**payload_overrides) -> dict:
    payload = {
        "objective": "Wire contract check",
        "acceptance_criteria": ["parse cleanly"],
        "repository": {"url": "https://github.com/example/repo.git", "base_ref": "main"},
        "allowed_tools": ["bash", "git"],
        "allowed_network": [],
        "time_limit_seconds": 900,
        "model_alias": "coding-fast",
        "execution": {"mode": "local", "command": ["python", "-c", "print(1)"]},
    }
    payload.update(payload_overrides)
    return {
        "id": "job_abc123",
        "task_id": "task_1",
        "attempt": 2,
        "payload": payload,
        "completion_key": None,
    }


def test_bridge_job_payload_parses_with_worker_protocol():
    job = Job.from_dict(_worker_job_payload(_stored_job()))
    assert job.job_id == "job_abc123"
    assert job.task_id == "task_1"
    assert job.attempt == 2
    assert job.execution.mode == "local"
    assert job.execution.command == ["python", "-c", "print(1)"]
    assert job.repository["url"].startswith("https://")


def test_bridge_job_payload_tolerates_missing_optional_fields():
    stored = _stored_job()
    stored["task_id"] = None
    stored["attempt"] = None
    job = Job.from_dict(_worker_job_payload(stored))
    assert job.task_id == "job_abc123"  # falls back to the job id
    assert job.attempt == 1


def test_worker_heartbeat_parses_bridge_response_shape():
    response = HeartbeatResponse.from_dict(
        {"desired_state": "pause", "config": {}, "server_time": "2026-12-01T00:00:00Z"}
    )
    assert response.desired_state == "pause"
    response = HeartbeatResponse.from_dict({"desired_state": "active", "config": {}})
    assert response.desired_state == "active"


def test_worker_enroll_response_parses_bridge_shape():
    response = EnrollResponse.from_dict(
        {
            "worker_id": "w_123",
            "credential": "sup1.abc",
            "heartbeat_interval_seconds": 20,
            "poll_interval_seconds": 5,
            "lease_seconds": 90,
            "hub_time": "2026-12-01T00:00:00Z",
            "credential_expires_at": None,
        }
    )
    assert response.worker_id == "w_123"
    assert response.credential.startswith("sup1.")
    assert response.lease_seconds == 90
