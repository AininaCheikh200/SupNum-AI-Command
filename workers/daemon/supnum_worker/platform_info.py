"""Cross-platform host inspection and capability reporting.

The daemon must be honest: unavailable values are reported as ``None`` and the
dashboard renders them as unknown. Nothing here collects personal files,
browsing history or unrelated environment variables.
"""

from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import __version__


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def utcnow_iso() -> str:
    return utcnow().isoformat(timespec="seconds").replace("+00:00", "Z")


def normalize_os(system: Optional[str] = None) -> str:
    value = (system or platform.system()).strip().lower()
    if value.startswith("win"):
        return "windows"
    if value == "darwin":
        return "macos"
    if value == "linux":
        return "linux"
    return value or "unknown"


def normalize_arch(machine: Optional[str] = None) -> str:
    value = (machine or platform.machine()).strip().lower()
    mapping = {
        "amd64": "x86_64",
        "x86_64": "x86_64",
        "x64": "x86_64",
        "arm64": "arm64",
        "aarch64": "arm64",
        "x86": "x86",
        "i386": "x86",
        "i686": "x86",
    }
    return mapping.get(value, value or "unknown")


def os_version() -> str:
    name = normalize_os()
    try:
        if name == "windows":
            return platform.version() or platform.release() or "unknown"
        if name == "macos":
            version = platform.mac_ver()[0]
            return version or platform.release() or "unknown"
        if name == "linux":
            release_file = Path("/etc/os-release")
            if release_file.is_file():
                for line in release_file.read_text(encoding="utf-8", errors="replace").splitlines():
                    if line.startswith("PRETTY_NAME="):
                        return line.split("=", 1)[1].strip().strip('"')
            return platform.release() or "unknown"
    except OSError:
        pass
    return platform.release() or "unknown"


def cpu_model() -> Optional[str]:
    try:
        if normalize_os() == "linux" and Path("/proc/cpuinfo").is_file():
            for line in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace").splitlines():
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
        if normalize_os() == "macos":
            code, out, _ = _run(["sysctl", "-n", "machdep.cpu.brand_string"], timeout=3)
            if code == 0 and out.strip():
                return out.strip()
        value = platform.processor()
        return value or None
    except Exception:
        return None


def total_memory_mb() -> Optional[int]:
    try:
        name = normalize_os()
        if name == "windows":
            return _windows_memory()[0]
        if name == "linux":
            info = _linux_meminfo()
            total = info.get("MemTotal")
            return int(total / 1024) if total else None
        if name == "macos":
            code, out, _ = _run(["sysctl", "-n", "hw.memsize"], timeout=3)
            if code == 0 and out.strip().isdigit():
                return int(int(out.strip()) / (1024 * 1024))
    except Exception:
        return None
    return None


def available_memory_mb() -> Optional[int]:
    try:
        name = normalize_os()
        if name == "windows":
            return _windows_memory()[1]
        if name == "linux":
            info = _linux_meminfo()
            available = info.get("MemAvailable") or info.get("MemFree")
            return int(available / 1024) if available else None
        if name == "macos":
            return _macos_available_memory_mb()
    except Exception:
        return None
    return None


class _MemoryStatusEx:  # populated lazily to keep imports cheap on non-Windows
    pass


def _windows_memory() -> Tuple[Optional[int], Optional[int]]:
    import ctypes
    from ctypes import wintypes

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", wintypes.DWORD),
            ("dwMemoryLoad", wintypes.DWORD),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None, None
    return (
        int(status.ullTotalPhys / (1024 * 1024)),
        int(status.ullAvailPhys / (1024 * 1024)),
    )


def _linux_meminfo() -> Dict[str, int]:
    values: Dict[str, int] = {}
    for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        parts = line.split(":")
        if len(parts) != 2:
            continue
        match = re.search(r"(\d+)\s*kB", parts[1])
        if match:
            values[parts[0].strip()] = int(match.group(1))
    return values


