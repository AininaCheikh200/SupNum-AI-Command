from __future__ import annotations

import sys
import time
import types

import pytest
from conftest import make_config, make_report
from fake_hub import FakeHub

from supnum_worker.api_client import HubAuthError, HubUnavailable
from supnum_worker.daemon import WorkerDaemon
from supnum_worker.executor import ExecutionOutcome
from supnum_worker.protocol import HeartbeatResponse, JobResult, Lease, utcnow_iso

RUN_OK = (
    "from pathlib import Path\n"
    "Path('artifacts').mkdir(exist_ok=True)\n"
    "Path('artifacts/result.txt').write_text('ok', encoding='utf-8')\n"
    "Path('main.py').write_text('print(1)\\n', encoding='utf-8')\n"
)
TEST_OK = (
    "import pathlib, sys\n"
    "sys.exit(0 if pathlib.Path('artifacts/result.txt').read_text() == 'ok' else 1)\n"
)


def local_job(job_id: str = "job-1", script: str = RUN_OK, test_script: str = TEST_OK, **overrides):
    payload = {
        "job_id": job_id,
        "task_id": f"task-{job_id}",
        "attempt": 1,
        "idempotency_key": f"idem-{job_id}",
        "agent_role": "frontend-implementer",
        "objective": "Exercise the daemon",
        "acceptance_criteria": ["artifact exists"],
        "execution": {
            "mode": "local",
            "command": [sys.executable, "-c", script],
            "test_commands": [[sys.executable, "-c", test_script]],
        },
        "time_limit_seconds": 60,
        "artifact_globs": ["artifacts/**/*"],
    }
    payload.update(overrides)
    return payload


@pytest.fixture
def hub():
    fake = FakeHub(heartbeat_interval=5, poll_interval=1, lease_seconds=30).start()
    try:
        yield fake
    finally:
        fake.stop()


def make_daemon(tmp_path, hub, **kwargs):
    config = make_config(
        tmp_path,
        hub.url,
        allow_unsafe_local_execution=True,
        heartbeat_interval_seconds=5,
        poll_interval_seconds=1,
        lease_seconds=30,
    )
    kwargs.setdefault("capabilities_provider", lambda: make_report(True))
    return WorkerDaemon(config, **kwargs)


def enroll(daemon, hub):
    token = hub.state.add_enrollment_token()
    return daemon.enroll(token)


def test_full_local_job_lifecycle(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub)
    credentials = enroll(daemon, hub)
    assert credentials.worker_id in hub.state.workers
    hub.state.queue_job(local_job())

    summary = daemon.run(once=True)

    assert summary.jobs_executed == 1
    assert summary.jobs_succeeded == 1
    assert summary.outbox_remaining == 0
    assert "job-1" in hub.state.completions
    result = hub.state.completions["job-1"]["result"]
    assert result["status"] == "succeeded"
    assert result["worker_id"] == credentials.worker_id
    assert result["exit_code"] == 0
    assert result["test_results"][0]["passed"] is True
    assert "artifacts/result.txt" in result["changed_files"]
    assert result["artifacts"][0]["name"] == "artifacts/result.txt"
    assert result["usage"]["execution_mode"] == "local"
    assert "preparing" in {entry["phase"] for entry in hub.state.progress["job-1"]}
    assert hub.state.heartbeats, "daemon must heartbeat before polling"
    assert daemon.state.was_completed("job-1")
    assert daemon.outbox.count() == 0


def test_failed_command_is_reported_honestly(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub)
    enroll(daemon, hub)
    hub.state.queue_job(
        local_job(
            "job-fail",
            script="raise SystemExit(3)",
            test_script="raise SystemExit(0)",
        )
    )
    summary = daemon.run(once=True)
    assert summary.jobs_failed == 1
    result = hub.state.completions["job-fail"]["result"]
    assert result["status"] == "failed"
    assert result["exit_code"] == 3
    assert "COMMAND_FAILED" in result["failure_reason"]


def test_failed_test_command_marks_failure(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub)
    enroll(daemon, hub)
    hub.state.queue_job(local_job("job-test-fail", test_script="raise SystemExit(1)"))
    summary = daemon.run(once=True)
    assert summary.jobs_failed == 1
    result = hub.state.completions["job-test-fail"]["result"]
    assert result["status"] == "failed"
    assert "TEST_FAILED" in result["failure_reason"]
    assert result["test_results"][0]["passed"] is False


def test_enrollment_token_cannot_be_reused(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub)
    token = hub.state.add_enrollment_token()
    daemon.enroll(token)
    other = make_daemon(tmp_path / "other", hub)
    with pytest.raises(HubAuthError):
        other.enroll(token)


