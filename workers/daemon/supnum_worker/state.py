"""Durable local daemon state and result outbox.

The outbox keeps a completed or failed job result until the hub acknowledges it,
so a network outage or hub restart cannot silently lose evidence. Writes are
atomic (temp file + fsync + replace).
"""

from __future__ import annotations

import calendar
import hashlib
import json
import logging
import os
import re
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

_SAFE_JOB_ID = re.compile(r"[^A-Za-z0-9._-]")


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


@dataclass
class DaemonState:
    schema_version: int = 1
    worker_id: Optional[str] = None
    desired_state: str = "active"
    last_heartbeat_at: Optional[str] = None
    last_poll_at: Optional[str] = None
    current_job: Optional[Dict[str, Any]] = None
    completed_job_ids: List[str] = field(default_factory=list)
    consecutive_poll_failures: int = 0
    updated_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DaemonState":
        known = {
            "schema_version",
            "worker_id",
            "desired_state",
            "last_heartbeat_at",
            "last_poll_at",
            "current_job",
            "completed_job_ids",
            "consecutive_poll_failures",
            "updated_at",
        }
        clean = {key: value for key, value in data.items() if key in known}
        state = cls(**clean)
        if not isinstance(state.completed_job_ids, list):
            state.completed_job_ids = []
        state.completed_job_ids = [str(item) for item in state.completed_job_ids][-200:]
        if not isinstance(state.current_job, (dict, type(None))):
            state.current_job = None
        return state


class StateStore:
    def __init__(self, data_dir: os.PathLike[str] | str, logger: Optional[logging.Logger] = None) -> None:
        self.path = Path(data_dir) / "state.json"
        self.logger = logger or logging.getLogger("supnum_worker.state")
        self._lock = threading.RLock()
        self._state = DaemonState()

    @property
    def state(self) -> DaemonState:
        with self._lock:
            return self._state

    def load(self) -> DaemonState:
        with self._lock:
            if not self.path.is_file():
                self._state = DaemonState()
                return self._state
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(raw, dict):
                    raise ValueError("state is not an object")
                self._state = DaemonState.from_dict(raw)
            except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
                self.logger.error("State file %s is unreadable (%s); starting with empty state", self.path, exc)
                corrupt = self.path.with_suffix(".corrupt")
                try:
                    os.replace(self.path, corrupt)
                except OSError:
                    pass
                self._state = DaemonState()
            return self._state

    def save(self) -> None:
        with self._lock:
            self._state.updated_at = _now()
            _atomic_write(self.path, json.dumps(self._state.to_dict(), indent=2).encode("utf-8"))

    def set_worker_id(self, worker_id: str) -> None:
        with self._lock:
            self._state.worker_id = worker_id
            self.save()

    def set_desired_state(self, desired: str) -> None:
        with self._lock:
            self._state.desired_state = desired
            self.save()

    def set_current_job(self, job: Optional[Dict[str, Any]]) -> None:
        with self._lock:
            self._state.current_job = job
            self.save()

    def mark_heartbeat(self) -> None:
        with self._lock:
            self._state.last_heartbeat_at = _now()
            self.save()

    def mark_poll(self, failed: bool = False) -> None:
        with self._lock:
            self._state.last_poll_at = _now()
            self._state.consecutive_poll_failures = (
                self._state.consecutive_poll_failures + 1 if failed else 0
            )
            self.save()

    def mark_completed(self, job_id: str) -> None:
        with self._lock:
            ids = [item for item in self._state.completed_job_ids if item != job_id]
            ids.append(job_id)
            self._state.completed_job_ids = ids[-200:]
            if self._state.current_job and self._state.current_job.get("job_id") == job_id:
                self._state.current_job = None
            self.save()

    def was_completed(self, job_id: str) -> bool:
        with self._lock:
            return job_id in self._state.completed_job_ids


