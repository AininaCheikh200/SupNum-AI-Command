"""HTTP client for the SUPNUM bridge worker API.

Uses only the Python standard library so that worker installation does not
depend on third-party wheels. Every response shape is parsed by
``protocol.py``; this module only handles transport, auth and errors.
"""

from __future__ import annotations

import json
import logging
import random
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Dict, Mapping, Optional, Tuple

from . import DAEMON_USER_AGENT
from .protocol import (
    EnrollResponse,
    HeartbeatResponse,
    Job,
    Lease,
    ProtocolError,
)
from .redaction import redact


class HubError(RuntimeError):
    """Base class for hub communication failures."""

    def __init__(
        self,
        message: str,
        status: Optional[int] = None,
        code: Optional[str] = None,
        retryable: bool = False,
        body: Optional[str] = None,
        retry_after: Optional[float] = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.retryable = retryable
        self.body = body
        self.retry_after = retry_after

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message": redact(str(self)),
            "status": self.status,
            "code": self.code,
            "retryable": self.retryable,
        }


class HubAuthError(HubError):
    """Credential rejected or revoked; retrying cannot help."""


class HubUnavailable(HubError):
    """Network failure or persistent 5xx after retries."""


class LeaseConflict(HubError):
    """The lease is no longer valid (409/410)."""


class ProtocolViolation(HubError):
    """The hub returned a payload the daemon cannot trust."""


@dataclass
class RetryPolicy:
    max_attempts: int = 3
    base_delay_seconds: float = 0.5
    max_delay_seconds: float = 8.0
    jitter: float = 0.25

    def delay(self, attempt: int, retry_after: Optional[float] = None) -> float:
        if retry_after is not None:
            return max(0.0, min(retry_after, self.max_delay_seconds * 4))
        raw = min(self.base_delay_seconds * (2 ** max(0, attempt - 1)), self.max_delay_seconds)
        if self.jitter:
            raw *= 1.0 + random.uniform(-self.jitter, self.jitter)
        return max(0.0, raw)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse redirects so the Bearer credential never leaves the configured hub."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            f"refusing to follow redirect to {redact(newurl)}",
            headers,
            fp,
        )


def build_ssl_context(verify_tls: bool, ca_bundle: Optional[str]) -> ssl.SSLContext:
    if not verify_tls:
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        return context
    if ca_bundle:
        return ssl.create_default_context(cafile=ca_bundle)
    return ssl.create_default_context()


