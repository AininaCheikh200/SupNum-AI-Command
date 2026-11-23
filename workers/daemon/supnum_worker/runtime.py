"""Process and Docker execution primitives.

Security invariants enforced here:
- no host Docker socket is ever mounted;
- no ``--privileged``, no added capabilities, no host network by default;
- CPU, memory, PID, tmpfs and wall-clock limits;
- the job workspace is the only writable host path (plus an anonymous tmpfs);
- cancellation terminates the container/process tree, not just the client.
"""

from __future__ import annotations

import logging
import os
import platform
import re
import shutil
import signal
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional

from .config import DockerConfig
from .platform_info import DockerStatus, detect_docker
from .protocol import Job, ResourceLimits
from .redaction import redact

_SAFE_NAME = re.compile(r"[^a-zA-Z0-9_.-]")
_SAFE_ENV_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class ExecutionError(RuntimeError):
    def __init__(self, code: str, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable


class CancellationToken:
    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        self._event.set()

    def is_cancelled(self) -> bool:
        return self._event.is_set()

    def wait(self, timeout: float) -> bool:
        return self._event.wait(timeout)


@dataclass
class CommandOutcome:
    exit_code: Optional[int]
    output: str
    duration_seconds: float
    timed_out: bool = False
    cancelled: bool = False
    container_name: Optional[str] = None


class _OutputBuffer:
    def __init__(self, max_bytes: int = 512_000) -> None:
        self.max_bytes = max_bytes
        self._chunks: List[bytes] = []
        self._size = 0
        self._lock = threading.Lock()

    def append(self, chunk: bytes) -> None:
        if not chunk:
            return
        with self._lock:
            self._chunks.append(chunk)
            self._size += len(chunk)
            while self._size > self.max_bytes and self._chunks:
                removed = self._chunks.pop(0)
                self._size -= len(removed)

    def text(self, tail: int = 100_000) -> str:
        with self._lock:
            data = b"".join(self._chunks)
        return redact(data[-tail:].decode("utf-8", errors="replace"))


def _terminate_tree(process: subprocess.Popen[bytes], grace: float = 5.0) -> None:
    if process.poll() is not None:
        return
    try:
        if platform.system().lower().startswith("win"):
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                check=False,
            )
        else:
            try:
                os.killpg(os.getpgid(process.pid), signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                process.terminate()
            try:
                process.wait(timeout=grace)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    process.kill()
    except Exception:
        try:
            process.kill()
        except Exception:
            pass


def run_process(
    argv: List[str],
    *,
    cwd: Optional[os.PathLike[str] | str] = None,
    env: Optional[Mapping[str, str]] = None,
    timeout_seconds: float = 1800,
    cancel: Optional[CancellationToken] = None,
    logger: Optional[logging.Logger] = None,
    on_cancel: Optional[Callable[[], None]] = None,
    max_output_bytes: int = 512_000,
) -> CommandOutcome:
    if not argv:
        raise ExecutionError("INVALID_COMMAND", "command is empty")
    log = logger or logging.getLogger("supnum_worker.process")
    started = time.monotonic()
    buffer = _OutputBuffer(max_output_bytes)
    creationflags = 0
    popen_kwargs: Dict[str, object] = {}
    if platform.system().lower().startswith("win"):
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )
        popen_kwargs["creationflags"] = creationflags
    else:
        popen_kwargs["start_new_session"] = True

    log.debug("exec: %s", " ".join(redact(part) for part in argv[:6]))
    try:
        process = subprocess.Popen(
            argv,
            cwd=str(cwd) if cwd else None,
            env=dict(env) if env is not None else None,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            **popen_kwargs,
        )
    except OSError as exc:
        raise ExecutionError("PROCESS_START_FAILED", redact(str(exc))) from exc

    def reader() -> None:
        assert process.stdout is not None
        try:
            while True:
                chunk = process.stdout.read(8192)
                if not chunk:
                    break
                buffer.append(chunk)
        except (OSError, ValueError):
            pass

    thread = threading.Thread(target=reader, name="exec-output", daemon=True)
    thread.start()

    deadline = started + max(1.0, float(timeout_seconds))
    timed_out = False
    cancelled = False
    try:
        while True:
            if cancel is not None and cancel.is_cancelled():
                cancelled = True
                if on_cancel:
                    try:
                        on_cancel()
                    except Exception as exc:
                        log.warning("cancel hook failed: %s", exc)
                _terminate_tree(process)
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                if on_cancel:
                    try:
                        on_cancel()
                    except Exception as exc:
                        log.warning("cancel hook failed: %s", exc)
                _terminate_tree(process)
                break
            try:
                process.wait(timeout=min(0.2, remaining))
                break
            except subprocess.TimeoutExpired:
                continue
    finally:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _terminate_tree(process)
        thread.join(timeout=2)

    duration = time.monotonic() - started
    output = buffer.text()
    exit_code = process.returncode
    if cancelled:
        log.info("command cancelled after %.1fs", duration)
    elif timed_out:
        log.warning("command timed out after %.1fs", duration)
    else:
        log.info("command exited with %s in %.1fs", exit_code, duration)
    return CommandOutcome(
        exit_code=exit_code,
        output=output,
        duration_seconds=round(duration, 3),
        timed_out=timed_out,
        cancelled=cancelled,
    )


