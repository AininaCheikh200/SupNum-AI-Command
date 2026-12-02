"""Worker daemon lifecycle.

The daemon performs one job at a time, heartbeats from a dedicated thread and
never reports a result it did not produce. Completed/failed results are written
to a durable outbox before network delivery, so hub outages cannot lose evidence.
"""

from __future__ import annotations

import logging
import random
import threading
import time
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Callable, Dict, Optional

from . import __version__
from .api_client import HubAuthError, HubClient, HubError, LeaseConflict
from .auth_store import CredentialError, Credentials, CredentialStore, new_credentials
from .config import ConfigError, WorkerConfig
from .executor import JobExecutor
from .platform_info import (
    CapabilityReport,
    available_memory_mb,
    collect_capabilities,
    cpu_percent,
    free_disk_mb,
    total_memory_mb,
    utcnow_iso,
)
from .protocol import (
    FailureReport,
    HeartbeatResponse,
    Job,
    Lease,
)
from .redaction import get_default_redactor, redact
from .runtime import CancellationToken, DockerRuntime
from .state import Outbox, OutboxItem, StateStore
from .workspace import WorkspaceManager


class EnrollmentRequired(RuntimeError):
    pass


@dataclass
class RunSummary:
    jobs_executed: int = 0
    jobs_succeeded: int = 0
    jobs_failed: int = 0
    jobs_cancelled: int = 0
    completions_sent: int = 0
    failures_sent: int = 0
    outbox_remaining: int = 0
    stop_reason: str = ""
    execution_ready: bool = False
    revoked: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "jobs_executed": self.jobs_executed,
            "jobs_succeeded": self.jobs_succeeded,
            "jobs_failed": self.jobs_failed,
            "jobs_cancelled": self.jobs_cancelled,
            "completions_sent": self.completions_sent,
            "failures_sent": self.failures_sent,
            "outbox_remaining": self.outbox_remaining,
            "stop_reason": self.stop_reason,
            "execution_ready": self.execution_ready,
            "revoked": self.revoked,
        }