class HubClient:
    def __init__(
        self,
        base_url: str,
        credential: Optional[str] = None,
        worker_id: Optional[str] = None,
        *,
        verify_tls: bool = True,
        ca_bundle: Optional[str] = None,
        timeout: float = 30.0,
        retry: Optional[RetryPolicy] = None,
        logger: Optional[logging.Logger] = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.credential = credential
        self.worker_id = worker_id
        self.timeout = timeout
        self.retry = retry or RetryPolicy()
        self.logger = logger or logging.getLogger("supnum_worker.api")
        self._sleep = sleep
        self._context = build_ssl_context(verify_tls, ca_bundle)
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=self._context),
            _NoRedirect(),
        )

    # ------------------------------------------------------------------ transport
    def _url(self, path: str, params: Optional[Mapping[str, Any]] = None) -> str:
        url = f"{self.base_url}{path}"
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            if clean:
                url += "?" + urllib.parse.urlencode(clean)
        return url

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: Optional[Mapping[str, Any]] = None,
        params: Optional[Mapping[str, Any]] = None,
        auth: bool = True,
        attempts: Optional[int] = None,
        timeout: Optional[float] = None,
    ) -> Tuple[int, Optional[str]]:
        url = self._url(path, params)
        payload = json.dumps(body).encode("utf-8") if body is not None else None
        max_attempts = attempts or self.retry.max_attempts
        last_error: Optional[HubError] = None

        for attempt in range(1, max_attempts + 1):
            headers = {
                "Accept": "application/json",
                "User-Agent": DAEMON_USER_AGENT,
            }
            if payload is not None:
                headers["Content-Type"] = "application/json"
            if auth:
                if not self.credential:
                    raise HubAuthError("worker credential is not configured", retryable=False)
                headers["Authorization"] = f"Bearer {self.credential}"
            if self.worker_id:
                headers["X-SupNum-Worker-Id"] = self.worker_id

            request = urllib.request.Request(url, data=payload, headers=headers, method=method)
            try:
                with self._opener.open(request, timeout=timeout or self.timeout) as response:
                    raw = response.read()
                    status = response.status
                text = raw.decode("utf-8", errors="replace") if raw else None
                self.logger.debug("%s %s -> %s", method, path, status)
                return status, text
            except urllib.error.HTTPError as exc:
                raw = exc.read() if hasattr(exc, "read") else b""
                text = raw.decode("utf-8", errors="replace") if raw else ""
                error = _http_error(method, path, exc.code, text)
                self.logger.warning("%s %s -> %s (%s)", method, path, exc.code, error.code or "error")
                if error.status in (401, 403):
                    raise HubAuthError(str(error), error.status, error.code, False, text) from exc
                if error.status in (409, 410):
                    raise LeaseConflict(str(error), error.status, error.code, False, text) from exc
                if not error.retryable or attempt >= max_attempts:
                    raise error from exc
                last_error = error
            except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as exc:
                reason = getattr(exc, "reason", exc)
                message = redact(str(reason))
                self.logger.warning("%s %s failed (attempt %s/%s): %s", method, path, attempt, max_attempts, message)
                last_error = HubUnavailable(
                    f"{method} {path} failed: {message}", retryable=True
                )
                if attempt >= max_attempts:
                    raise last_error from exc

            if attempt < max_attempts:
                retry_after = _retry_after(getattr(last_error, "retry_after", None))
                self._sleep(self.retry.delay(attempt, retry_after))

        raise last_error or HubUnavailable(f"{method} {path} failed")

    # ------------------------------------------------------------------ endpoints
    def health(self) -> Dict[str, Any]:
        status, text = self._request("GET", "/health", auth=False, attempts=1, timeout=10)
        if status != 200 or not text:
            raise ProtocolViolation("health endpoint returned no body", status=status)
        return _json(text, "health")

    def enroll(
        self,
        enrollment_token: str,
        payload: Mapping[str, Any],
    ) -> EnrollResponse:
        body = dict(payload)
        body["enrollment_token"] = enrollment_token
        url = self._url("/v1/workers/enroll")
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": DAEMON_USER_AGENT,
                "X-Enrollment-Token": enrollment_token,
            },
            method="POST",
        )
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                text = response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace") if hasattr(exc, "read") else ""
            error = _http_error("POST", "/v1/workers/enroll", exc.code, raw)
            if error.status in (401, 403):
                raise HubAuthError(
                    "enrollment rejected: token invalid, expired or already used",
                    error.status,
                    error.code,
                    False,
                    raw,
                ) from exc
            raise error from exc
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as exc:
            raise HubUnavailable(
                f"enrollment failed: {redact(getattr(exc, 'reason', exc))}", retryable=True
            ) from exc
        data = _json(text, "enrollment response")
        return _parse("enroll", EnrollResponse.from_dict, data)

    def me(self) -> Dict[str, Any]:
        _, text = self._request("GET", "/v1/workers/me", attempts=1)
        return _json(text or "{}", "worker profile")

    def heartbeat(self, payload: Mapping[str, Any]) -> HeartbeatResponse:
        _, text = self._request("POST", "/v1/workers/heartbeat", body=payload, attempts=2)
        return _parse("heartbeat", HeartbeatResponse.from_dict, _json(text or "{}", "heartbeat"))

    def next_job(self, timeout_seconds: int = 0) -> Optional[Tuple[Job, Lease]]:
        status, text = self._request(
            "GET",
            "/v1/workers/jobs/next",
            params={"timeout_seconds": timeout_seconds} if timeout_seconds else None,
            attempts=2,
            timeout=max(self.timeout, timeout_seconds + 5 if timeout_seconds else self.timeout),
        )
        if status == 204 or not text:
            return None
        data = _json(text, "job response")
        if not isinstance(data, dict):
            raise ProtocolViolation("job response must be an object")
        job_raw = data.get("job")
        lease_raw = data.get("lease")
        if job_raw is None and lease_raw is None:
            return None
        if not isinstance(job_raw, dict) or not isinstance(lease_raw, dict):
            raise ProtocolViolation("job response must contain job and lease objects")
        job = _parse("job", Job.from_dict, job_raw)
        lease = _parse("lease", Lease.from_dict, lease_raw)
        if job.job_id != data.get("job_id", job.job_id):
            # Some hubs include a top-level job_id; it must agree with the object.
            top_level = data.get("job_id")
            if top_level is not None and top_level != job.job_id:
                raise ProtocolViolation("job_id mismatch between envelope and job object")
        return job, lease

    def renew(self, job_id: str, lease_token: str) -> str:
        _, text = self._request(
            "POST",
            f"/v1/workers/jobs/{urllib.parse.quote(job_id, safe='')}/renew",
            body={"lease_token": lease_token},
            attempts=2,
        )
        data = _json(text or "{}", "lease renewal")
        expires = data.get("lease_expires_at") or data.get("expires_at")
        if not isinstance(expires, str) or not expires:
            raise ProtocolViolation("lease renewal did not return lease_expires_at")
        return expires

    def progress(
        self,
        job_id: str,
        lease_token: str,
        sequence: int,
        phase: str,
        message: str,
        percent: Optional[int] = None,
    ) -> None:
        body: Dict[str, Any] = {
            "lease_token": lease_token,
            "sequence": sequence,
            "phase": phase,
            "message": message[:2000],
        }
        if percent is not None:
            body["percent"] = max(0, min(100, int(percent)))
        self._request(
            "POST",
            f"/v1/workers/jobs/{urllib.parse.quote(job_id, safe='')}/progress",
            body=body,
            attempts=2,
        )

    def complete(self, job_id: str, lease_token: str, idempotency_key: str, result: Any) -> Dict[str, Any]:
        result_wire = result.to_wire() if hasattr(result, "to_wire") else result
        _, text = self._request(
            "POST",
            f"/v1/workers/jobs/{urllib.parse.quote(job_id, safe='')}/complete",
            body={
                "lease_token": lease_token,
                "idempotency_key": idempotency_key,
                "result": result_wire,
            },
            attempts=3,
        )
        return _json(text or "{}", "completion response")

    def fail(
        self,
        job_id: str,
        lease_token: str,
        idempotency_key: str,
        failure: Any,
    ) -> Dict[str, Any]:
        failure_wire = failure.to_wire() if hasattr(failure, "to_wire") else failure
        _, text = self._request(
            "POST",
            f"/v1/workers/jobs/{urllib.parse.quote(job_id, safe='')}/fail",
            body={
                "lease_token": lease_token,
                "idempotency_key": idempotency_key,
                "failure": failure_wire,
            },
            attempts=3,
        )
        return _json(text or "{}", "failure response")

    def cancel_ack(self, job_id: str, lease_token: str) -> None:
        self._request(
            "POST",
            f"/v1/workers/jobs/{urllib.parse.quote(job_id, safe='')}/cancel-ack",
            body={"lease_token": lease_token},
            attempts=2,
        )

    def revoke(self) -> None:
        self._request("POST", "/v1/workers/revoke", body={}, attempts=2)


