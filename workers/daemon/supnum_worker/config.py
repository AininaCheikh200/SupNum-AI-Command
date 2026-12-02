"""Configuration loading and validation.

Precedence: CLI overrides > SUPNUM_WORKER_* environment > config file > defaults.
The enrollment token is never persisted in the config file or state.
"""

from __future__ import annotations

import json
import os
import platform
import re
import socket
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional
from urllib.parse import urlparse


class ConfigError(ValueError):
    pass


_BOOL_TRUE = {"1", "true", "yes", "on"}
_BOOL_FALSE = {"0", "false", "no", "off"}
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,62}$")


def default_data_dir() -> Path:
    override = os.environ.get("SUPNUM_WORKER_DATA_DIR")
    if override:
        return Path(override).expanduser()
    if platform.system().lower().startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            return Path(base) / "SupNum" / "Worker"
        return Path.home() / "AppData" / "Local" / "SupNum" / "Worker"
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        return Path("/var/lib/supnum-worker")
    base = os.environ.get("XDG_DATA_HOME")
    if base:
        return Path(base) / "supnum-worker"
    return Path.home() / ".local" / "share" / "supnum-worker"


def default_config_path(data_dir: Optional[Path] = None) -> Path:
    override = os.environ.get("SUPNUM_WORKER_CONFIG")
    if override:
        return Path(override).expanduser()
    if platform.system().lower() == "linux":
        system_path = Path("/etc/supnum-worker/config.json")
        if system_path.is_file():
            return system_path
    base = data_dir or default_data_dir()
    return base / "config.json"


@dataclass
class DockerConfig:
    binary: Optional[str] = None
    default_image: Optional[str] = None
    allow_network_jobs: bool = False
    network_mode: str = "none"
    user: Optional[str] = None
    tmpfs_size_mb: int = 256
    pull_images: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "binary": self.binary,
            "default_image": self.default_image,
            "allow_network_jobs": self.allow_network_jobs,
            "network_mode": self.network_mode,
            "user": self.user,
            "tmpfs_size_mb": self.tmpfs_size_mb,
            "pull_images": self.pull_images,
        }