class WorkerDaemon:
    def __init__(
        self,
        config: WorkerConfig,
        *,
        credentials: Optional[Credentials] = None,
        client: Optional[HubClient] = None,
        runtime: Optional[DockerRuntime] = None,
        workspaces: Optional[WorkspaceManager] = None,
        executor: Optional[JobExecutor] = None,
        capabilities_provider: Callable[[], CapabilityReport] = None,
        logger: Optional[logging.Logger] = None,
        sleep: Callable[[float], None] = time.sleep,
        jitter: Callable[[float, float], float] = random.uniform,
    ) -> None:
        self.config = config
        self.logger = logger or logging.getLogger("supnum_worker.daemon")
        self.credentials = credentials
        if self.credentials is None:
            store = CredentialStore(config.data_dir, self.logger)
            if store.exists():
                try:
                    self.credentials = store.load()
                except CredentialError as exc:
                    self.logger.error("Cannot load worker credentials: %s", exc)
                    raise
        self.store = CredentialStore(config.data_dir, self.logger)
        self.state = StateStore(config.data_dir, self.logger)
        self.outbox = Outbox(config.data_dir, self.logger)
        self.runtime = runtime or DockerRuntime(
            config.docker,
            logger=self.logger,
            worker_id=self.credentials.worker_id if self.credentials else "unregistered",
        )
        self.workspaces = workspaces or WorkspaceManager(
            config.data_dir,
            logger=self.logger,
            keep_workspaces=config.keep_workspaces,
            max_artifact_bytes=config.artifact_max_bytes,
            inline_artifact_bytes=config.artifact_inline_max_bytes,
        )
        self.executor = executor or JobExecutor(
            config,
            self.runtime,
            self.workspaces,
            self.credentials.worker_id if self.credentials else "unregistered",
            self.logger,
        )
        self._capability_provider = capabilities_provider
        self.capabilities: Optional[CapabilityReport] = None
        self.client = client
        if self.client is None and self.credentials is not None:
            self.client = self._make_client(self.credentials)
        if self.credentials is not None:
            get_default_redactor().add(self.credentials.credential)

        self._stop = threading.Event()
        self._current_lock = threading.RLock()
        self._current: Optional[Dict[str, Any]] = None
        self._heartbeat_thread: Optional[threading.Thread] = None
        self._hub_paused = False
        self._hub_last_ok = time.monotonic()
        self._hub_down_since: Optional[float] = None
        self._revoked = False
        self._heartbeat_count = 0
        self._sleep = sleep
        self._jitter = jitter
        self._summary = RunSummary()

    # ------------------------------------------------------------------ setup
    def _make_client(self, credentials: Credentials) -> HubClient:
        return HubClient(
            credentials.hub_url,
            credentials.credential,
            credentials.worker_id,
            verify_tls=self.config.verify_tls,
            ca_bundle=self.config.ca_bundle,
            timeout=self.config.http_timeout_seconds,
            logger=logging.getLogger("supnum_worker.api"),
        )

    def _probe_capabilities(self) -> CapabilityReport:
        if self._capability_provider is not None:
            return self._capability_provider()
        return collect_capabilities(
            data_dir=self.config.data_dir,
            docker_binary=self.config.docker.binary,
            labels=self.config.labels,
            worker_id=self.credentials.worker_id if self.credentials else None,
            name=self.config.name,
            docker_status=self.runtime.status,
        )

    def _bootstrap(self) -> None:
        if self.credentials is None:
            raise EnrollmentRequired(
                "worker is not enrolled; run `supnum-worker enroll --hub <url> --token <token>`"
            )
        if self.credentials.hub_url.rstrip("/") != self.config.hub_url.rstrip("/"):
            raise ConfigError(
                "stored credential belongs to "
                f"{self.credentials.hub_url} but config points to {self.config.hub_url}; "
                "re-enroll or correct the config"
            )

        # Check credential expiry before attempting any hub communication
        if self.store.is_expired():
            self.logger.error("Worker credential has expired; re-enrollment required")
            raise CredentialError("worker credential has expired")
        if self.store.expires_soon(within=timedelta(hours=24)):
            expiry_info = self.store.get_expiry_info()
            self.logger.warning(
                "Worker credential expires soon (in %d seconds); plan re-enrollment",
                expiry_info.get("remaining_seconds", 0),
            )

        if self.client is None:
            self.client = self._make_client(self.credentials)
        self.state.load()
        if self.state.state.worker_id != self.credentials.worker_id:
            self.state.set_worker_id(self.credentials.worker_id)
        self.capabilities = self._probe_capabilities()
        self._summary.execution_ready = bool(self.capabilities.execution_ready)
        if not self.capabilities.execution_ready:
            self.logger.warning(
                "Worker is ONLINE_NOT_EXECUTION_READY: %s",
                self.capabilities.docker_error or "Docker is unavailable",
            )
        self.logger.info(
            "Worker %s (%s %s) connected to %s; docker=%s",
            self.credentials.worker_id,
            self.capabilities.os,
            self.capabilities.architecture,
            self.credentials.hub_url,
            "ready" if self.capabilities.execution_ready else "not ready",
        )

    # ------------------------------------------------------------------ enroll
    def enroll(self, enrollment_token: str) -> Credentials:
        if not enrollment_token or not enrollment_token.strip():
            raise ValueError("an enrollment token is required")
        if not self.config.hub_url:
            raise ConfigError("hub_url is required to enroll")
        self.config.validate()
        capabilities = self._probe_capabilities()
        payload = {
            "name": self.config.name,
            "hostname": capabilities.hostname,
            "os": capabilities.os,
            "os_version": capabilities.os_version,
            "architecture": capabilities.architecture,
            "daemon_version": __version__,
            "capabilities": capabilities.to_wire(),
            "labels": self.config.labels,
        }
        bootstrap_client = HubClient(
            self.config.hub_url,
            verify_tls=self.config.verify_tls,
            ca_bundle=self.config.ca_bundle,
            timeout=self.config.http_timeout_seconds,
            logger=logging.getLogger("supnum_worker.api"),
        )
        self.logger.info("Enrolling worker %r with %s", self.config.name, self.config.hub_url)
        response = bootstrap_client.enroll(enrollment_token.strip(), payload)
        credentials = new_credentials(
            response.worker_id,
            response.credential,
            self.config.hub_url,
            self.config.name,
            response.credential_expires_at,
        )
        self.store.save(credentials)
        get_default_redactor().add(credentials.credential)
        self.credentials = credentials
        self.client = self._make_client(credentials)
        # Components created before enrollment carry a placeholder identity.
        self.executor.worker_id = credentials.worker_id
        self.runtime.worker_id = credentials.worker_id
        self._apply_server_intervals(response)
        self.state.load()
        self.state.set_worker_id(credentials.worker_id)
        self.logger.info("Enrolled as worker %s", credentials.worker_id)
        return credentials

    def _apply_server_intervals(self, response: Any) -> None:
        updates: Dict[str, int] = {}
        if response.heartbeat_interval_seconds is not None:
            updates["heartbeat_interval_seconds"] = response.heartbeat_interval_seconds
        if response.poll_interval_seconds is not None:
            updates["poll_interval_seconds"] = response.poll_interval_seconds
        if response.lease_seconds is not None:
            updates["lease_seconds"] = response.lease_seconds
        if not updates:
            return
        previous = {key: getattr(self.config, key) for key in updates}
        for key, value in updates.items():
            setattr(self.config, key, value)
        try:
            self.config.validate()
        except ConfigError as exc:
            self.logger.warning("Ignoring server timing overrides: %s", exc)
            for key, value in previous.items():
                setattr(self.config, key, value)
            return
        self.logger.info(
            "Server timing: heartbeat=%ss poll=%ss lease=%ss",
            self.config.heartbeat_interval_seconds,
            self.config.poll_interval_seconds,
            self.config.lease_seconds,
        )

    # ------------------------------------------------------------------ run
    def run(self, once: bool = False) -> RunSummary:
        self._bootstrap()
        if once:
            return self._run_once()
        self.logger.info("Worker daemon started")
        self._recover_interrupted_job()
        self._heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop, name="supnum-heartbeat", daemon=True
        )
        self._heartbeat_thread.start()
        reason = "stopped"
        try:
            while not self._stop.is_set():
                if self._revoked:
                    reason = "revoked"
                    break
                desired = self.state.state.desired_state
                if desired == "drain" and self._current is None:
                    reason = "drained"
                    break
                if desired == "revoke":
                    self._handle_revoke("server requested revocation")
                    reason = "revoked"
                    break
                if desired == "pause":
                    self._stop.wait(2.0)
                    continue
                if self._hub_paused:
                    self._stop.wait(2.0)
                    continue

                # Check credential expiry periodically
                if self.store.is_expired():
                    self.logger.error("Worker credential has expired; stopping daemon")
                    self._handle_revoke("credential expired")
                    reason = "credential-expired"
                    break
                if self.store.expires_soon(within=timedelta(hours=24)):
                    expiry_info = self.store.get_expiry_info()
                    self.logger.warning(
                        "Worker credential expires soon (in %d seconds); plan re-enrollment",
                        expiry_info.get("remaining_seconds", 0),
                    )

                # Retry buffered results even when no new job arrives; otherwise a
                # transient completion failure would wait for the next job or shutdown.
                self._flush_outbox()
                self._poll_once()
                if self._current is not None:
                    self._stop.wait(0.2)
                else:
                    delay = self.config.poll_interval_seconds * self._jitter(0.85, 1.15)
                    self._stop.wait(max(0.5, delay))
        except HubAuthError as exc:
            self.logger.error("Authentication failed: %s", exc)
            self._handle_revoke("credential rejected by hub")
            reason = "auth-failed"
        except KeyboardInterrupt:
            reason = "interrupted"
        finally:
            self._stop.set()
            if self._heartbeat_thread is not None:
                self._heartbeat_thread.join(timeout=max(5, self.config.http_timeout_seconds + 2))
            if not self._revoked:
                try:
                    self._send_heartbeat(status_override="offline")
                except Exception:
                    pass
            try:
                self._flush_outbox()
            except Exception as exc:  # pragma: no cover - best effort at shutdown
                self.logger.warning("Could not flush outbox at shutdown: %s", exc)
            self._summary.outbox_remaining = self.outbox.count()
            self._summary.stop_reason = reason
            self._summary.revoked = self._revoked
            self.logger.info("Worker daemon stopped (%s)", reason)
        return self._summary

    def _run_once(self) -> RunSummary:
        self.logger.info("Running one daemon cycle")
        self._recover_interrupted_job()
        self._send_heartbeat()
        self._flush_outbox()
        ok = self._poll_once()
        self._flush_outbox()
        if not ok:
            self._send_heartbeat()
        self._summary.outbox_remaining = self.outbox.count()
        self._summary.stop_reason = "once"
        self._summary.revoked = self._revoked
        return self._summary

    def request_stop(self, reason: str = "requested", cancel_job: bool = True) -> None:
        self.logger.info("Stop requested: %s", reason)
        self._stop.set()
        if cancel_job:
            with self._current_lock:
                current = self._current
            if current and current.get("token"):
                current["token"].cancel()

    # ------------------------------------------------------------------ heartbeat
    def _heartbeat_loop(self) -> None:
        while not self._stop.is_set():
            try:
                self._send_heartbeat()
            except HubAuthError as exc:
                self.logger.error("Heartbeat rejected: %s", exc)
                self._handle_revoke("credential rejected during heartbeat")
                return
            except Exception as exc:  # noqa: BLE001 - never let the thread die silently
                self.logger.warning("Heartbeat cycle error: %s", redact(exc))
            interval = max(5, self.config.heartbeat_interval_seconds)
            self._stop.wait(interval)

    def _load_snapshot(self) -> Dict[str, Any]:
        with self._current_lock:
            running = 1 if self._current else 0
        memory_total = total_memory_mb()
        memory_available = available_memory_mb()
        used = (
            max(0, memory_total - memory_available)
            if memory_total is not None and memory_available is not None
            else None
        )
        return {
            "cpu_percent": cpu_percent(0.15),
            "memory_used_mb": used,
            "running_jobs": running,
        }

    def _send_heartbeat(self, status_override: Optional[str] = None) -> bool:
        if self.client is None or self.credentials is None:
            raise EnrollmentRequired("worker is not enrolled")
        with self._current_lock:
            current = self._current
        if self.capabilities is None:
            self.capabilities = self._probe_capabilities()
        status = status_override or ("running" if current else "idle")
        disk = free_disk_mb(self.config.data_dir)
        payload: Dict[str, Any] = {
            "worker_id": self.credentials.worker_id,
            "status": status,
            "current_job_id": current["job"].job_id if current else None,
            "current_job_started_at": current.get("started_at") if current else None,
            "load": self._load_snapshot(),
            "daemon_version": __version__,
            "timestamp": utcnow_iso(),
            "capabilities": {
                "execution_ready": self.capabilities.execution_ready,
                "docker_available": self.capabilities.docker_available,
                "docker_server_ok": self.capabilities.docker_server_ok,
                "docker_version": self.capabilities.docker_version,
                "docker_error": self.capabilities.docker_error,
                "cpu_cores": self.capabilities.cpu_cores,
                "memory_total_mb": self.capabilities.memory_total_mb,
                "disk_available_mb": disk,
                "supported_task_types": list(self.capabilities.supported_task_types),
            },
        }
        try:
            response = self.client.heartbeat(payload)
        except HubAuthError:
            raise
        except HubError as exc:
            self._record_hub_failure(exc)
            return False
        self._record_hub_success()
        self.state.mark_heartbeat()
        self._apply_heartbeat_response(response)
        self._maybe_refresh_capabilities()
        return True

    def _record_hub_success(self) -> None:
        self._hub_last_ok = time.monotonic()
        self._hub_down_since = None
        if self._hub_paused:
            self.logger.info("Hub connection restored")
            self._hub_paused = False

    def _record_hub_failure(self, error: Exception) -> None:
        now = time.monotonic()
        if self._hub_down_since is None:
            self._hub_down_since = now
        elapsed = now - self._hub_down_since
        self.logger.warning("Hub unreachable (%ss): %s", int(elapsed), redact(error))
        if elapsed >= self.config.hub_outage_grace_seconds and not self._hub_paused:
            self.logger.error(
                "Hub outage exceeded %ss grace period; pausing job polling "
                "(current job, if any, continues and results are buffered)",
                self.config.hub_outage_grace_seconds,
            )
            self._hub_paused = True

    def _apply_heartbeat_response(self, response: HeartbeatResponse) -> None:
        with self._current_lock:
            current = self._current
        for job_id in response.cancel_job_ids:
            if current and current["job"].job_id == job_id:
                self.logger.warning("Cancellation requested by hub for job %s", job_id)
                current["token"].cancel()
        if response.desired_state != self.state.state.desired_state:
            self.logger.info("Desired state changed to %s", response.desired_state)
            self.state.set_desired_state(response.desired_state)
        if response.desired_state == "revoke":
            self._handle_revoke("hub set desired_state=revoke")
            return
        overrides = response.config or {}
        if overrides:
            changed = False
            for key in ("heartbeat_interval_seconds", "poll_interval_seconds", "lease_seconds"):
                if key in overrides:
                    try:
                        value = int(overrides[key])
                    except (TypeError, ValueError):
                        continue
                    if getattr(self.config, key) != value:
                        setattr(self.config, key, value)
                        changed = True
            if changed:
                try:
                    self.config.validate()
                    self.logger.info(
                        "Applied hub timing config: heartbeat=%ss poll=%ss lease=%ss",
                        self.config.heartbeat_interval_seconds,
                        self.config.poll_interval_seconds,
                        self.config.lease_seconds,
                    )
                except ConfigError as exc:
                    self.logger.warning("Rejected hub timing config: %s", exc)
        self._renew_lease_if_needed()

    def _renew_lease_if_needed(self) -> None:
        with self._current_lock:
            current = self._current
        if not current or self.client is None:
            return
        lease: Lease = current["lease"]
        try:
            remaining = lease.seconds_remaining()
        except Exception:
            remaining = 0
        if remaining > self.config.lease_seconds * 0.6:
            return
        try:
            expires = self.client.renew(current["job"].job_id, lease.token)
            lease.expires_at = expires
            current["lease"] = lease
            self.logger.info("Renewed lease for job %s until %s", current["job"].job_id, expires)
            self._persist_current_job(current)
        except LeaseConflict as exc:
            self.logger.error("Lease lost for job %s: %s", current["job"].job_id, exc)
            current["token"].cancel()
        except HubAuthError:
            raise
        except HubError as exc:
            self.logger.warning("Lease renewal failed (will retry): %s", redact(exc))

    def _maybe_refresh_capabilities(self) -> None:
        self._heartbeat_count += 1
        if self._heartbeat_count % 12 != 0:
            return
        try:
            self.runtime.refresh()
            if self._capability_provider is None:
                fresh = self._probe_capabilities()
                if self.capabilities and fresh.execution_ready != self.capabilities.execution_ready:
                    self.logger.warning(
                        "Execution readiness changed: %s -> %s",
                        self.capabilities.execution_ready,
                        fresh.execution_ready,
                    )
                self.capabilities = fresh
        except Exception as exc:
            self.logger.warning("Capability refresh failed: %s", exc)

    # ------------------------------------------------------------------ polling
    def _poll_once(self) -> bool:
        if self.client is None:
            raise EnrollmentRequired("worker is not enrolled")
        lease_factor = self._jitter(0.92, 1.08)
        try:
            result = self.client.next_job(timeout_seconds=0)
        except HubAuthError:
            raise
        except HubError as exc:
            self.state.mark_poll(failed=True)
            self._record_hub_failure(exc)
            self.logger.warning("Job poll failed: %s", redact(exc))
            if self._hub_paused:
                self._sleep(min(5.0, self.config.poll_interval_seconds * lease_factor))
            else:
                self._sleep(max(0.5, self.config.poll_interval_seconds * 2 * lease_factor))
            return False
        self._record_hub_success()
        self.state.mark_poll()
        if result is None:
            return False
        job, lease = result
        self._handle_job(job, lease)
        return True

    # ------------------------------------------------------------------ job
    def _handle_job(self, job: Job, lease: Lease) -> None:
        if self.state.was_completed(job.job_id):
            self.logger.warning("Job %s was already completed locally; acknowledging only", job.job_id)
            if self.client is not None:
                try:
                    self.client.cancel_ack(job.job_id, lease.token)
                except HubError:
                    pass
            return
        for value in job.environment.values():
            get_default_redactor().add(value)
        token = CancellationToken()
        started_at = utcnow_iso()
        current = {
            "job": job,
            "lease": lease,
            "token": token,
            "started_at": started_at,
        }
        with self._current_lock:
            self._current = current
        self._persist_current_job(current)
        self.logger.info(
            "Leased job %s (task %s, attempt %s, role %s, mode %s)",
            job.job_id,
            job.task_id,
            job.attempt,
            job.agent_role,
            job.execution.mode,
        )
        sequence = 0

        def progress(phase: str, message: str, percent: Optional[int] = None) -> None:
            nonlocal sequence
            sequence += 1
            if self.client is None:
                return
            try:
                self.client.progress(job.job_id, lease.token, sequence, phase, message, percent)
            except HubAuthError as exc:
                self.logger.error("Progress rejected by hub: %s", exc)
            except HubError as exc:
                self.logger.debug("Progress update failed: %s", redact(exc))

        outcome = None
        pending_failure: Optional[OutboxItem] = None
        try:
            outcome = self.executor.execute(job, token, progress, capabilities=self.capabilities)
            if (
                outcome is not None
                and outcome.result.status != "cancelled"
                and not token.is_cancelled()
            ):
                # Persist the result before clearing the in-flight marker, so a
                # crash cannot lose evidence that was already produced.
                self.outbox.enqueue(self._completion_item(job, lease, outcome))
        except Exception as exc:  # executor should catch; this is a final safety net
            self.logger.exception("Job %s crashed the executor", job.job_id)
            self._summary.jobs_executed += 1
            self._summary.jobs_failed += 1
            failure = FailureReport(
                code="WORKER_ERROR",
                message=redact(f"{type(exc).__name__}: {exc}"),
                retryable=True,
            )
            pending_failure = self._failure_item(job, lease, failure)
            self.outbox.enqueue(pending_failure)
        finally:
            with self._current_lock:
                self._current = None
            self.state.mark_completed(job.job_id)
            self.state.set_current_job(None)

        if outcome is None:
            if pending_failure is not None:
                self._deliver_item(pending_failure)
            else:
                self._flush_outbox()
            return

        self._summary.jobs_executed += 1
        if outcome.result.status == "succeeded":
            self._summary.jobs_succeeded += 1
        elif outcome.result.status == "cancelled":
            self._summary.jobs_cancelled += 1
        else:
            self._summary.jobs_failed += 1

        if outcome.result.status == "cancelled" or token.is_cancelled():
            self.logger.warning("Job %s cancelled; sending cancel acknowledgement", job.job_id)
            if self.client is not None:
                try:
                    self.client.cancel_ack(job.job_id, lease.token)
                except LeaseConflict as exc:
                    self.logger.warning("Cancel acknowledgement rejected: %s", exc)
                except HubError as exc:
                    self.logger.warning("Cancel acknowledgement failed: %s", redact(exc))
            return

        item = self._completion_item(job, lease, outcome)
        self._deliver_item(item)

    @staticmethod
    def _completion_item(job: Job, lease: Lease, outcome: Any) -> OutboxItem:
        return OutboxItem(
            kind="complete",
            job_id=job.job_id,
            lease_token=lease.token,
            idempotency_key=job.idempotency_key,
            payload=outcome.result.to_wire(),
        )

    @staticmethod
    def _failure_item(job: Job, lease: Lease, failure: FailureReport) -> OutboxItem:
        return OutboxItem(
            kind="fail",
            job_id=job.job_id,
            lease_token=lease.token,
            idempotency_key=job.idempotency_key,
            payload=failure.to_wire(),
        )

    def _persist_current_job(self, current: Dict[str, Any]) -> None:
        job: Job = current["job"]
        lease: Lease = current["lease"]
        self.state.set_current_job(
            {
                "job_id": job.job_id,
                "task_id": job.task_id,
                "attempt": job.attempt,
                "lease_token": lease.token,
                "lease_expires_at": lease.expires_at,
                "idempotency_key": job.idempotency_key,
                "started_at": current.get("started_at"),
            }
        )

    # ------------------------------------------------------------------ outbox
    def _deliver_item(self, item: OutboxItem) -> bool:
        if self.client is None:
            return False
        try:
            if item.kind == "complete":
                self.client.complete(item.job_id, item.lease_token, item.idempotency_key, item.payload)
                self._summary.completions_sent += 1
            else:
                self.client.fail(item.job_id, item.lease_token, item.idempotency_key, item.payload)
                self._summary.failures_sent += 1
        except LeaseConflict as exc:
            self.logger.error(
                "Hub rejected the %s for job %s (lease expired or already resolved): %s; "
                "evidence remains under the local evidence directory",
                item.kind,
                item.job_id,
                exc,
            )
            self.outbox.remove(item)
            return False
        except HubAuthError:
            raise
        except HubError as exc:
            self.outbox.record_attempt(item, redact(str(exc)))
            self.logger.warning(
                "Could not deliver %s for job %s; kept in outbox: %s",
                item.kind,
                item.job_id,
                redact(exc),
            )
            if exc.retryable:
                self._record_hub_failure(exc)
            return False
        self.outbox.remove(item)
        self.state.mark_completed(item.job_id)
        self.logger.info("Delivered %s for job %s", item.kind, item.job_id)
        return True

    def _flush_outbox(self) -> None:
        for item in self.outbox.list_pending():
            if self._stop.is_set():
                return
            if not self.outbox.is_due(item):
                continue
            try:
                self._deliver_item(item)
            except HubAuthError:
                deleting = self._handle_revoke("credential rejected while delivering results")
                if deleting:
                    continue
            except Exception as exc:  # noqa: BLE001
                self.outbox.record_attempt(item, redact(str(exc)))
                self.logger.warning("Outbox delivery error: %s", redact(exc))

    def _recover_interrupted_job(self) -> None:
        current = self.state.state.current_job
        if not current:
            return
        job_id = str(current.get("job_id") or "")
        lease_token = str(current.get("lease_token") or "")
        idempotency = str(current.get("idempotency_key") or job_id)
        self.logger.warning("Recovering interrupted job %s from a previous process", job_id)
        if job_id and lease_token:
            failure = FailureReport(
                code="WORKER_RESTARTED",
                message="worker process restarted while this job was active; outcome unknown",
                retryable=True,
            )
            item = OutboxItem(
                kind="fail",
                job_id=job_id,
                lease_token=lease_token,
                idempotency_key=idempotency,
                payload=failure.to_wire(),
            )
            self.outbox.enqueue(item)
        else:
            self.logger.error("Interrupted job state is incomplete and cannot be reported: %s", job_id)
        self.state.set_current_job(None)

    # ------------------------------------------------------------------ revoke
    def _handle_revoke(self, reason: str) -> bool:
        if self._revoked:
            return False
        self._revoked = True
        self._summary.revoked = True
        self.logger.error("Worker revoked: %s", reason)
        with self._current_lock:
            current = self._current
        if current and current.get("token"):
            current["token"].cancel()
        self.state.set_desired_state("revoke")
        try:
            self.store.delete()
            self.logger.warning("Local worker credential removed after revocation")
        except Exception as exc:
            self.logger.warning("Could not remove local credential: %s", exc)
        self._stop.set()
        return True

    # ------------------------------------------------------------------ status
    def status_snapshot(self) -> Dict[str, Any]:
        state = self.state.load()
        with self._current_lock:
            current = self._current
        capabilities = None
        if self.capabilities is not None:
            capabilities = self.capabilities.to_wire()
        return {
            "enrolled": self.credentials is not None,
            "worker_id": self.credentials.worker_id if self.credentials else None,
            "name": self.config.name,
            "hub_url": self.config.hub_url,
            "desired_state": state.desired_state,
            "last_heartbeat_at": state.last_heartbeat_at,
            "current_job": (
                {
                    "job_id": current["job"].job_id,
                    "task_id": current["job"].task_id,
                    "attempt": current["job"].attempt,
                    "started_at": current.get("started_at"),
                    "lease_expires_at": current["lease"].expires_at,
                }
                if current
                else None
            ),
            "outbox_pending": self.outbox.count(),
            "execution_ready": bool(capabilities.get("execution_ready")) if capabilities else None,
            "capabilities": capabilities,
            "data_dir": str(self.config.data_dir),
            "daemon_version": __version__,
        }
