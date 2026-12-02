from __future__ import annotations

import pytest
from fake_hub import FakeHub

from supnum_worker.api_client import (
    HubAuthError,
    HubClient,
    HubError,
    ProtocolViolation,
    RetryPolicy,
)
from supnum_worker.protocol import FailureReport, JobResult


def make_client(hub: FakeHub, credential=None, worker_id=None):
    return HubClient(
        hub.url,
        credential,
        worker_id,
        timeout=5,
        retry=RetryPolicy(max_attempts=3, base_delay_seconds=0.01, jitter=0),
    )


def enroll(hub: FakeHub):
    token = hub.state.add_enrollment_token()
    client = make_client(hub)
    response = client.enroll(
        token,
        {
            "name": "unit",
            "hostname": "host",
            "os": "linux",
            "os_version": "1",
            "architecture": "x86_64",
            "daemon_version": "0.1.0",
            "capabilities": {},
        },
    )
    authed = make_client(hub, response.credential, response.worker_id)
    return response, authed


def job_payload(job_id: str = "job-1"):
    return {
        "job_id": job_id,
        "task_id": "task-1",
        "attempt": 1,
        "idempotency_key": f"idem-{job_id}",
        "agent_role": "frontend-implementer",
        "objective": "test",
        "execution": {"mode": "docker", "image": "alpine", "command": ["true"]},
        "time_limit_seconds": 60,
    }


def test_enroll_and_profile():
    with FakeHub() as hub:
        response, client = enroll(hub)
        assert response.worker_id.startswith("wrk_")
        assert response.credential
        profile = client.me()
        assert profile["worker_id"] == "me"


def test_enrollment_rejects_reused_token():
    with FakeHub() as hub:
        token = hub.state.add_enrollment_token()
        payload = {
            "name": "unit",
            "hostname": "host",
            "os": "linux",
            "os_version": "1",
            "architecture": "x86_64",
            "daemon_version": "0.1.0",
            "capabilities": {},
        }
        client = make_client(hub)
        client.enroll(token, payload)
        with pytest.raises(HubAuthError):
            client.enroll(token, payload)


def test_heartbeat_and_cancel_ids():
    with FakeHub() as hub:
        _, client = enroll(hub)
        hub.state.cancel_job_ids = ["job-x"]
        response = client.heartbeat({"status": "idle"})
        assert response.desired_state == "active"
        assert response.cancel_job_ids == ["job-x"]


def test_job_lease_lifecycle():
    with FakeHub() as hub:
        _, client = enroll(hub)
        assert client.next_job() is None
        hub.state.queue_job(job_payload())
        job, lease = client.next_job()
        assert job.job_id == "job-1"
        assert lease.token
        renewed = client.renew(job.job_id, lease.token)
        assert renewed.endswith("Z")
        client.progress(job.job_id, lease.token, 1, "executing", "working", 50)
        result = JobResult(
            job_id=job.job_id,
            worker_id="wrk",
            status="succeeded",
            summary="done",
            exit_code=0,
        )
        response = client.complete(job.job_id, lease.token, job.idempotency_key, result)
        assert response["accepted"] is True
        assert job.job_id in hub.state.completions
        assert hub.state.progress[job.job_id][0]["phase"] == "executing"
        assert hub.state.leases[lease.token]["completed"] is True


def test_failure_and_cancel_ack_endpoints():
    with FakeHub() as hub:
        _, client = enroll(hub)
        hub.state.queue_job(job_payload("job-2"))
        job, lease = client.next_job()
        client.fail(
            job.job_id,
            lease.token,
            job.idempotency_key,
            FailureReport(code="TEST", message="nope", retryable=False),
        )
        assert hub.state.failures["job-2"]["body"]["failure"]["code"] == "TEST"
        hub.state.queue_job(job_payload("job-3"))
        job3, lease3 = client.next_job()
        client.cancel_ack(job3.job_id, lease3.token)
        assert "job-3" in hub.state.cancel_acks


def test_authentication_failure_is_not_retried():
    with FakeHub() as hub:
        client = make_client(hub, "wrong-credential", "wrk_missing")
        with pytest.raises(HubAuthError):
            client.heartbeat({"status": "idle"})
        assert len([r for r in hub.state.requests if r["path"] == "/v1/workers/heartbeat"]) == 1


def test_transient_503_is_retried():
    with FakeHub() as hub:
        _, client = enroll(hub)
        hub.state.queue_job(job_payload("job-retry"))
        path = "/v1/workers/jobs/next"
        hub.state.fail_next[path] = [(503, {"error": {"code": "UNAVAILABLE", "message": "retry"}})]
        job, lease = client.next_job()
        assert job.job_id == "job-retry"
        assert len([r for r in hub.state.requests if r["path"] == path]) == 2


def test_malformed_job_raises_protocol_violation():
    with FakeHub() as hub:
        _, client = enroll(hub)
        hub.state.queue_job({"job_id": "job-bad"})
        with pytest.raises(ProtocolViolation):
            client.next_job()


def test_revocation_endpoint():
    with FakeHub() as hub:
        _, client = enroll(hub)
        client.revoke()
        assert hub.state.revoked


def test_redirects_are_refused_so_credentials_cannot_leak():
    with FakeHub() as hub, FakeHub() as target:
        _, client = enroll(hub)
        hub.state.redirect_to = f"{target.url}/v1/workers/me"
        with pytest.raises(HubError):
            client._request("GET", "/redirect")
        assert target.state.requests == []


def test_retry_policy_backoff_is_bounded():
    policy = RetryPolicy(max_attempts=5, base_delay_seconds=0.5, max_delay_seconds=4, jitter=0)
    assert policy.delay(1) == 0.5
    assert policy.delay(3) == 2.0
    assert policy.delay(10) == 4.0
