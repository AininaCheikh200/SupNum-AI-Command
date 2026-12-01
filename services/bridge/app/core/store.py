"""SQLite persistence for the bridge hub.

Only the standard library is used. One connection per process is guarded by a
re-entrant lock so FastAPI's sync/async worker threads can safely share it.
``:memory:`` selects the test mode; file databases default to the configured
data directory and are created on first use.
"""

from __future__ import annotations

import json
import secrets
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from app.core import timeutil
from app.core.config import Settings, get_settings
from app.core.security import hash_token, issue_token

ADMIN_SUBJECT = "bootstrap-admin"


def _dumps(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def _loads(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


class Store:
    """Thread-safe SQLite store backing all bridge endpoints."""

    def __init__(
        self,
        path: str | None = None,
        *,
        settings: Settings | None = None,
        bootstrap_admin_token: str | None = None,
        bootstrap_enrollment_token: str | None = None,
    ) -> None:
        config = settings or get_settings()
        self.path = path if path is not None else config.db_path
        self.settings = config
        self._lock = threading.RLock()
        if self.path != ":memory:":
            parent = Path(self.path).expanduser().parent
            if str(parent) not in ("", "."):
                parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path, timeout=5.0, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        if self.path != ":memory:":
            self._conn.execute("PRAGMA journal_mode=WAL")
        self._init_schema()
        if bootstrap_admin_token is not None:
            self._seed_admin(bootstrap_admin_token)
        else:
            self._seed_admin(None)
        if bootstrap_enrollment_token:
            self.create_enrollment_token(bootstrap_enrollment_token, label="bootstrap")

    # ---------------------------------------------------------------- lifecycle

    def _init_schema(self) -> None:
        with self.transaction() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS enrollment_tokens (
                    token_hash TEXT PRIMARY KEY,
                    label TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    expires_at TEXT,
                    used_at TEXT
                );
                CREATE TABLE IF NOT EXISTS tokens (
                    token_hash TEXT PRIMARY KEY,
                    subject TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    worker_id TEXT,
                    roles_json TEXT NOT NULL DEFAULT '[]',
                    caps_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    expires_at TEXT,
                    revoked INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS workers (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL DEFAULT '',
                    hostname TEXT,
                    os TEXT,
                    os_version TEXT,
                    architecture TEXT,
                    daemon_version TEXT,
                    capabilities TEXT NOT NULL DEFAULT '{}',
                    report TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL DEFAULT 'enrolled',
                    desired_state TEXT NOT NULL DEFAULT 'active',
                    enrolled_at TEXT NOT NULL,
                    last_heartbeat_at TEXT,
                    current_job_id TEXT,
                    paused INTEGER NOT NULL DEFAULT 0,
                    revoked INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    status TEXT NOT NULL DEFAULT 'queued',
                    data TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    task_id TEXT,
                    status TEXT NOT NULL DEFAULT 'queued',
                    worker_id TEXT,
                    payload TEXT NOT NULL,
                    result TEXT,
                    failure TEXT,
                    progress TEXT NOT NULL DEFAULT '[]',
                    lease_hash TEXT,
                    lease_expires_at TEXT,
                    cancel_requested INTEGER NOT NULL DEFAULT 0,
                    cancel_acked INTEGER NOT NULL DEFAULT 0,
                    completion_key TEXT,
                    attempt INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    finished_at TEXT,
                    paperclip_notified INTEGER NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS jobs_status_idx ON jobs(status);
                CREATE INDEX IF NOT EXISTS jobs_worker_idx ON jobs(worker_id);
                CREATE TABLE IF NOT EXISTS approvals (
                    id TEXT PRIMARY KEY,
                    status TEXT NOT NULL DEFAULT 'pending',
                    data TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    decided_at TEXT
                );
                CREATE TABLE IF NOT EXISTS objectives (
                    id TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id TEXT PRIMARY KEY,
                    at TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'info',
                    type TEXT NOT NULL DEFAULT 'info',
                    message TEXT NOT NULL DEFAULT '',
                    task_id TEXT,
                    worker_id TEXT,
                    actor TEXT,
                    data TEXT NOT NULL DEFAULT '{}'
                );
                CREATE TABLE IF NOT EXISTS catalog (
                    kind TEXT NOT NULL,
                    id TEXT NOT NULL,
                    data TEXT NOT NULL,
                    PRIMARY KEY (kind, id)
                );
                CREATE TABLE IF NOT EXISTS state (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            try:
                yield self._conn
                self._conn.commit()
            except BaseException:
                self._conn.rollback()
                raise

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _seed_admin(self, token: str | None) -> None:
        with self.transaction() as conn:
            conn.execute("DELETE FROM tokens WHERE subject = ?", (ADMIN_SUBJECT,))
            if token:
                conn.execute(
                    "INSERT OR REPLACE INTO tokens "
                    "(token_hash, subject, kind, worker_id, roles_json, caps_json, created_at, expires_at, revoked) "
                    "VALUES (?, ?, 'admin', NULL, ?, ?, ?, NULL, 0)",
                    (
                        hash_token(token),
                        ADMIN_SUBJECT,
                        _dumps(["admin", "captain"]),
                        _dumps(["*"]),
                        timeutil.iso(),
                    ),
                )

    # ------------------------------------------------------------ enrollment/auth

    def create_enrollment_token(self, token: str | None = None, *, label: str = "admin") -> str:
        token = token or f"enr_{secrets.token_urlsafe(24)}"
        with self.transaction() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO enrollment_tokens "
                "(token_hash, label, created_at, expires_at, used_at) "
                "VALUES (?, ?, ?, NULL, NULL)",
                (
                    hash_token(token),
                    label,
                    timeutil.iso(),
                ),
            )
        return token

    def consume_enrollment_token(self, token: str) -> str | None:
        """Atomically consume a one-time token; return its label on success."""
        token_hash = hash_token(token)
        with self.transaction() as conn:
            row = conn.execute(
                "SELECT label, expires_at, used_at FROM enrollment_tokens WHERE token_hash = ?",
                (token_hash,),
            ).fetchone()
            if row is None or row["used_at"] or timeutil.is_expired(row["expires_at"]):
                return None
            conn.execute(
                "UPDATE enrollment_tokens SET used_at = ? WHERE token_hash = ?",
                (timeutil.iso(), token_hash),
            )
            return str(row["label"] or "")

    def issue_token(
        self,
        subject: str,
        *,
        kind: str = "admin",
        roles: tuple[str, ...] = (),
        caps: tuple[str, ...] = (),
        worker_id: str | None = None,
    ) -> str:
        token = issue_token(subject, kind=kind, roles=roles, caps=caps)
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO tokens "
                "(token_hash, subject, kind, worker_id, roles_json, caps_json, created_at, expires_at, revoked) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, NULL, 0)",
                (
                    hash_token(token),
                    subject,
                    kind,
                    worker_id,
                    _dumps(sorted(set(roles))),
                    _dumps(sorted(set(caps))),
                    timeutil.iso(),
                ),
            )
        return token

    def token_record(self, token: str) -> dict[str, Any] | None:
        token_hash = hash_token(token)
        with self.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM tokens WHERE token_hash = ?", (token_hash,)
            ).fetchone()
        return dict(row) if row is not None else None

    def revoke_token(self, token_hash: str) -> None:
        with self.transaction() as conn:
            conn.execute("UPDATE tokens SET revoked = 1 WHERE token_hash = ?", (token_hash,))

    def revoke_worker_tokens(self, worker_id: str) -> int:
        with self.transaction() as conn:
            cursor = conn.execute(
                "UPDATE tokens SET revoked = 1 WHERE worker_id = ? AND revoked = 0", (worker_id,)
            )
            return cursor.rowcount

    # ------------------------------------------------------------------- workers

    def insert_worker(self, worker_id: str, *, credential_hash: str, profile: dict[str, Any]) -> None:
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO workers "
                "(id, name, hostname, os, os_version, architecture, daemon_version, capabilities, "
                " report, status, desired_state, enrolled_at, last_heartbeat_at, current_job_id, paused, revoked) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, '{}', 'online', 'active', ?, NULL, NULL, 0, 0)",
                (
                    worker_id,
                    str(profile.get("name") or worker_id),
                    profile.get("hostname"),
                    profile.get("os"),
                    profile.get("os_version"),
                    profile.get("architecture"),
                    profile.get("daemon_version"),
                    _dumps(profile.get("capabilities") or {}),
                    timeutil.iso(),
                ),
            )
            # The credential hash column lives in tokens; an explicit tie is
            # made by storing the same hash in the worker's token row.
            conn.execute(
                "UPDATE tokens SET worker_id = ? WHERE token_hash = ?",
                (worker_id, credential_hash),
            )

    def get_worker(self, worker_id: str) -> dict[str, Any] | None:
        with self.transaction() as conn:
            row = conn.execute("SELECT * FROM workers WHERE id = ?", (worker_id,)).fetchone()
        return self._worker_dict(row) if row is not None else None

    def list_workers(self) -> list[dict[str, Any]]:
        with self.transaction() as conn:
            rows = conn.execute("SELECT * FROM workers ORDER BY enrolled_at, id").fetchall()
        return [self._worker_dict(row) for row in rows]

    def update_worker(self, worker_id: str, **fields: Any) -> None:
        if not fields:
            return
        allowed = {
            "name", "hostname", "os", "os_version", "architecture", "daemon_version",
            "capabilities", "report", "status", "desired_state", "last_heartbeat_at",
            "current_job_id", "paused", "revoked",
        }
        updates = {key: value for key, value in fields.items() if key in allowed}
        if not updates:
            return
        if "capabilities" in updates and not isinstance(updates["capabilities"], str):
            updates["capabilities"] = _dumps(updates["capabilities"])
        if "report" in updates and not isinstance(updates["report"], str):
            updates["report"] = _dumps(updates["report"])
        assignments = ", ".join(f"{key} = ?" for key in updates)
        with self.transaction() as conn:
            conn.execute(
                f"UPDATE workers SET {assignments} WHERE id = ?",
                (*updates.values(), worker_id),
            )

    @staticmethod
    def _worker_dict(row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["capabilities"] = _loads(data.get("capabilities"), {})
        data["report"] = _loads(data.get("report"), {})
        data["paused"] = bool(data.get("paused"))
        data["revoked"] = bool(data.get("revoked"))
        return data

    # --------------------------------------------------------------------- tasks

    def insert_task(self, task_id: str, data: dict[str, Any], status: str | None = None) -> None:
        now = timeutil.iso()
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO tasks (id, status, data, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (task_id, status or str(data.get("status") or "queued"), _dumps(data), now, now),
            )

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        with self.transaction() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return self._task_dict(row) if row is not None else None

    def list_tasks(self) -> list[dict[str, Any]]:
        with self.transaction() as conn:
            rows = conn.execute("SELECT * FROM tasks ORDER BY created_at, id").fetchall()
        return [self._task_dict(row) for row in rows]

    def update_task(self, task_id: str, **fields: Any) -> None:
        with self.transaction() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if row is None:
                return
            data = _loads(row["data"], {})
            status = fields.pop("status", row["status"])
            data.update(fields)
            conn.execute(
                "UPDATE tasks SET status = ?, data = ?, updated_at = ? WHERE id = ?",
                (status, _dumps(data), timeutil.iso(), task_id),
            )

    @staticmethod
    def _task_dict(row: sqlite3.Row) -> dict[str, Any]:
        data = _loads(row["data"], {})
        data["id"] = row["id"]
        data["status"] = row["status"]
        data.setdefault("created_at", row["created_at"])
        data.setdefault("updated_at", row["updated_at"])
        return data

    # ---------------------------------------------------------------------- jobs

    def insert_job(self, job_id: str, *, task_id: str | None, payload: dict[str, Any]) -> None:
        now = timeutil.iso()
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO jobs (id, task_id, status, worker_id, payload, attempt, created_at, updated_at) "
                "VALUES (?, ?, 'queued', NULL, ?, ?, ?, ?)",
                (job_id, task_id, _dumps(payload), int(payload.get("attempt") or 1), now, now),
            )

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self.transaction() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return self._job_dict(row) if row is not None else None

    def list_jobs(self) -> list[dict[str, Any]]:
        with self.transaction() as conn:
            rows = conn.execute("SELECT * FROM jobs ORDER BY created_at, id").fetchall()
        return [self._job_dict(row) for row in rows]

    def update_job(self, job_id: str, **fields: Any) -> None:
        allowed = {
            "status", "worker_id", "result", "failure", "progress", "lease_hash",
            "lease_expires_at", "cancel_requested", "cancel_acked", "completion_key",
            "attempt", "updated_at", "finished_at", "paperclip_notified",
        }
        updates = {key: value for key, value in fields.items() if key in allowed}
        if not updates:
            return
        for key in ("result", "failure", "progress"):
            if key in updates and not isinstance(updates[key], str):
                updates[key] = _dumps(updates[key])
        updates.setdefault("updated_at", timeutil.iso())
        assignments = ", ".join(f"{key} = ?" for key in updates)
        with self.transaction() as conn:
            conn.execute(
                f"UPDATE jobs SET {assignments} WHERE id = ?", (*updates.values(), job_id)
            )

    @staticmethod
    def _job_dict(row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["payload"] = _loads(data.get("payload"), {})
        data["result"] = _loads(data.get("result"), None)
        data["failure"] = _loads(data.get("failure"), None)
        data["progress"] = _loads(data.get("progress"), [])
        data["cancel_requested"] = bool(data.get("cancel_requested"))
        data["cancel_acked"] = bool(data.get("cancel_acked"))
        return data

    # ------------------------------------------------------------------ approvals

    def upsert_approval(self, approval_id: str, data: dict[str, Any], status: str) -> None:
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO approvals (id, status, data, created_at, decided_at) "
                "VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET status = excluded.status, "
                "data = excluded.data, decided_at = excluded.decided_at",
                (
                    approval_id,
                    status,
                    _dumps(data),
                    str(data.get("created_at") or timeutil.iso()),
                    data.get("decided_at"),
                ),
            )

    def get_approval(self, approval_id: str) -> dict[str, Any] | None:
        with self.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM approvals WHERE id = ?", (approval_id,)
            ).fetchone()
        return self._approval_dict(row) if row is not None else None

    def list_approvals(self) -> list[dict[str, Any]]:
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM approvals ORDER BY created_at, id"
            ).fetchall()
        return [self._approval_dict(row) for row in rows]

    @staticmethod
    def _approval_dict(row: sqlite3.Row) -> dict[str, Any]:
        data = _loads(row["data"], {})
        data["id"] = row["id"]
        data["status"] = row["status"]
        return data

    # ----------------------------------------------------------- objectives/events

    def insert_objective(self, objective_id: str, data: dict[str, Any]) -> None:
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO objectives (id, data, created_at) VALUES (?, ?, ?)",
                (objective_id, _dumps(data), timeutil.iso()),
            )

    def list_objectives(self) -> list[dict[str, Any]]:
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM objectives ORDER BY created_at, id"
            ).fetchall()
        return [_loads(row["data"], {}) for row in rows]

    def insert_event(
        self,
        message: str,
        *,
        severity: str = "info",
        event_type: str = "info",
        task_id: str | None = None,
        worker_id: str | None = None,
        actor: str | None = None,
        **extra: Any,
    ) -> dict[str, Any]:
        event = {
            "id": f"evt_{secrets.token_hex(8)}",
            "at": timeutil.iso(),
            "severity": severity,
            "type": event_type,
            "message": message,
            "task_id": task_id,
            "worker_id": worker_id,
            "actor": actor,
            **extra,
        }
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO events (id, at, severity, type, message, task_id, worker_id, actor, data) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    event["id"], event["at"], severity, event_type, message,
                    task_id, worker_id, actor, _dumps(extra),
                ),
            )
        return event

    def list_events(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM events ORDER BY at DESC, id DESC LIMIT ?", (limit,)
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item.update(_loads(item.get("data"), {}))
            item.pop("data", None)
            result.append(item)
        return result

    # ------------------------------------------------------------------ misc state

    def get_state(self, key: str, default: Any = None) -> Any:
        with self.transaction() as conn:
            row = conn.execute("SELECT value FROM state WHERE key = ?", (key,)).fetchone()
        return _loads(row["value"], default) if row is not None else default

    def set_state(self, key: str, value: Any) -> None:
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO state (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, _dumps(value)),
            )

    def upsert_catalog(self, kind: str, item_id: str, data: dict[str, Any]) -> None:
        with self.transaction() as conn:
            conn.execute(
                "INSERT INTO catalog (kind, id, data) VALUES (?, ?, ?) "
                "ON CONFLICT(kind, id) DO UPDATE SET data = excluded.data",
                (kind, item_id, _dumps(data)),
            )

    def list_catalog(self, kind: str) -> list[dict[str, Any]]:
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT data FROM catalog WHERE kind = ? ORDER BY id", (kind,)
            ).fetchall()
        return [_loads(row["data"], {}) for row in rows]


# Module-level store singleton for FastAPI lifespan
_store_instance: Store | None = None


def set_store(store: Store) -> None:
    global _store_instance
    _store_instance = store


def get_store() -> Store:
    if _store_instance is None:
        raise RuntimeError("Store not initialized. Call set_store() first.")
    return _store_instance
