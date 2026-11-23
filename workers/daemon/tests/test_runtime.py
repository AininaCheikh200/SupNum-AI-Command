from __future__ import annotations

import sys
import threading
import time

import pytest

from supnum_worker.config import DockerConfig
from supnum_worker.protocol import ResourceLimits
from supnum_worker.runtime import (
    CancellationToken,
    ExecutionError,
    build_docker_argv,
    run_process,
    validate_image_reference,
)


def _workspace(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    return workspace


def test_docker_argv_is_hardened(tmp_path):
    workspace = _workspace(tmp_path)
    invocation = build_docker_argv(
        docker_binary="docker",
        image="python:3.12-slim",
        command=["python", "-c", "print(1)"],
        workspace=workspace,
        workspace_mount="/workspace",
        resource_limits=ResourceLimits(cpus=1.5, memory_mb=1024, pids=128, tmpfs_mb=64),
        environment={"TASK_ID": "t1"},
        docker_config=DockerConfig(),
        job_id="job-1",
        worker_id="wrk-1",
    )
    argv = invocation.argv
    assert argv[:2] == ["docker", "run"]
    assert "--network" in argv and argv[argv.index("--network") + 1] == "none"
    assert argv[argv.index("--cap-drop") + 1] == "ALL"
    assert argv[argv.index("--security-opt") + 1] == "no-new-privileges:true"
    assert argv[argv.index("--memory") + 1] == "1024m"
    assert argv[argv.index("--memory-swap") + 1] == "1024m"
    assert argv[argv.index("--pids-limit") + 1] == "128"
    assert argv[argv.index("--cpus") + 1] == "1.5"
    assert "--read-only" in argv
    assert "--privileged" not in argv
    assert not any("docker.sock" in part for part in argv)
    assert "--user" not in argv
    mount = argv[argv.index("--mount") + 1]
    assert f"source={workspace.resolve()}" in mount
    assert "target=/workspace" in mount
    assert "TASK_ID=t1" in argv
    image_index = argv.index("python:3.12-slim")
    assert argv[image_index + 1 :] == ["python", "-c", "print(1)"]
    assert invocation.container_name.startswith("supnum-job-1-")


def test_docker_argv_rejects_network_without_opt_in(tmp_path):
    with pytest.raises(ExecutionError) as exc:
        build_docker_argv(
            docker_binary="docker",
            image="alpine",
            command=["true"],
            workspace=_workspace(tmp_path),
            workspace_mount="/workspace",
            resource_limits=ResourceLimits(),
            environment={},
            docker_config=DockerConfig(),
            job_id="job-2",
            worker_id="wrk-1",
            allowed_network=["example.com"],
        )
    assert exc.value.code == "NETWORK_NOT_ALLOWED"


def test_docker_argv_allows_bridge_when_enabled(tmp_path):
    invocation = build_docker_argv(
        docker_binary="docker",
        image="alpine",
        command=["true"],
        workspace=_workspace(tmp_path),
        workspace_mount="/workspace",
        resource_limits=ResourceLimits(),
        environment={},
        docker_config=DockerConfig(allow_network_jobs=True),
        job_id="job-3",
        worker_id="wrk-1",
        allowed_network=["pypi.org"],
    )
    assert invocation.argv[invocation.argv.index("--network") + 1] == "bridge"


@pytest.mark.parametrize("image", ["", " leading", "-flag", "bad image", "bad;image"])
def test_invalid_images_rejected(image):
    with pytest.raises(ExecutionError):
        validate_image_reference(image)


def test_valid_image_with_digest():
    assert validate_image_reference("ghcr.io/org/image@sha256:" + "a" * 64)


def test_run_process_success():
    outcome = run_process([sys.executable, "-c", "print('hello')"], timeout_seconds=10)
    assert outcome.exit_code == 0
    assert "hello" in outcome.output
    assert outcome.timed_out is False
    assert outcome.cancelled is False


def test_run_process_timeout():
    started = time.monotonic()
    outcome = run_process(
        [sys.executable, "-c", "import time; time.sleep(10)"], timeout_seconds=1
    )
    assert outcome.timed_out is True
    assert time.monotonic() - started < 8


def test_run_process_cancellation():
    token = CancellationToken()

    def cancel_later():
        time.sleep(0.5)
        token.cancel()

    thread = threading.Thread(target=cancel_later, daemon=True)
    thread.start()
    outcome = run_process(
        [sys.executable, "-c", "import time; time.sleep(10)"],
        timeout_seconds=30,
        cancel=token,
    )
    thread.join(timeout=3)
    assert outcome.cancelled is True
    assert outcome.timed_out is False