@dataclass
class DockerInvocation:
    argv: List[str]
    container_name: str
    image: str

    def summary(self) -> str:
        return f"docker image {self.image} (network={_network_label(self.argv)})"


def _network_label(argv: List[str]) -> str:
    try:
        index = argv.index("--network")
        return argv[index + 1]
    except (ValueError, IndexError):
        return "unknown"


def _safe_name(value: str) -> str:
    return _SAFE_NAME.sub("-", value)[:48]


def validate_image_reference(image: str) -> str:
    # Conservative Docker reference validation. Rejects option injection and whitespace.
    if not image or len(image) > 512:
        raise ExecutionError("INVALID_IMAGE", "execution.image is empty or too long")
    if any(ch.isspace() for ch in image) or image.startswith("-"):
        raise ExecutionError("INVALID_IMAGE", "execution.image contains invalid characters")
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._/:@-]*$", image):
        raise ExecutionError("INVALID_IMAGE", f"execution.image {image!r} is not a valid reference")
    return image


def build_docker_argv(
    *,
    docker_binary: str,
    image: str,
    command: List[str],
    workspace: os.PathLike[str] | str,
    workspace_mount: str,
    resource_limits: ResourceLimits,
    environment: Mapping[str, str],
    docker_config: DockerConfig,
    job_id: str,
    worker_id: str,
    allowed_network: Optional[List[str]] = None,
    container_name: Optional[str] = None,
) -> DockerInvocation:
    validate_image_reference(image)
    workspace_path = Path(workspace).resolve()
    if not workspace_path.is_dir():
        raise ExecutionError("WORKSPACE_MISSING", f"workspace {workspace_path} does not exist")
    if not workspace_mount.startswith("/"):
        raise ExecutionError("INVALID_MOUNT", "workspace_mount must be absolute")

    network = docker_config.network_mode
    if allowed_network:
        if not docker_config.allow_network_jobs:
            raise ExecutionError(
                "NETWORK_NOT_ALLOWED",
                "job requests network access but this worker forbids network jobs",
            )
        if network == "none":
            network = "bridge"

    name = container_name or f"supnum-{_safe_name(job_id)}-{uuid.uuid4().hex[:8]}"
    argv: List[str] = [
        docker_binary,
        "run",
        "--rm",
        "--name",
        name,
        "--init",
        "--network",
        network,
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges:true",
        "--pids-limit",
        str(resource_limits.pids),
        "--memory",
        f"{resource_limits.memory_mb}m",
        "--memory-swap",
        f"{resource_limits.memory_mb}m",
        "--cpus",
        f"{resource_limits.cpus:g}",
        "--read-only",
        "--tmpfs",
        f"/tmp:rw,noexec,nosuid,size={max(16, resource_limits.tmpfs_mb)}m",
        "--workdir",
        workspace_mount,
        "--mount",
        f"type=bind,source={workspace_path},target={workspace_mount},rw",
        "--label",
        f"supnum.job_id={_safe_name(job_id)}",
        "--label",
        f"supnum.worker_id={_safe_name(worker_id)}",
        "-e",
        "HOME=/tmp",
    ]
    if docker_config.user:
        if not re.match(r"^[0-9]+(:[0-9]+)?$", docker_config.user):
            raise ExecutionError("INVALID_DOCKER_USER", "docker.user must be uid or uid:gid")
        argv.extend(["--user", docker_config.user])
    for key, value in environment.items():
        if not _SAFE_ENV_KEY.match(key):
            raise ExecutionError("INVALID_ENV", f"invalid environment key {key!r}")
        argv.extend(["-e", f"{key}={value}"])
    argv.append(image)
    argv.extend(command)
    return DockerInvocation(argv=argv, container_name=name, image=image)


