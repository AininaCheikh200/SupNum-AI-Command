from __future__ import annotations

import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from supnum_worker.config import WorkerConfig, load_config  # noqa: E402
from supnum_worker.platform_info import CapabilityReport, DockerStatus, utcnow_iso  # noqa: E402


def make_config(tmp_path: Path, hub_url: str = "http://127.0.0.1:9", **overrides) -> WorkerConfig:
    data_dir = Path(overrides.pop("data_dir", tmp_path / "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    values = {
        "hub_url": hub_url,
        "data_dir": str(data_dir),
        "name": "test-worker",
        "allow_insecure_http": True,
        "heartbeat_interval_seconds": 20,
        "poll_interval_seconds": 5,
        "lease_seconds": 90,
        "http_timeout_seconds": 10,
    }
    values.update(overrides)
    return load_config(
        None,
        overrides=values,
        environ={"SUPNUM_WORKER_DATA_DIR": str(data_dir)},
        require_hub=True,
    )


def make_report(execution_ready: bool = True, worker_id=None) -> CapabilityReport:
    docker = DockerStatus(
        available=execution_ready,
        server_ok=execution_ready,
        version="27.0.0" if execution_ready else None,
        error=None if execution_ready else "docker CLI not found on PATH",
        binary="docker" if execution_ready else None,
    )
    return CapabilityReport(
        worker_id=worker_id,
        name="test-worker",
        hostname="test-host",
        os="windows",
        os_version="11",
        architecture="x86_64",
        cpu_cores=4,
        cpu_model="Test CPU",
        memory_total_mb=8192,
        memory_available_mb=4096,
        disk_available_mb=50000,
        docker_available=docker.available,
        docker_server_ok=docker.server_ok,
        docker_version=docker.version,
        docker_error=docker.error,
        execution_ready=execution_ready,
        supported_task_types=["coding", "testing"] if execution_ready else [],
        labels={"site": "test"},
        python_version="3.14.0",
        daemon_version="0.1.0",
        collected_at=utcnow_iso(),
        load={"cpu_percent": 1.0, "memory_used_mb": 4096, "running_jobs": 0},
    )


@pytest.fixture
def config(tmp_path: Path) -> WorkerConfig:
    return make_config(tmp_path)


@pytest.fixture
def report() -> CapabilityReport:
    return make_report()