def _parse_vm_stat(output: str) -> Optional[int]:
    """Return available memory in MB from macOS ``vm_stat`` output.

    Apple Silicon uses 16 KiB pages, so the page size must be read from the
    header instead of hard-coding 4 KiB.
    """
    page_size = 4096
    header = re.search(r"page size of (\d+) bytes", output)
    if header:
        page_size = int(header.group(1))
    pages: Dict[str, int] = {}
    for line in output.splitlines():
        match = re.match(r"([^:]+):\s+(\d+)", line)
        if match:
            pages[match.group(1).strip()] = int(match.group(2))
    usable = (
        pages.get("Pages free", 0)
        + pages.get("Pages inactive", 0)
        + pages.get("Pages speculative", 0)
        + pages.get("Pages purgeable", 0)
    )
    return int(usable * page_size / (1024 * 1024)) if usable else None


def _macos_available_memory_mb() -> Optional[int]:
    code, out, _ = _run(["vm_stat"], timeout=3)
    if code != 0:
        return None
    return _parse_vm_stat(out)


def cpu_percent(sample_seconds: float = 0.2) -> Optional[float]:
    """Approximate system CPU utilisation without third-party dependencies."""
    try:
        name = normalize_os()
        if name == "linux":
            first = _linux_cpu_times()
            time.sleep(sample_seconds)
            second = _linux_cpu_times()
            if not first or not second:
                return None
            idle = second[3] - first[3]
            total = sum(second) - sum(first)
            return round(max(0.0, min(100.0, (1.0 - idle / total) * 100.0)), 1) if total else None
        if name == "windows":
            first = _windows_cpu_times()
            time.sleep(sample_seconds)
            second = _windows_cpu_times()
            if not first or not second:
                return None
            idle = second[0] - first[0]
            kernel = second[1] - first[1]
            user = second[2] - first[2]
            total = kernel + user
            return round(max(0.0, min(100.0, (1.0 - idle / total) * 100.0)), 1) if total else None
    except Exception:
        return None
    return None


def _linux_cpu_times() -> Optional[Tuple[int, ...]]:
    try:
        line = Path("/proc/stat").read_text(encoding="utf-8").splitlines()[0]
        return tuple(int(x) for x in line.split()[1:8])
    except (OSError, IndexError, ValueError):
        return None


def _windows_cpu_times() -> Optional[Tuple[int, int, int]]:
    import ctypes
    from ctypes import wintypes

    idle = wintypes.FILETIME()
    kernel = wintypes.FILETIME()
    user = wintypes.FILETIME()
    if not ctypes.windll.kernel32.GetSystemTimes(
        ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)
    ):
        return None

    def to_int(ft: "wintypes.FILETIME") -> int:
        return (ft.dwHighDateTime << 32) | ft.dwLowDateTime

    return to_int(idle), to_int(kernel), to_int(user)


def free_disk_mb(path: os.PathLike[str] | str) -> Optional[int]:
    try:
        usage = shutil.disk_usage(str(path))
        return int(usage.free / (1024 * 1024))
    except OSError:
        return None


def find_executable(name: str, extra_candidates: Optional[List[str]] = None) -> Optional[str]:
    found = shutil.which(name)
    if found:
        return found
    for candidate in extra_candidates or []:
        expanded = os.path.expandvars(candidate)
        if Path(expanded).is_file():
            return expanded
    return None


def find_git() -> Optional[str]:
    candidates = [
        r"C:\Program Files\Git\cmd\git.exe",
        r"C:\Program Files (x86)\Git\cmd\git.exe",
    ]
    return find_executable("git", candidates)


def find_docker() -> Optional[str]:
    candidates = [
        r"C:\Program Files\Docker\Docker\resources\bin\docker.exe",
        "/usr/local/bin/docker",
        "/usr/bin/docker",
        "/opt/homebrew/bin/docker",
    ]
    return find_executable("docker", candidates)