class DockerRuntime:
    def __init__(
        self,
        config: DockerConfig,
        logger: Optional[logging.Logger] = None,
        worker_id: str = "unregistered",
        status: Optional[DockerStatus] = None,
    ) -> None:
        self.config = config
        self.logger = logger or logging.getLogger("supnum_worker.docker")
        self.worker_id = worker_id
        self._status = status or detect_docker(config.binary)

    @property
    def binary(self) -> Optional[str]:
        return self._status.binary or shutil.which(self.config.binary or "docker")

    @property
    def status(self) -> DockerStatus:
        return self._status

    @property
    def execution_ready(self) -> bool:
        return self._status.execution_ready

    def refresh(self) -> DockerStatus:
        self._status = detect_docker(self.config.binary)
        return self._status

    def ensure_image(self, image: str, pull: bool = False) -> None:
        binary = self.binary
        if not binary:
            raise ExecutionError("DOCKER_UNAVAILABLE", "docker CLI is not available")
        validate_image_reference(image)
        inspect = subprocess.run(
            [binary, "image", "inspect", image],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=20,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if inspect.returncode == 0:
            return
        if not pull:
            raise ExecutionError(
                "IMAGE_NOT_PRESENT",
                f"Docker image {image} is not present locally; pre-pull it on the worker "
                "or enable docker.pull_images for trusted, pinned images",
            )
        self.logger.info("Pulling Docker image %s", image)
        result = subprocess.run(
            [binary, "pull", image],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=600,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            raise ExecutionError(
                "IMAGE_PULL_FAILED",
                f"docker pull failed for {image}: {redact(result.stderr[-1000:])}",
            )

    def run(
        self,
        job: Job,
        workspace: os.PathLike[str] | str,
        command: List[str],
        timeout_seconds: float,
        cancel: CancellationToken,
        *,
        image: Optional[str] = None,
        worker_id: Optional[str] = None,
    ) -> CommandOutcome:
        if not self.execution_ready:
            raise ExecutionError(
                "NOT_EXECUTION_READY",
                "Docker is unavailable or its daemon is not reachable on this worker",
            )
        binary = self.binary
        if not binary:
            raise ExecutionError("DOCKER_UNAVAILABLE", "docker CLI is not available")
        target_image = image or job.execution.image or self.config.default_image
        if not target_image:
            raise ExecutionError("IMAGE_REQUIRED", "docker execution requires an image")
        invocation = build_docker_argv(
            docker_binary=binary,
            image=target_image,
            command=command,
            workspace=workspace,
            workspace_mount=job.execution.workspace_mount,
            resource_limits=job.resource_limits,
            environment=job.environment,
            docker_config=self.config,
            job_id=job.job_id,
            worker_id=worker_id or self.worker_id,
            allowed_network=job.allowed_network,
        )

        def stop_container() -> None:
            grace = max(0, min(60, job.cancellation_grace_seconds))
            try:
                subprocess.run(
                    [binary, "stop", "-t", str(grace), invocation.container_name],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=grace + 10,
                    check=False,
                )
            except Exception as exc:
                self.logger.warning("docker stop failed: %s", exc)

        try:
            outcome = run_process(
                invocation.argv,
                cwd=workspace,
                timeout_seconds=timeout_seconds,
                cancel=cancel,
                logger=self.logger,
                on_cancel=stop_container,
                max_output_bytes=512_000,
            )
            outcome.container_name = invocation.container_name
            return outcome
        finally:
            # Remove any container left behind even if the docker client died.
            try:
                subprocess.run(
                    [binary, "rm", "-f", invocation.container_name],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=20,
                    check=False,
                )
            except Exception:
                pass


def local_environment(base: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
    """Minimal environment for opt-in local development execution."""
    keep = [
        "PATH",
        "PATHEXT",
        "SYSTEMROOT",
        "SystemRoot",
        "WINDIR",
        "TEMP",
        "TMP",
        "HOME",
        "USERPROFILE",
        "LANG",
        "LC_ALL",
        "PYTHONPATH",
        "PYTHONHOME",
        "VIRTUAL_ENV",
    ]
    env: Dict[str, str] = {}
    source = dict(os.environ) if base is None else dict(base)
    for key in keep:
        if key in source:
            env[key] = source[key]
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    env["SUPNUM_WORKER_LOCAL_EXECUTION"] = "1"
    return env


def run_local(
    job: Job,
    workspace: os.PathLike[str] | str,
    command: List[str],
    timeout_seconds: float,
    cancel: CancellationToken,
    *,
    logger: Optional[logging.Logger] = None,
) -> CommandOutcome:
    argv = command
    cwd = str(workspace)
    if job.execution.shell:
        if platform.system().lower().startswith("win"):
            argv = ["cmd.exe", "/d", "/s", "/c", command[0]]
        else:
            argv = ["/bin/sh", "-lc", command[0]]
    return run_process(
        argv,
        cwd=cwd,
        env=local_environment(),
        timeout_seconds=timeout_seconds,
        cancel=cancel,
        logger=logger,
        max_output_bytes=512_000,
    )