def test_result_buffer_survives_completion_outage(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub)
    enroll(daemon, hub)
    job = local_job("job-outage")
    hub.state.queue_job(job)
    path = "/v1/workers/jobs/job-outage/complete"
    hub.state.fail_next[path] = [(503, {"error": {"code": "UNAVAILABLE", "message": "down"}})] * 3

    summary = daemon.run(once=True)

    assert summary.jobs_succeeded == 1
    assert "job-outage" not in hub.state.completions
    pending = daemon.outbox.list_pending()
    assert len(pending) == 1
    item = pending[0]
    assert item.kind == "complete"
    assert item.payload["status"] == "succeeded"

    # Simulate the retry schedule maturing, then deliver.
    item.next_attempt_at = None
    assert daemon._deliver_item(item) is True
    assert "job-outage" in hub.state.completions
    assert daemon.outbox.count() == 0


class RaisingExecutor:
    def execute(self, job, cancel, progress, capabilities=None):
        raise RuntimeError("boom")


class CancellingExecutor:
    def execute(self, job, cancel, progress, capabilities=None):
        cancel.cancel()
        now = utcnow_iso()
        return ExecutionOutcome(
            result=JobResult(
                job_id=job.job_id,
                worker_id="wrk-test",
                status="cancelled",
                summary="cancelled",
                failure_reason="CANCELLED",
                started_at=now,
                finished_at=now,
            ),
            logs="cancelled",
        )


def test_executor_crash_reports_failure(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub, executor=RaisingExecutor())
    enroll(daemon, hub)
    hub.state.queue_job(local_job("job-crash"))
    summary = daemon.run(once=True)
    assert summary.jobs_executed == 1
    assert summary.jobs_failed == 1
    assert "job-crash" in hub.state.failures
    failure = hub.state.failures["job-crash"]["body"]["failure"]
    assert failure["code"] == "WORKER_ERROR"
    assert failure["retryable"] is True


def test_cancellation_sends_ack_not_completion(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub, executor=CancellingExecutor())
    enroll(daemon, hub)
    hub.state.queue_job(local_job("job-cancel"))
    summary = daemon.run(once=True)
    assert summary.jobs_cancelled == 1
    assert "job-cancel" in hub.state.cancel_acks
    assert "job-cancel" not in hub.state.completions


def test_cancel_signal_from_heartbeat(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub)
    from supnum_worker.runtime import CancellationToken

    cancel = CancellationToken()
    lease = Lease(token="lease", expires_at="2099-01-01T00:00:00Z")
    daemon._current = {
        "job": types.SimpleNamespace(job_id="job-x"),
        "lease": lease,
        "token": cancel,
        "started_at": utcnow_iso(),
    }
    daemon._apply_heartbeat_response(HeartbeatResponse(cancel_job_ids=["job-x"]))
    assert cancel.is_cancelled()


def test_hub_outage_grace_pauses_polling(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub)
    daemon._hub_down_since = time.monotonic() - (daemon.config.hub_outage_grace_seconds + 5)
    daemon._record_hub_failure(HubUnavailable("hub down"))
    assert daemon._hub_paused is True
    daemon._record_hub_success()
    assert daemon._hub_paused is False


def test_recovery_reports_interrupted_job(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub)
    enroll(daemon, hub)
    hub.state.leases["lease-recover"] = {
        "job_id": "job-recover",
        "expires_at": "2099-01-01T00:00:00Z",
        "completed": False,
    }
    daemon.state.set_current_job(
        {
            "job_id": "job-recover",
            "task_id": "task-recover",
            "attempt": 1,
            "lease_token": "lease-recover",
            "idempotency_key": "idem-recover",
            "lease_expires_at": "2099-01-01T00:00:00Z",
            "started_at": utcnow_iso(),
        }
    )
    daemon._recover_interrupted_job()
    daemon._flush_outbox()
    assert "job-recover" in hub.state.failures
    failure = hub.state.failures["job-recover"]["body"]["failure"]
    assert failure["code"] == "WORKER_RESTARTED"
    assert daemon.outbox.count() == 0
    assert daemon.state.state.current_job is None


def test_revoke_removes_credentials(tmp_path, hub):
    daemon = make_daemon(tmp_path, hub)
    enroll(daemon, hub)
    assert daemon.store.exists()
    daemon._apply_heartbeat_response(HeartbeatResponse(desired_state="revoke"))
    assert daemon._revoked is True
    assert not daemon.store.exists()
    assert daemon._stop.is_set()