@dataclass
class WorkerConfig:
    hub_url: str
    data_dir: Path
    config_path: Optional[Path] = None
    name: str = field(default_factory=lambda: socket.gethostname() or "worker")
    heartbeat_interval_seconds: int = 20
    poll_interval_seconds: int = 5
    lease_seconds: int = 90
    hub_outage_grace_seconds: int = 600
    http_timeout_seconds: int = 30
    max_concurrent_jobs: int = 1
    verify_tls: bool = True
    ca_bundle: Optional[str] = None
    allow_insecure_http: bool = False
    allow_unsafe_local_execution: bool = False
    log_level: str = "INFO"
    keep_workspaces: int = 5
    artifact_max_bytes: int = 2_000_000
    artifact_inline_max_bytes: int = 64_000
    max_log_bytes: int = 16_000
    labels: Dict[str, str] = field(default_factory=dict)
    docker: DockerConfig = field(default_factory=DockerConfig)
    # OpenHands runtime used for ``execution.mode == "openhands"``. Point this
    # at the hub's OpenHands service (or a local instance); the API key is
    # optional for a private deployment.
    openhands_url: str = "http://localhost:3000"
    openhands_api_key: Optional[str] = None
    openhands_auto_start: bool = False

    def validate(self) -> None:
        errors: List[str] = []
        parsed = urlparse(self.hub_url or "")
        if not self.hub_url:
            errors.append("hub_url is required")
        elif parsed.scheme not in ("https", "http"):
            errors.append("hub_url must be an https:// URL")
        elif parsed.scheme == "http" and not self.allow_insecure_http:
            errors.append(
                "http:// hub URLs are refused unless allow_insecure_http=true "
                "(development only)"
            )
        if parsed.username or parsed.password:
            errors.append("hub_url must not contain embedded credentials")
        if not _NAME_RE.match(self.name or ""):
            errors.append(
                "name must be 1-63 characters: letters, digits, '.', '_' or '-'"
            )
        if not (5 <= self.heartbeat_interval_seconds <= 300):
            errors.append("heartbeat_interval_seconds must be between 5 and 300")
        if not (1 <= self.poll_interval_seconds <= 120):
            errors.append("poll_interval_seconds must be between 1 and 120")
        if not (30 <= self.lease_seconds <= 3600):
            errors.append("lease_seconds must be between 30 and 3600")
        if self.heartbeat_interval_seconds >= self.lease_seconds:
            errors.append("heartbeat_interval_seconds must be smaller than lease_seconds")
        if not (60 <= self.hub_outage_grace_seconds <= 86400):
            errors.append("hub_outage_grace_seconds must be between 60 and 86400")
        if not (5 <= self.http_timeout_seconds <= 300):
            errors.append("http_timeout_seconds must be between 5 and 300")
        if self.max_concurrent_jobs != 1:
            errors.append(
                "max_concurrent_jobs must be 1: concurrent jobs per worker are not "
                "implemented yet (see coordination/DECISIONS.md D-B002)"
            )
        if self.log_level.upper() not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
            errors.append("log_level must be DEBUG, INFO, WARNING, ERROR or CRITICAL")
        if self.keep_workspaces < 0:
            errors.append("keep_workspaces must be >= 0")
        if self.artifact_max_bytes < 0 or self.artifact_max_bytes > 50_000_000:
            errors.append("artifact_max_bytes must be between 0 and 50000000")
        if self.artifact_inline_max_bytes < 0 or self.artifact_inline_max_bytes > self.artifact_max_bytes:
            errors.append("artifact_inline_max_bytes must be <= artifact_max_bytes")
        if self.docker.network_mode not in ("none", "bridge", "host"):
            errors.append("docker.network_mode must be none, bridge or host")
        if self.docker.network_mode != "none" and not self.docker.allow_network_jobs:
            errors.append(
                "docker.network_mode other than 'none' requires allow_network_jobs=true"
            )
        if errors:
            raise ConfigError("; ".join(errors))

    def public_dict(self) -> Dict[str, Any]:
        return {
            "hub_url": self.hub_url,
            "data_dir": str(self.data_dir),
            "config_path": str(self.config_path) if self.config_path else None,
            "name": self.name,
            "heartbeat_interval_seconds": self.heartbeat_interval_seconds,
            "poll_interval_seconds": self.poll_interval_seconds,
            "lease_seconds": self.lease_seconds,
            "hub_outage_grace_seconds": self.hub_outage_grace_seconds,
            "http_timeout_seconds": self.http_timeout_seconds,
            "max_concurrent_jobs": self.max_concurrent_jobs,
            "verify_tls": self.verify_tls,
            "ca_bundle": self.ca_bundle,
            "allow_insecure_http": self.allow_insecure_http,
            "allow_unsafe_local_execution": self.allow_unsafe_local_execution,
            "log_level": self.log_level,
            "keep_workspaces": self.keep_workspaces,
            "artifact_max_bytes": self.artifact_max_bytes,
            "artifact_inline_max_bytes": self.artifact_inline_max_bytes,
            "labels": dict(self.labels),
            "docker": self.docker.to_dict(),
            "openhands_url": self.openhands_url,
            "openhands_auto_start": self.openhands_auto_start,
            # The API key is never written to config output.
        }


def _parse_bool(value: Any, key: str) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in _BOOL_TRUE:
        return True
    if text in _BOOL_FALSE:
        return False
    raise ConfigError(f"{key} must be a boolean")