def _json(text: str, what: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ProtocolViolation(f"{what} is not valid JSON: {exc}") from exc


def _parse(what: str, parser: Callable[[Any], Any], data: Any) -> Any:
    try:
        return parser(data)
    except (ProtocolError, TypeError, KeyError, ValueError) as exc:
        raise ProtocolViolation(f"invalid {what} from hub: {exc}") from exc


def _retry_after(value: Any) -> Optional[float]:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _http_error(method: str, path: str, status: int, text: str) -> HubError:
    code: Optional[str] = None
    message = f"{method} {path} returned HTTP {status}"
    retry_after: Optional[float] = None
    try:
        data = json.loads(text) if text else {}
        if isinstance(data, dict):
            error = data.get("error")
            if isinstance(error, dict):
                code = error.get("code") or code
                message = error.get("message") or message
            elif isinstance(error, str):
                message = error
            detail = data.get("detail")
            if isinstance(detail, str):
                message = detail
            elif isinstance(detail, dict):
                code = detail.get("code") or code
                message = detail.get("message") or message
            elif isinstance(detail, list) and detail:
                message = str(detail[0])
            retry_after = data.get("retry_after")
    except (json.JSONDecodeError, TypeError):
        if text:
            message = redact(text[:500])
    retryable = status in (408, 425, 429) or status >= 500
    return HubError(redact(message), status, code, retryable, redact(text[:2000]), retry_after)