def _run(args: List[str], timeout: float = 5.0) -> Tuple[int, str, str]:
    try:
        result = subprocess.run(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        return result.returncode, result.stdout or "", result.stderr or ""
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, "", str(exc)


@dataclass
class DockerStatus:
    available: bool
    server_ok: bool
    version: Optional[str] = None
    error: Optional[str] = None
    binary: Optional[str] = None

    @property
    def execution_ready(self) -> bool:
        return bool(self.available and self.server_ok)

    def to_dict(self) -> Dict[str, object]:
        return {
            "available": self.available,
            "server_ok": self.server_ok,
            "version": self.version,
            "error": self.error,
        }


def detect_docker(binary: Optional[str] = None, timeout: float = 8.0) -> DockerStatus:
    path = binary or find_docker()
    if not path:
        return DockerStatus(False, False, error="docker CLI not found on PATH")
    code, out, err = _run([path, "version", "--format", "{{.Server.Version}}"], timeout=timeout)
    if code == 0 and out.strip():
        return DockerStatus(True, True, version=out.strip().splitlines()[0], binary=path)
    message = (err or out).strip() or f"docker version exited with {code}"
    return DockerStatus(True, False, error=message[:500], binary=path)


@dataclass
class CapabilityReport:
    worker_id: Optional[str]
    name: str
    hostname: str
    os: str
    os_version: str
    architecture: str
    cpu_cores: int
    cpu_model: Optional[str]
    memory_total_mb: Optional[int]
    memory_available_mb: Optional[int]
    disk_available_mb: Optional[int]
    docker_available: bool
    docker_server_ok: bool
    docker_version: Optional[str]
    docker_error: Optional[str]
    execution_ready: bool
    supported_task_types: List[str]
    labels: Dict[str, str]
    python_version: str
    daemon_version: str
    collected_at: str
    load: Dict[str, object] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, object]:
        data = asdict(self)
        # Wire field is ``os``; Python attribute shadows nothing problematic.
        return data

    def to_wire(self) -> Dict[str, object]:
        return {
            "worker_id": self.worker_id,
            "name": self.name,
            "hostname": self.hostname,
            "os": self.os,
            "os_version": self.os_version,
            "architecture": self.architecture,
            "cpu_cores": self.cpu_cores,
            "cpu_model": self.cpu_model,
            "memory_total_mb": self.memory_total_mb,
            "memory_available_mb": self.memory_available_mb,
            "disk_available_mb": self.disk_available_mb,
            "docker_available": self.docker_available,
            "docker_server_ok": self.docker_server_ok,
            "docker_version": self.docker_version,
            "docker_error": self.docker_error,
            "execution_ready": self.execution_ready,
            "supported_task_types": list(self.supported_task_types),
            "labels": dict(self.labels),
            "python_version": self.python_version,
            "daemon_version": self.daemon_version,
            "collected_at": self.collected_at,
            "load": dict(self.load),
        }


def collect_capabilities(
    data_dir: Optional[os.PathLike[str] | str] = None,
    docker_binary: Optional[str] = None,
    labels: Optional[Dict[str, str]] = None,
    worker_id: Optional[str] = None,
    name: Optional[str] = None,
    probe_load: bool = True,
    docker_status: Optional[DockerStatus] = None,
) -> CapabilityReport:
    docker = docker_status or detect_docker(docker_binary)
    ready = docker.execution_ready
    disk_path = Path(data_dir) if data_dir else Path.cwd()
    load: Dict[str, object] = {}
    if probe_load:
        load = {
            "cpu_percent": cpu_percent(),
            "memory_used_mb": _used_memory_mb(),
            "running_jobs": 0,
        }
    return CapabilityReport(
        worker_id=worker_id,
        name=name or platform.node() or "worker",
        hostname=platform.node() or "unknown",
        os=normalize_os(),
        os_version=os_version(),
        architecture=normalize_arch(),
        cpu_cores=os.cpu_count() or 1,
        cpu_model=cpu_model(),
        memory_total_mb=total_memory_mb(),
        memory_available_mb=available_memory_mb(),
        disk_available_mb=free_disk_mb(disk_path),
        docker_available=docker.available,
        docker_server_ok=docker.server_ok,
        docker_version=docker.version,
        docker_error=docker.error,
        execution_ready=ready,
        supported_task_types=["coding", "testing", "review"] if ready else [],
        labels=dict(labels or {}),
        python_version=platform.python_version(),
        daemon_version=__version__,
        collected_at=utcnow_iso(),
        load=load,
    )


def _used_memory_mb() -> Optional[int]:
    total = total_memory_mb()
    available = available_memory_mb()
    if total is None or available is None:
        return None
    return max(0, total - available)