def _parse_int(value: Any, key: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{key} must be an integer") from exc


def _merge(base: Dict[str, Any], overlay: Mapping[str, Any]) -> Dict[str, Any]:
    merged = dict(base)
    for key, value in overlay.items():
        if isinstance(value, Mapping) and isinstance(merged.get(key), Mapping):
            merged[key] = _merge(dict(merged[key]), value)
        else:
            merged[key] = value
    return merged


_ENV_KEYS = {
    "SUPNUM_WORKER_HUB_URL": "hub_url",
    "SUPNUM_WORKER_NAME": "name",
    "SUPNUM_WORKER_DATA_DIR": "data_dir",
    "SUPNUM_WORKER_HEARTBEAT_SECONDS": "heartbeat_interval_seconds",
    "SUPNUM_WORKER_POLL_SECONDS": "poll_interval_seconds",
    "SUPNUM_WORKER_LEASE_SECONDS": "lease_seconds",
    "SUPNUM_WORKER_HTTP_TIMEOUT_SECONDS": "http_timeout_seconds",
    "SUPNUM_WORKER_LOG_LEVEL": "log_level",
    "SUPNUM_WORKER_VERIFY_TLS": "verify_tls",
    "SUPNUM_WORKER_CA_BUNDLE": "ca_bundle",
    "SUPNUM_WORKER_ALLOW_INSECURE_HTTP": "allow_insecure_http",
    "SUPNUM_WORKER_ALLOW_UNSAFE_LOCAL": "allow_unsafe_local_execution",
    "SUPNUM_WORKER_DOCKER_BINARY": "docker.binary",
    "SUPNUM_WORKER_DOCKER_IMAGE": "docker.default_image",
    "SUPNUM_WORKER_OPENHANDS_URL": "openhands_url",
    "SUPNUM_WORKER_OPENHANDS_API_KEY": "openhands_api_key",
    "SUPNUM_WORKER_OPENHANDS_AUTO_START": "openhands_auto_start",
}


def env_overrides(environ: Optional[Mapping[str, str]] = None) -> Dict[str, Any]:
    env = environ if environ is not None else os.environ
    result: Dict[str, Any] = {}
    for env_key, config_key in _ENV_KEYS.items():
        if env_key not in env:
            continue
        raw = env[env_key]
        if config_key in ("verify_tls", "allow_insecure_http", "allow_unsafe_local_execution"):
            value: Any = _parse_bool(raw, config_key)
        elif config_key in (
            "heartbeat_interval_seconds",
            "poll_interval_seconds",
            "lease_seconds",
            "http_timeout_seconds",
        ):
            value = _parse_int(raw, config_key)
        else:
            value = raw
        if "." in config_key:
            parent, child = config_key.split(".", 1)
            result.setdefault(parent, {})[child] = value
        else:
            result[config_key] = value
    return result


def load_config(
    config_path: Optional[os.PathLike[str] | str] = None,
    overrides: Optional[Mapping[str, Any]] = None,
    environ: Optional[Mapping[str, str]] = None,
    require_hub: bool = True,
) -> WorkerConfig:
    env = environ if environ is not None else os.environ
    explicit_path = config_path or env.get("SUPNUM_WORKER_CONFIG")
    data_dir = Path(env.get("SUPNUM_WORKER_DATA_DIR", "")).expanduser() if env.get("SUPNUM_WORKER_DATA_DIR") else default_data_dir()
    path = Path(explicit_path).expanduser() if explicit_path else default_config_path(data_dir)

    file_data: Dict[str, Any] = {}
    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ConfigError(f"cannot read config {path}: {exc}") from exc
        if not isinstance(raw, dict):
            raise ConfigError(f"config {path} must contain a JSON object")
        file_data = raw
    elif explicit_path:
        raise ConfigError(f"config file not found: {path}")

    merged = _merge(file_data, env_overrides(env))
    if overrides:
        merged = _merge(merged, {k: v for k, v in overrides.items() if v is not None})

    effective_data_dir = Path(str(merged.get("data_dir") or data_dir)).expanduser()
    if not explicit_path:
        candidate = default_config_path(effective_data_dir)
        if candidate != path:
            if candidate.is_file():
                try:
                    raw_alt = json.loads(candidate.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    raise ConfigError(f"cannot read config {candidate}: {exc}") from exc
                if not isinstance(raw_alt, dict):
                    raise ConfigError(f"config {candidate} must contain a JSON object")
                merged = _merge(_merge(raw_alt, env_overrides(env)), overrides or {})
                effective_data_dir = Path(str(merged.get("data_dir") or data_dir)).expanduser()
            path = candidate

    hub_url = str(merged.get("hub_url") or "")
    if not hub_url and require_hub and explicit_path:
        raise ConfigError("hub_url is required")

    labels_raw = merged.get("labels") or {}
    if not isinstance(labels_raw, Mapping):
        raise ConfigError("labels must be an object of string values")
    labels: Dict[str, str] = {}
    for key, value in labels_raw.items():
        if not isinstance(key, str) or not key.strip():
            raise ConfigError("labels keys must be non-empty strings")
        if isinstance(value, bool):
            labels[key] = "true" if value else "false"
        elif isinstance(value, (str, int, float)):
            labels[key] = str(value)
        else:
            raise ConfigError(f"labels.{key} must be a string, number or boolean")

    docker_raw = merged.get("docker") if isinstance(merged.get("docker"), dict) else {}
    docker = DockerConfig(
        binary=docker_raw.get("binary") or None,
        default_image=docker_raw.get("default_image") or None,
        allow_network_jobs=_parse_bool(docker_raw.get("allow_network_jobs", False), "docker.allow_network_jobs"),
        network_mode=str(docker_raw.get("network_mode", "none")),
        user=docker_raw.get("user") or None,
        tmpfs_size_mb=_parse_int(docker_raw.get("tmpfs_size_mb", 256), "docker.tmpfs_size_mb"),
        pull_images=_parse_bool(docker_raw.get("pull_images", False), "docker.pull_images"),
    )

    config = WorkerConfig(
        hub_url=hub_url,
        data_dir=Path(str(merged.get("data_dir") or effective_data_dir)).expanduser(),
        config_path=path,
        name=str(merged.get("name") or (socket.gethostname() or "worker")),
        heartbeat_interval_seconds=_parse_int(merged.get("heartbeat_interval_seconds", 20), "heartbeat_interval_seconds"),
        poll_interval_seconds=_parse_int(merged.get("poll_interval_seconds", 5), "poll_interval_seconds"),
        lease_seconds=_parse_int(merged.get("lease_seconds", 90), "lease_seconds"),
        hub_outage_grace_seconds=_parse_int(merged.get("hub_outage_grace_seconds", 600), "hub_outage_grace_seconds"),
        http_timeout_seconds=_parse_int(merged.get("http_timeout_seconds", 30), "http_timeout_seconds"),
        max_concurrent_jobs=_parse_int(merged.get("max_concurrent_jobs", 1), "max_concurrent_jobs"),
        verify_tls=_parse_bool(merged.get("verify_tls", True), "verify_tls"),
        ca_bundle=merged.get("ca_bundle") or None,
        allow_insecure_http=_parse_bool(merged.get("allow_insecure_http", False), "allow_insecure_http"),
        allow_unsafe_local_execution=_parse_bool(merged.get("allow_unsafe_local_execution", False), "allow_unsafe_local_execution"),
        log_level=str(merged.get("log_level", "INFO")).upper(),
        keep_workspaces=_parse_int(merged.get("keep_workspaces", 5), "keep_workspaces"),
        artifact_max_bytes=_parse_int(merged.get("artifact_max_bytes", 2_000_000), "artifact_max_bytes"),
        artifact_inline_max_bytes=_parse_int(merged.get("artifact_inline_max_bytes", 64_000), "artifact_inline_max_bytes"),
        max_log_bytes=_parse_int(merged.get("max_log_bytes", 16_000), "max_log_bytes"),
        labels=labels,
        docker=docker,
        openhands_url=str(merged.get("openhands_url") or "http://localhost:3000"),
        openhands_api_key=merged.get("openhands_api_key") or None,
        openhands_auto_start=_parse_bool(
            merged.get("openhands_auto_start", False), "openhands_auto_start"
        ),
    )
    if require_hub:
        config.validate()
    else:
        # Still validate everything that does not depend on the hub.
        if not config.name:
            raise ConfigError("name is required")
    return config


def write_config(config: WorkerConfig, path: Optional[os.PathLike[str] | str] = None) -> Path:
    """Write a secret-free configuration file with restrictive permissions."""
    target = Path(path) if path else (config.config_path or (config.data_dir / "config.json"))
    target.parent.mkdir(parents=True, exist_ok=True)
    data = config.public_dict()
    data.pop("config_path", None)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, target)
    return target
