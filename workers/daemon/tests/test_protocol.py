from __future__ import annotations

import pytest

from supnum_worker.protocol import (
    ExecutionSpec,
    Job,
    JobResult,
    ProtocolError,
    ResourceLimits,
    parse_timestamp,
)
from supnum_worker.protocol import (
    TestResult as CommandTestResult,
)


def job_payload(**overrides):
    payload = {
        "job_id": "job-123",
        "task_id": "task-1",
        "attempt": 1,
        "idempotency_key": "idem-1",
        "agent_role": "frontend-implementer",
        "objective": "Implement the login page",
        "acceptance_criteria": ["tests pass"],
        "execution": {"mode": "docker", "image": "alpine:3.20", "command": ["sh", "-c", "echo ok"]},
        "time_limit_seconds": 600,
        "resource_limits": {"cpus": 1.5, "memory_mb": 1024, "pids": 128},
    }
    payload.update(overrides)
    return payload


def test_job_parsing_and_defaults():
    job = Job.from_dict(job_payload())
    assert job.job_id == "job-123"
    assert job.execution.mode == "docker"
    assert job.resource_limits.cpus == 1.5
    assert job.resource_limits.memory_mb == 1024
    assert job.result_schema_version == "1"


@pytest.mark.parametrize(
    "overrides",
    [
        {"job_id": ""},
        {"job_id": "../escape"},
        {"objective": ""},
        {"idempotency_key": ""},
        {"execution": None},
        {"execution": {"mode": "shell", "command": ["x"]}},
        {"execution": {"mode": "docker", "image": "x", "command": "rm -rf /"}},
        {"result_schema_version": "99"},
        {"time_limit_seconds": 2},
        {"environment": {"LD_PRELOAD": "/tmp/x"}},
        {"environment": {"bad-key": "x"}},
    ],
)
def test_invalid_jobs_rejected(overrides):
    with pytest.raises(ProtocolError):
        Job.from_dict(job_payload(**overrides))


def test_local_shell_string_only_in_local_mode():
    execution = ExecutionSpec.from_dict({"mode": "local", "command": "echo hi"})
    assert execution.shell is True
    assert execution.command == ["echo hi"]


def test_timestamps_require_timezone_or_assume_utc():
    parsed = parse_timestamp("2026-01-02T03:04:05Z", "t")
    assert parsed.tzinfo is not None
    parsed_naive = parse_timestamp("2026-01-02T03:04:05", "t")
    assert parsed_naive.tzinfo is not None
    with pytest.raises(ProtocolError):
        parse_timestamp("yesterday", "t")


def test_result_wire_shape():
    result = JobResult(
        job_id="job-123",
        worker_id="wrk-1",
        status="succeeded",
        summary="done",
        changed_files=["a.py"],
        test_commands=["pytest"],
        test_results=[CommandTestResult("pytest", 0, True, "ok")],
        exit_code=0,
        logs_tail="log",
        usage={"duration_seconds": 1.2},
    )
    wire = result.to_wire()
    assert wire["status"] == "succeeded"
    assert wire["test_results"][0]["passed"] is True
    assert wire["job_id"] == "job-123"
    assert set(wire) >= {
        "failure_reason",
        "branch",
        "commit",
        "artifacts",
        "started_at",
        "finished_at",
        "human_decision_requested",
    }


def test_default_resource_limits_are_bounded():
    limits = ResourceLimits.from_dict(None)
    assert limits.memory_mb == 4096
    assert limits.pids == 512
    with pytest.raises(ProtocolError):
        ResourceLimits.from_dict({"memory_mb": 1})
