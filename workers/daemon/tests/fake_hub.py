"""A minimal in-process fake SUPNUM bridge for daemon tests.

It implements the provisional worker protocol and records every request, so
tests assert on actual HTTP exchanges rather than mocked client methods.
"""

from __future__ import annotations

import json
import secrets
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class FakeHubState:
    def __init__(self, heartbeat_interval: int = 20, poll_interval: int = 5, lease_seconds: int = 90) -> None:
        self.lock = threading.RLock()
        self.heartbeat_interval = heartbeat_interval
        self.poll_interval = poll_interval
        self.lease_seconds = lease_seconds
        self.enrollment_tokens: Dict[str, str] = {}
        self.redirect_to: Optional[str] = None
        self.workers: Dict[str, Dict[str, Any]] = {}
        self.credentials: Dict[str, str] = {}
        self.jobs: List[Dict[str, Any]] = []
        self.leases: Dict[str, Dict[str, Any]] = {}
        self.progress: Dict[str, List[Dict[str, Any]]] = {}
        self.completions: Dict[str, Dict[str, Any]] = {}
        self.failures: Dict[str, Dict[str, Any]] = {}
        self.cancel_acks: Dict[str, Dict[str, Any]] = {}
        self.heartbeats: List[Dict[str, Any]] = []
        self.requests: List[Dict[str, Any]] = []
        self.fail_next: Dict[str, List[Tuple[int, Dict[str, Any]]]] = {}
        self.desired_state = "active"
        self.cancel_job_ids: List[str] = []
        self.revoked: List[str] = []

    def add_enrollment_token(self, token: Optional[str] = None, name: str = "worker") -> str:
        token = token or f"enroll_{secrets.token_urlsafe(16)}"
        with self.lock:
            self.enrollment_tokens[token] = name
        return token

    def queue_job(self, job: Dict[str, Any]) -> Dict[str, Any]:
        with self.lock:
            self.jobs.append(job)
        return job

    def take_failure(self, path: str) -> Optional[Tuple[int, Dict[str, Any]]]:
        with self.lock:
            entries = self.fail_next.get(path)
            if not entries:
                return None
            return entries.pop(0)

    def wait_for(self, predicate, timeout: float = 10.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            with self.lock:
                if predicate(self):
                    return True
            time.sleep(0.05)
        with self.lock:
            return bool(predicate(self))


class _Handler(BaseHTTPRequestHandler):
    server_version = "FakeSupnumHub/1.0"

    @property
    def state(self) -> FakeHubState:
        return self.server.hub_state  # type: ignore[attr-defined]

    def log_message(self, fmt, *args) -> None:  # noqa: ANN001
        return

    def _json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _empty(self, status: int) -> None:
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}

    def _record(self, path: str, body: Optional[Dict[str, Any]]) -> None:
        with self.state.lock:
            self.state.requests.append(
                {
                    "method": self.command,
                    "path": path,
                    "body": body,
                    "authorization": self.headers.get("Authorization"),
                }
            )

    def _authorized(self, worker_id_expected: Optional[str] = None) -> bool:
        header = self.headers.get("Authorization") or ""
        if not header.startswith("Bearer "):
            return False
        credential = header[len("Bearer ") :]
        with self.state.lock:
            worker_id = next(
                (wid for wid, cred in self.state.credentials.items() if cred == credential),
                None,
            )
        if worker_id is None:
            return False
        header_worker = self.headers.get("X-SupNum-Worker-Id")
        if header_worker and header_worker != worker_id:
            return False
        if worker_id_expected and worker_id != worker_id_expected:
            return False
        return True

    def _fail_if_configured(self, path: str) -> bool:
        entry = self.state.take_failure(path)
        if entry is None:
            return False
        status, payload = entry
        self._json(status, payload)
        return True

    # ------------------------------------------------------------------ GET
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/redirect":
            self._record(path, None)
            self.send_response(302)
            self.send_header("Location", self.state.redirect_to or "http://127.0.0.1:9/leak")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path == "/health":
            self._record(path, None)
            self._json(200, {"status": "ok", "service": "fake-supnum-hub"})
            return
        if path == "/v1/workers/me":
            if not self._authorized():
                self._json(401, {"error": {"code": "UNAUTHORIZED", "message": "bad credential"}})
                return
            self._record(path, None)
            self._json(200, {"worker_id": "me", "status": "active"})
            return
        if path == "/v1/workers/jobs/next":
            if not self._authorized():
                self._json(401, {"error": {"code": "UNAUTHORIZED", "message": "bad credential"}})
                return
            self._record(path, None)
            if self._fail_if_configured(path):
                return
            query = parse_qs(parsed.query)
            _ = query.get("timeout_seconds")
            with self.state.lock:
                if not self.state.jobs:
                    self._empty(204)
                    return
                job = self.state.jobs.pop(0)
                lease_token = f"lease_{secrets.token_urlsafe(18)}"
                expires = _iso(datetime.now(timezone.utc) + timedelta(seconds=self.state.lease_seconds))
                self.state.leases[lease_token] = {
                    "job_id": job["job_id"],
                    "expires_at": expires,
                    "completed": False,
                }
            self._json(200, {"job": job, "lease": {"token": lease_token, "expires_at": expires}})
            return
        self._json(404, {"error": {"code": "NOT_FOUND", "message": path}})

    # ------------------------------------------------------------------ POST
    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._read_json()
        self._record(path, body)
        if self._fail_if_configured(path):
            return

        if path == "/v1/workers/enroll":
            token = str(body.get("enrollment_token") or "")
            header_token = self.headers.get("X-Enrollment-Token")
            with self.state.lock:
                expected = self.state.enrollment_tokens.pop(token, None) if token else None
            if expected is None:
                self._json(
                    401,
                    {"error": {"code": "INVALID_ENROLLMENT_TOKEN", "message": "invalid or reused token"}},
                )
                return
            if header_token and header_token != token:
                self._json(400, {"error": {"code": "TOKEN_MISMATCH", "message": "header/body token mismatch"}})
                return
            worker_id = f"wrk_{uuid.uuid4().hex[:12]}"
            credential = f"cred_{secrets.token_urlsafe(24)}"
            with self.state.lock:
                self.state.workers[worker_id] = {
                    "worker_id": worker_id,
                    "name": body.get("name"),
                    "hostname": body.get("hostname"),
                    "os": body.get("os"),
                    "capabilities": body.get("capabilities"),
                }
                self.state.credentials[worker_id] = credential
            self._json(
                201,
                {
                    "worker_id": worker_id,
                    "credential": credential,
                    "heartbeat_interval_seconds": self.state.heartbeat_interval,
                    "poll_interval_seconds": self.state.poll_interval,
                    "lease_seconds": self.state.lease_seconds,
                    "hub_time": _iso(datetime.now(timezone.utc)),
                    "credential_expires_at": None,
                },
            )
            return

        if not self._authorized():
            self._json(401, {"error": {"code": "UNAUTHORIZED", "message": "bad credential"}})
            return

        if path == "/v1/workers/heartbeat":
            with self.state.lock:
                self.state.heartbeats.append(body)
                response = {
                    "server_time": _iso(datetime.now(timezone.utc)),
                    "desired_state": self.state.desired_state,
                    "cancel_job_ids": list(self.state.cancel_job_ids),
                    "config": {},
                }
            self._json(200, response)
            return

        if path == "/v1/workers/revoke":
            with self.state.lock:
                self.state.revoked.append(body.get("worker_id") or "self")
            self._json(200, {"revoked": True})
            return

        parts = path.strip("/").split("/")
        if len(parts) >= 5 and parts[0] == "v1" and parts[1] == "workers" and parts[2] == "jobs":
            job_id = parts[3]
            action = parts[4] if len(parts) > 4 else ""
            lease_token = str(body.get("lease_token") or "")
            with self.state.lock:
                lease = self.state.leases.get(lease_token)
                valid = bool(lease and lease["job_id"] == job_id)
                if valid and not lease["completed"]:
                    pass
            if not valid:
                self._json(410, {"error": {"code": "LEASE_GONE", "message": "unknown or expired lease"}})
                return
            if action == "renew":
                with self.state.lock:
                    expires = _iso(datetime.now(timezone.utc) + timedelta(seconds=self.state.lease_seconds))
                    lease["expires_at"] = expires
                self._json(200, {"lease_expires_at": expires})
                return
            if action == "progress":
                with self.state.lock:
                    self.state.progress.setdefault(job_id, []).append(body)
                self._json(202, {"accepted": True})
                return
            if action == "complete":
                result = body.get("result") or {}
                with self.state.lock:
                    duplicate = job_id in self.state.completions
                    if not duplicate:
                        self.state.completions[job_id] = {"body": body, "result": result}
                    lease["completed"] = True
                self._json(200, {"accepted": True, "duplicate": duplicate, "task_state": "REVIEW"})
                return
            if action == "fail":
                with self.state.lock:
                    duplicate = job_id in self.state.failures
                    if not duplicate:
                        self.state.failures[job_id] = {"body": body}
                    lease["completed"] = True
                self._json(200, {"accepted": True, "duplicate": duplicate})
                return
            if action == "cancel-ack":
                with self.state.lock:
                    self.state.cancel_acks[job_id] = {"body": body}
                self._json(200, {"accepted": True})
                return
        self._json(404, {"error": {"code": "NOT_FOUND", "message": path}})


class FakeHub:
    def __init__(self, **kwargs: Any) -> None:
        self.state = FakeHubState(**kwargs)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.server.hub_state = self.state  # type: ignore[attr-defined]
        self.thread = threading.Thread(target=self.server.serve_forever, name="fake-hub", daemon=True)

    @property
    def url(self) -> str:
        host, port = self.server.server_address[:2]
        return f"http://{host}:{port}"

    def start(self) -> "FakeHub":
        self.thread.start()
        return self

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def __enter__(self) -> "FakeHub":
        return self.start()

    def __exit__(self, *exc: Any) -> None:
        self.stop()
