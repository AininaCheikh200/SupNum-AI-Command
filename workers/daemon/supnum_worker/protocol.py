"""Wire protocol models (provisional v1).

Canonical shapes are owned by Agent A in ``packages/contracts/``. Every wire
mapping lives here so reconciliation is a contained change. See handoff
``coordination/HANDOFFS/B-to-A-001.md``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Mapping, Optional

RESULT_SCHEMA_VERSION = "1"
MAX_ENVIRONMENT_KEYS = 64
MAX_STRING_512 = 512
_JOB_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class ProtocolError(ValueError):
    """Raised when a hub response or job payload violates the protocol."""


def parse_timestamp(value: Any, field_name: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ProtocolError(f"{field_name} must be an RFC 3339 timestamp")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ProtocolError(f"{field_name} is not a valid RFC 3339 timestamp") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def isoformat(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def utcnow_iso() -> str:
    return isoformat(datetime.now(timezone.utc))


def _require(mapping: Mapping[str, Any], key: str, field_name: Optional[str] = None) -> Any:
    if key not in mapping or mapping[key] is None:
        raise ProtocolError(f"missing required field: {field_name or key}")
    return mapping[key]


def _string(value: Any, field_name: str, max_length: int = 4096, allow_empty: bool = True) -> str:
    if not isinstance(value, str):
        raise ProtocolError(f"{field_name} must be a string")
    if len(value) > max_length:
        raise ProtocolError(f"{field_name} exceeds {max_length} characters")
    if not allow_empty and not value.strip():
        raise ProtocolError(f"{field_name} must not be empty")
    return value


def _int(value: Any, field_name: str, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ProtocolError(f"{field_name} must be an integer")
    if not (minimum <= value <= maximum):
        raise ProtocolError(f"{field_name} must be between {minimum} and {maximum}")
    return value


def _float(value: Any, field_name: str, minimum: float, maximum: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ProtocolError(f"{field_name} must be a number")
    result = float(value)
    if not (minimum <= result <= maximum):
        raise ProtocolError(f"{field_name} must be between {minimum} and {maximum}")
    return result


def _string_list(value: Any, field_name: str, max_items: int = 100) -> List[str]:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > max_items:
        raise ProtocolError(f"{field_name} must be a list of at most {max_items} strings")
    result: List[str] = []
    for item in value:
        result.append(_string(item, field_name, max_length=1024))
    return result


def _command(value: Any, field_name: str) -> List[str]:
    if isinstance(value, str):
        raise ProtocolError(f"{field_name} must be a list of arguments, not a shell string")
    if not isinstance(value, list) or not value:
        raise ProtocolError(f"{field_name} must be a non-empty list of arguments")
    return [_string(item, f"{field_name}[{index}]", max_length=4096) for index, item in enumerate(value)]


@dataclass
class Lease:
    token: str
    expires_at: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Lease":
        return cls(
            token=_string(_require(data, "token"), "lease.token", max_length=2048, allow_empty=False),
            expires_at=_string(_require(data, "expires_at"), "lease.expires_at", max_length=64, allow_empty=False),
        )

    def expires_at_dt(self) -> datetime:
        return parse_timestamp(self.expires_at, "lease.expires_at")

    def seconds_remaining(self) -> float:
        return (self.expires_at_dt() - datetime.now(timezone.utc)).total_seconds()


@dataclass
class ResourceLimits:
    cpus: float = 2.0
    memory_mb: int = 4096
    disk_mb: int = 10240
    pids: int = 512
    tmpfs_mb: int = 256

    @classmethod
    def from_dict(cls, data: Optional[Mapping[str, Any]]) -> "ResourceLimits":
        if not data:
            return cls()
        return cls(
            cpus=_float(data.get("cpus", 2.0), "resource_limits.cpus", 0.1, 64.0),
            memory_mb=_int(data.get("memory_mb", 4096), "resource_limits.memory_mb", 128, 262_144),
            disk_mb=_int(data.get("disk_mb", 10240), "resource_limits.disk_mb", 64, 1_048_576),
            pids=_int(data.get("pids", 512), "resource_limits.pids", 32, 65_536),
            tmpfs_mb=_int(data.get("tmpfs_mb", 256), "resource_limits.tmpfs_mb", 16, 16384),
        )


@dataclass
class ExecutionSpec:
    mode: str
    image: Optional[str] = None
    command: List[str] = field(default_factory=list)
    test_commands: List[List[str]] = field(default_factory=list)
    workspace_mount: str = "/workspace"
    shell: bool = False

    @classmethod
    def from_dict(cls, data: Optional[Mapping[str, Any]]) -> "ExecutionSpec":
        if not data:
            raise ProtocolError("missing required field: execution")
        mode = _string(_require(data, "mode"), "execution.mode", max_length=32, allow_empty=False).lower()
        if mode not in ("docker", "local", "openhands"):
            raise ProtocolError("execution.mode must be docker, local or openhands")
        image = data.get("image")
        if image is not None:
            image = _string(image, "execution.image", max_length=512, allow_empty=False)
        raw_command = data.get("command")
        command: List[str] = []
        shell = bool(data.get("shell", False))
        if raw_command is not None:
            if isinstance(raw_command, str):
                if mode != "local":
                    raise ProtocolError("execution.command may be a shell string only in local mode")
                if not raw_command.strip():
                    raise ProtocolError("execution.command must not be empty")
                command = [raw_command]
                shell = True
            else:
                command = _command(raw_command, "execution.command")
                shell = False
        tests_raw = data.get("test_commands") or []
        if not isinstance(tests_raw, list) or len(tests_raw) > 20:
            raise ProtocolError("execution.test_commands must be a list of at most 20 commands")
        test_commands: List[List[str]] = []
        for index, item in enumerate(tests_raw):
            if isinstance(item, str):
                if mode != "local":
                    raise ProtocolError("test command strings are only allowed in local mode")
                test_commands.append([item])
            else:
                test_commands.append(_command(item, f"execution.test_commands[{index}]"))
        mount = _string(data.get("workspace_mount", "/workspace"), "execution.workspace_mount", max_length=256)
        if not mount.startswith("/"):
            raise ProtocolError("execution.workspace_mount must be an absolute container path")
        return cls(
            mode=mode,
            image=image,
            command=command,
            test_commands=test_commands,
            workspace_mount=mount,
            shell=shell,
        )


@dataclass
class Job:
    job_id: str
    task_id: str
    attempt: int
    idempotency_key: str
    objective: str
    execution: ExecutionSpec
    agent_role: str = "unassigned"
    context: str = ""
    acceptance_criteria: List[str] = field(default_factory=list)
    repository: Dict[str, Any] = field(default_factory=dict)
    allowed_tools: List[str] = field(default_factory=list)
    allowed_network: List[str] = field(default_factory=list)
    time_limit_seconds: int = 1800
    model_alias: Optional[str] = None
    resource_limits: ResourceLimits = field(default_factory=ResourceLimits)
    result_schema_version: str = RESULT_SCHEMA_VERSION
    cancellation_grace_seconds: int = 10
    environment: Dict[str, str] = field(default_factory=dict)
    artifact_globs: List[str] = field(default_factory=list)
    approval_required: bool = False
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Job":
        if not isinstance(data, Mapping):
            raise ProtocolError("job must be an object")
        job_id = _string(_require(data, "job_id"), "job_id", max_length=128, allow_empty=False)
        if not _JOB_ID_RE.match(job_id):
            raise ProtocolError("job_id contains unsupported characters")
        task_id = _string(_require(data, "task_id"), "task_id", max_length=128, allow_empty=False)
        attempt = _int(data.get("attempt", 1), "attempt", 1, 100)
        idempotency_key = _string(
            _require(data, "idempotency_key"), "idempotency_key", max_length=512, allow_empty=False
        )
        objective = _string(_require(data, "objective"), "objective", max_length=20000, allow_empty=False)
        execution = ExecutionSpec.from_dict(data.get("execution"))
        repository_raw = data.get("repository") or {}
        if not isinstance(repository_raw, Mapping):
            raise ProtocolError("repository must be an object")
        repository = dict(repository_raw)
        if repository.get("url") is not None:
            repository["url"] = _string(repository["url"], "repository.url", max_length=2048, allow_empty=False)
        if repository.get("base_ref") is not None:
            repository["base_ref"] = _string(repository["base_ref"], "repository.base_ref", max_length=256)
        environment_raw = data.get("environment") or {}
        if not isinstance(environment_raw, Mapping) or len(environment_raw) > MAX_ENVIRONMENT_KEYS:
            raise ProtocolError(f"environment must be an object with at most {MAX_ENVIRONMENT_KEYS} keys")
        environment: Dict[str, str] = {}
        for key, value in environment_raw.items():
            key_text = _string(key, "environment key", max_length=128, allow_empty=False)
            if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key_text):
                raise ProtocolError(f"environment key {key_text!r} is invalid")
            if key_text.upper() in ("DOCKER_HOST", "PATH", "LD_PRELOAD", "LD_LIBRARY_PATH"):
                raise ProtocolError(f"environment key {key_text} is not allowed")
            environment[key_text] = _string(value, f"environment.{key_text}", max_length=8192)

        schema_version = _string(
            data.get("result_schema_version", RESULT_SCHEMA_VERSION),
            "result_schema_version",
            max_length=16,
        )
        if schema_version != RESULT_SCHEMA_VERSION:
            raise ProtocolError(
                f"unsupported result_schema_version {schema_version!r}; "
                f"this daemon implements {RESULT_SCHEMA_VERSION}"
            )

        return cls(
            job_id=job_id,
            task_id=task_id,
            attempt=attempt,
            idempotency_key=idempotency_key,
            objective=objective,
            execution=execution,
            agent_role=_string(data.get("agent_role", "unassigned"), "agent_role", max_length=128),
            context=_string(data.get("context", ""), "context", max_length=100_000),
            acceptance_criteria=_string_list(data.get("acceptance_criteria"), "acceptance_criteria", 100),
            repository=repository,
            allowed_tools=_string_list(data.get("allowed_tools"), "allowed_tools", 100),
            allowed_network=_string_list(data.get("allowed_network"), "allowed_network", 100),
            time_limit_seconds=_int(data.get("time_limit_seconds", 1800), "time_limit_seconds", 30, 86_400),
            model_alias=(
                _string(data["model_alias"], "model_alias", max_length=128)
                if data.get("model_alias") is not None
                else None
            ),
            resource_limits=ResourceLimits.from_dict(data.get("resource_limits")),
            result_schema_version=schema_version,
            cancellation_grace_seconds=_int(
                (data.get("cancellation") or {}).get("grace_seconds", 10)
                if isinstance(data.get("cancellation") or {}, Mapping)
                else 10,
                "cancellation.grace_seconds",
                0,
                300,
            ),
            environment=environment,
            artifact_globs=_string_list(data.get("artifact_globs"), "artifact_globs", 32),
            approval_required=bool(data.get("approval_required", False)),
            raw=dict(data),
        )


@dataclass
class EnrollResponse:
    worker_id: str
    credential: str
    heartbeat_interval_seconds: Optional[int] = None
    poll_interval_seconds: Optional[int] = None
    lease_seconds: Optional[int] = None
    hub_time: Optional[str] = None
    credential_expires_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EnrollResponse":
        return cls(
            worker_id=_string(_require(data, "worker_id"), "worker_id", max_length=128, allow_empty=False),
            credential=_string(_require(data, "credential"), "credential", max_length=4096, allow_empty=False),
            heartbeat_interval_seconds=(
                _int(data["heartbeat_interval_seconds"], "heartbeat_interval_seconds", 5, 300)
                if data.get("heartbeat_interval_seconds") is not None
                else None
            ),
            poll_interval_seconds=(
                _int(data["poll_interval_seconds"], "poll_interval_seconds", 1, 120)
                if data.get("poll_interval_seconds") is not None
                else None
            ),
            lease_seconds=(
                _int(data["lease_seconds"], "lease_seconds", 30, 3600)
                if data.get("lease_seconds") is not None
                else None
            ),
            hub_time=(
                _string(data["hub_time"], "hub_time", max_length=64)
                if data.get("hub_time") is not None
                else None
            ),
            credential_expires_at=(
                _string(data["credential_expires_at"], "credential_expires_at", max_length=64)
                if data.get("credential_expires_at") is not None
                else None
            ),
        )


@dataclass
class HeartbeatResponse:
    server_time: Optional[str] = None
    desired_state: str = "active"
    cancel_job_ids: List[str] = field(default_factory=list)
    config: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Optional[Mapping[str, Any]]) -> "HeartbeatResponse":
        if not data:
            return cls()
        desired = _string(data.get("desired_state", "active"), "desired_state", max_length=32).lower()
        if desired not in ("active", "pause", "drain", "revoke"):
            raise ProtocolError("desired_state must be active, pause, drain or revoke")
        config = data.get("config") or {}
        if not isinstance(config, Mapping):
            raise ProtocolError("heartbeat config must be an object")
        return cls(
            server_time=(
                _string(data["server_time"], "server_time", max_length=64)
                if data.get("server_time") is not None
                else None
            ),
            desired_state=desired,
            cancel_job_ids=_string_list(data.get("cancel_job_ids"), "cancel_job_ids", 10),
            config=dict(config),
        )


@dataclass
class Artifact:
    name: str
    size: int
    sha256: str
    content_base64: Optional[str] = None

    def to_wire(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {"name": self.name, "size": self.size, "sha256": self.sha256}
        if self.content_base64 is not None:
            data["content_base64"] = self.content_base64
        return data


@dataclass
class TestResult:
    command: str
    exit_code: int
    passed: bool
    output_tail: str = ""

    def to_wire(self) -> Dict[str, Any]:
        return {
            "command": self.command,
            "exit_code": self.exit_code,
            "passed": self.passed,
            "output_tail": self.output_tail,
        }


@dataclass
class JobResult:
    job_id: str
    worker_id: str
    status: str
    summary: str
    failure_reason: Optional[str] = None
    changed_files: List[str] = field(default_factory=list)
    branch: Optional[str] = None
    commit: Optional[str] = None
    test_commands: List[str] = field(default_factory=list)
    test_results: List[TestResult] = field(default_factory=list)
    exit_code: Optional[int] = None
    logs_tail: str = ""
    artifacts: List[Artifact] = field(default_factory=list)
    usage: Dict[str, Any] = field(default_factory=dict)
    started_at: str = field(default_factory=utcnow_iso)
    finished_at: str = field(default_factory=utcnow_iso)
    human_decision_requested: bool = False

    def to_wire(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "worker_id": self.worker_id,
            "status": self.status,
            "summary": self.summary,
            "failure_reason": self.failure_reason,
            "changed_files": list(self.changed_files),
            "branch": self.branch,
            "commit": self.commit,
            "test_commands": list(self.test_commands),
            "test_results": [item.to_wire() for item in self.test_results],
            "exit_code": self.exit_code,
            "logs_tail": self.logs_tail,
            "artifacts": [item.to_wire() for item in self.artifacts],
            "usage": dict(self.usage),
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "human_decision_requested": self.human_decision_requested,
        }


@dataclass
class FailureReport:
    code: str
    message: str
    retryable: bool = False
    logs_tail: str = ""

    def to_wire(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "retryable": self.retryable,
            "logs_tail": self.logs_tail,
        }
