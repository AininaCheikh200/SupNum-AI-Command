from __future__ import annotations

import platform

from supnum_worker.platform_info import (
    DockerStatus,
    _parse_vm_stat,
    collect_capabilities,
    normalize_arch,
    normalize_os,
    os_version,
)


def test_normalize_os():
    assert normalize_os("Windows") == "windows"
    assert normalize_os("Darwin") == "macos"
    assert normalize_os("Linux") == "linux"
    assert normalize_os("FreeBSD") == "freebsd"


def test_normalize_arch():
    assert normalize_arch("AMD64") == "x86_64"
    assert normalize_arch("aarch64") == "arm64"
    assert normalize_arch("i686") == "x86"
    assert normalize_arch("riscv64") == "riscv64"


def test_os_version_is_present():
    value = os_version()
    assert isinstance(value, str) and value
    assert value != "unknown" or platform.system() == ""


def test_collect_capabilities_with_fake_docker(tmp_path):
    status = DockerStatus(True, True, version="27.1.0", binary="docker")
    report = collect_capabilities(
        data_dir=tmp_path, docker_status=status, probe_load=False, name="unit"
    )
    assert report.name == "unit"
    assert report.execution_ready is True
    assert report.docker_version == "27.1.0"
    assert "coding" in report.supported_task_types
    assert report.cpu_cores >= 1
    assert report.collected_at.endswith("Z")
    wire = report.to_wire()
    assert wire["os"] in ("windows", "linux", "macos", "freebsd", "unknown")
    assert "execution_ready" in wire


def test_vm_stat_uses_reported_page_size():
    output = (
        "Mach Virtual Memory Statistics: (page size of 16384 bytes)\n"
        "Pages free:                               100.\n"
        "Pages inactive:                           100.\n"
        "Pages speculative:                          0.\n"
        "Pages purgeable:                            0.\n"
    )
    # 200 pages * 16 KiB = 3.125 MiB -> int truncates to 3 MB.
    assert _parse_vm_stat(output) == 3


def test_vm_stat_defaults_to_4k_pages():
    output = "Pages free: 256.\nPages inactive: 256.\n"
    assert _parse_vm_stat(output) == 2


def test_collect_capabilities_without_docker(tmp_path):
    status = DockerStatus(False, False, error="not installed")
    report = collect_capabilities(
        data_dir=tmp_path, docker_status=status, probe_load=False, name="unit"
    )
    assert report.execution_ready is False
    assert report.supported_task_types == []
    assert report.docker_error == "not installed"