@dataclass
class OutboxItem:
    kind: str
    job_id: str
    lease_token: str
    idempotency_key: str
    payload: Dict[str, Any]
    created_at: str = field(default_factory=lambda: _now())
    attempts: int = 0
    last_error: Optional[str] = None
    next_attempt_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OutboxItem":
        if data.get("kind") not in ("complete", "fail"):
            raise ValueError("kind must be complete or fail")
        for key in ("job_id", "lease_token", "idempotency_key"):
            if not isinstance(data.get(key), str) or not data[key]:
                raise ValueError(f"missing {key}")
        payload = data.get("payload")
        if not isinstance(payload, dict):
            raise ValueError("payload must be an object")
        return cls(
            kind=data["kind"],
            job_id=data["job_id"],
            lease_token=data["lease_token"],
            idempotency_key=data["idempotency_key"],
            payload=payload,
            created_at=str(data.get("created_at") or _now()),
            attempts=int(data.get("attempts") or 0),
            last_error=data.get("last_error"),
            next_attempt_at=data.get("next_attempt_at"),
        )


class Outbox:
    def __init__(self, data_dir: os.PathLike[str] | str, logger: Optional[logging.Logger] = None) -> None:
        self.directory = Path(data_dir) / "outbox"
        self.logger = logger or logging.getLogger("supnum_worker.outbox")
        self._lock = threading.RLock()

    def _path(self, job_id: str) -> Path:
        # Sanitising alone is ambiguous ("a:b" and "a_b"), so include a digest.
        # Without it, two pending results could overwrite each other and evidence
        # for one job would be silently lost.
        safe = _SAFE_JOB_ID.sub("_", job_id)[:96] or "job"
        digest = hashlib.sha256(job_id.encode("utf-8")).hexdigest()[:16]
        return self.directory / f"{safe}-{digest}.json"

    def _legacy_path(self, job_id: str) -> Path:
        safe = _SAFE_JOB_ID.sub("_", job_id)[:128]
        return self.directory / f"{safe}.json"

    def _find_path(self, job_id: str) -> Path:
        path = self._path(job_id)
        if path.is_file():
            return path
        legacy = self._legacy_path(job_id)
        if legacy.is_file():
            return legacy
        return path

    def enqueue(self, item: OutboxItem) -> Path:
        with self._lock:
            self.directory.mkdir(parents=True, exist_ok=True)
            path = self._path(item.job_id)
            _atomic_write(path, json.dumps(item.to_dict(), indent=2).encode("utf-8"))
            self.logger.warning(
                "Buffered %s for job %s in the local outbox", item.kind, item.job_id
            )
            return path

    def list_pending(self) -> List[OutboxItem]:
        with self._lock:
            if not self.directory.is_dir():
                return []
            items: List[OutboxItem] = []
            for path in sorted(self.directory.glob("*.json")):
                try:
                    raw = json.loads(path.read_text(encoding="utf-8"))
                    items.append(OutboxItem.from_dict(raw))
                except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
                    self.logger.error("Unreadable outbox entry %s: %s", path, exc)
                    try:
                        os.replace(path, path.with_suffix(".corrupt"))
                    except OSError:
                        pass
            items.sort(key=lambda item: item.created_at)
            return items

    def remove(self, item: OutboxItem) -> None:
        with self._lock:
            for path in (self._path(item.job_id), self._legacy_path(item.job_id)):
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass

    def record_attempt(self, item: OutboxItem, error: Optional[str]) -> None:
        with self._lock:
            item.attempts += 1
            item.last_error = error
            delay = min(300, 5 * (2 ** min(item.attempts, 6)))
            item.next_attempt_at = time.strftime(
                "%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + delay)
            )
            existing = self._find_path(item.job_id)
            if existing.is_file():
                # Migrate an old-format entry to the collision-safe name atomically.
                target = self._path(item.job_id)
                _atomic_write(target, json.dumps(item.to_dict(), indent=2).encode("utf-8"))
                if existing != target:
                    try:
                        existing.unlink()
                    except FileNotFoundError:
                        pass

    def is_due(self, item: OutboxItem) -> bool:
        if not item.next_attempt_at:
            return True
        try:
            return time.time() >= calendar.timegm(time.strptime(item.next_attempt_at, "%Y-%m-%dT%H:%M:%SZ"))
        except (ValueError, OverflowError):
            return True

    def has(self, job_id: str) -> bool:
        with self._lock:
            return self._find_path(job_id).is_file()

    def count(self) -> int:
        with self._lock:
            return len(list(self.directory.glob("*.json"))) if self.directory.is_dir() else 0


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
