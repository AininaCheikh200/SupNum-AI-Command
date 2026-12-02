"""Job execution orchestration: workspace -> sandbox -> tests -> evidence."""

from __future__ import annotations

import logging
import threading
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .config import WorkerConfig
from .openhands import LocalFallbackExecutor, OpenHandsConfig, SyncOpenHandsExecutor
from .platform_info import CapabilityReport
from .protocol import Artifact, Job, JobResult, TestResult, utcnow_iso
from .redaction import redact, tail
from .runtime import (
    CancellationToken,
    CommandOutcome,
    DockerRuntime,
    ExecutionError,
    run_local,
)
from .workspace import PreparedWorkspace, WorkspaceError, WorkspaceManager, measure_disk

ProgressCallback = Callable[[str, str, Optional[int]], None]


@dataclass
class ExecutionOutcome:
    result: JobResult
    logs: str
    changes: Dict[str, Any] = field(default_factory=dict)
    workspace_preserved: bool = False


def _noop_progress(phase: str, message: str, percent: Optional[int] = None) -> None:
    return None


class JobExecutor:
    def __init__(
        self,
        config: WorkerConfig,
        runtime: DockerRuntime,
        workspaces: WorkspaceManager,
        worker_id: str,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self.config = config
        self.runtime = runtime
        self.workspaces = workspaces
        self.worker_id = worker_id
        self.logger = logger or logging.getLogger("supnum_worker.executor")
        self.data_dir = Path(config.data_dir)

        # OpenHands executor (lazy initialization with thread safety)
        self._openhands_executor: Optional[SyncOpenHandsExecutor] = None
        self._local_fallback: Optional[LocalFallbackExecutor] = None
        self._openhands_init_lock = threading.Lock()

    def execute(
        self,
        job: Job,
        cancel: CancellationToken,
        progress: ProgressCallback = _noop_progress,
        capabilities: Optional[CapabilityReport] = None,
    ) -> ExecutionOutcome:
        started_at = utcnow_iso()
        started_monotonic = time.monotonic()
        logs: List[str] = []
        test_results: List[TestResult] = []
        workspace: Optional[PreparedWorkspace] = None
        changes: Dict[str, Any] = {"changed_files": [], "branch": None, "commit": None}
        artifacts: List[Artifact] = []
        main_exit: Optional[int] = None
        status = "failed"
        failure_reason: Optional[str] = None
        failure_code: Optional[str] = None
        cancelled = False
        timed_out = False
        unexpected: Optional[str] = None

        try:
            self._validate_job(job, capabilities)

            # Special handling for OpenHands mode - delegates entire job to OpenHands
            if job.execution.mode == "openhands":
                return self._execute_openhands(job, cancel, progress, started_at, started_monotonic)

            progress("preparing", "Validating execution environment", 2)
            if job.execution.mode == "docker":
                self.runtime.ensure_image(
                    job.execution.image or self.config.docker.default_image or "",
                    pull=self.config.docker.pull_images,
                )

            progress("workspace", "Creating isolated workspace", 5)
            workspace = self.workspaces.prepare(job)
            progress("workspace", f"Workspace ready at {workspace.workdir.name}", 10)

            commands: List[tuple] = []
            if job.execution.command:
                commands.append(("execute", job.execution.command))
            for index, test_command in enumerate(job.execution.test_commands, start=1):
                commands.append((f"test:{index}", test_command))
            if not commands:
                raise ExecutionError("NO_COMMANDS", "job did not provide any command to execute")

            deadline = started_monotonic + float(job.time_limit_seconds)
            main_done = False
            for label, command in commands:
                if cancel.is_cancelled():
                    cancelled = True
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 2:
                    timed_out = True
                    failure_code = "TIMEOUT"
                    failure_reason = f"job exceeded its {job.time_limit_seconds}s time limit"
                    break

                is_test = label.startswith("test:")
                phase = "testing" if is_test else "executing"
                progress(phase, f"Running {label}", 15 if is_test else 20)
                logs.append(f"\n$ {' '.join(command)}\n")
                outcome = self._run_command(job, workspace, command, remaining, cancel)
                logs.append(outcome.output)
                if not is_test:
                    main_exit = outcome.exit_code
                    main_done = True
                else:
                    test_results.append(
                        TestResult(
                            command=redact(" ".join(command)),
                            exit_code=outcome.exit_code if outcome.exit_code is not None else -1,
                            passed=(outcome.exit_code == 0 and not outcome.timed_out and not outcome.cancelled),
                            output_tail=tail(outcome.output, 4000),
                        )
                    )
                if outcome.cancelled:
                    cancelled = True
                    break
                if outcome.timed_out:
                    timed_out = True
                    failure_code = "TIMEOUT"
                    failure_reason = f"command exceeded the job time limit ({job.time_limit_seconds}s)"
                    break

            progress("collecting", "Collecting changes and artifacts", 85)
            changes = self.workspaces.collect_changes(workspace)
            artifacts = self.workspaces.collect_artifacts(workspace, job)

            if cancelled:
                status = "cancelled"
                failure_code = "CANCELLED"
                failure_reason = "cancelled by the control plane"
            elif timed_out:
                status = "failed"
            elif main_exit not in (0, None):
                status = "failed"
                failure_code = "COMMAND_FAILED"
                failure_reason = f"main command exited with code {main_exit}"
            elif not main_done:
                status = "failed"
                failure_code = "COMMAND_NOT_RUN"
                failure_reason = "main command did not run"
            elif any(not item.passed for item in test_results):
                status = "failed"
                failure_code = "TEST_FAILED"
                failed = [item.command for item in test_results if not item.passed]
                failure_reason = f"{len(failed)} test command(s) failed: {', '.join(failed)[:500]}"
            else:
                status = "succeeded"
        except ExecutionError as exc:
            status = "failed"
            failure_code = exc.code
            failure_reason = redact(str(exc))
            self.logger.warning("Job %s failed validation/runtime: %s (%s)", job.job_id, failure_reason, exc.code)
        except WorkspaceError as exc:
            status = "failed"
            failure_code = exc.code
            failure_reason = redact(str(exc))
            self.logger.warning("Job %s workspace failed: %s (%s)", job.job_id, failure_reason, exc.code)
        except Exception as exc:  # noqa: BLE001 - never lose a job silently
            status = "failed"
            failure_code = "WORKER_ERROR"
            unexpected = redact(traceback.format_exc()[-6000:])
            failure_reason = redact(f"{type(exc).__name__}: {exc}")
            self.logger.exception("Unexpected executor failure for job %s", job.job_id)
            logs.append("\n[worker error]\n" + unexpected)
        finally:
            if workspace is not None:
                try:
                    progress("cleanup", "Cleaning up workspace", 95)
                except Exception:
                    pass
                try:
                    self.workspaces.cleanup(workspace, preserve=False)
                except Exception as exc:  # pragma: no cover - cleanup must not mask result
                    self.logger.warning("Workspace cleanup failed for %s: %s", job.job_id, exc)

        duration = round(time.monotonic() - started_monotonic, 3)
        log_text = "".join(logs)
        summary = self._summary(job, status, changes, test_results)
        result = JobResult(
            job_id=job.job_id,
            worker_id=self.worker_id,
            status=status,
            summary=summary,
            failure_reason=(f"{failure_code}: {failure_reason}" if failure_code and failure_reason else failure_reason),
            changed_files=list(changes.get("changed_files") or []),
            branch=changes.get("branch"),
            commit=changes.get("commit"),
            test_commands=[redact(" ".join(cmd)) for cmd in job.execution.test_commands],
            test_results=test_results,
            exit_code=main_exit,
            logs_tail=tail(log_text, self.config.max_log_bytes),
            artifacts=artifacts,
            usage={
                "model_alias": job.model_alias,
                "duration_seconds": duration,
                "attempt": job.attempt,
                "execution_mode": job.execution.mode,
            },
            started_at=started_at,
            finished_at=utcnow_iso(),
            human_decision_requested=bool(job.approval_required),
        )

        if workspace is not None:
            try:
                self.workspaces.persist_evidence(
                    workspace,
                    {
                        "result": result.to_wire(),
                        "failure_code": failure_code,
                        "unexpected": unexpected,
                        "diff_stat": changes.get("diff_stat"),
                    },
                    log_text,
                    changes,
                )
            except Exception as exc:  # pragma: no cover
                self.logger.warning("Could not persist evidence for %s: %s", job.job_id, exc)

        return ExecutionOutcome(
            result=result,
            logs=log_text,
            changes=changes,
        )

    # ------------------------------------------------------------------ internals
    def _run_command(
        self,
        job: Job,
        workspace: PreparedWorkspace,
        command: List[str],
        remaining: float,
        cancel: CancellationToken,
    ) -> CommandOutcome:
        mode = job.execution.mode
        if mode in ("docker", "openhands"):
            return self.runtime.run(
                job,
                workspace.workdir,
                command,
                remaining,
                cancel,
                worker_id=self.worker_id,
            )
        if mode == "local":
            return run_local(
                job,
                workspace.workdir,
                command,
                remaining,
                cancel,
                logger=self.logger,
            )
        raise ExecutionError("UNSUPPORTED_MODE", f"unsupported execution mode {mode!r}")

    # ------------------------------------------------------------------ OpenHands execution
    def _execute_openhands(
        self,
        job: Job,
        cancel: CancellationToken,
        progress: ProgressCallback,
        started_at: str,
        started_monotonic: float,
    ) -> ExecutionOutcome:
        """Execute a job via OpenHands adapter."""
        progress("preparing", "Initializing OpenHands adapter", 2)

        # Prepare job payload for OpenHands. Commands are normalized to strings
        # so both the OpenHands adapter and the local fallback can consume them.
        execution_commands = [
            " ".join(str(part) for part in command) if isinstance(command, (list, tuple)) else str(command)
            for command in (job.execution.command or [])
        ]
        test_commands = [
            " ".join(str(part) for part in command) if isinstance(command, (list, tuple)) else str(command)
            for command in (job.execution.test_commands or [])
        ]
        payload = {
            "objective": job.objective,
            "acceptance_criteria": job.acceptance_criteria or [],
            "context": getattr(job, "context", "") or "",
            "repository": {
                "url": job.repository.get("url", "") if job.repository else "",
                "branch": job.repository.get("branch", "main") if job.repository else "main",
                "base_ref": job.repository.get("base_ref", "main") if job.repository else "main",
            },
            "allowed_tools": job.allowed_tools or ["bash", "python", "git", "editor"],
            "allowed_network": job.allowed_network or [],
            "time_limit_seconds": job.time_limit_seconds,
            "model_alias": job.model_alias or "coding-fast",
            "resource_limits": job.resource_limits.to_dict() if hasattr(job.resource_limits, "to_dict") else {},
            "required_result_schema": getattr(job, "required_result_schema", None),
            "cancellation_behavior": getattr(job, "cancellation_behavior", "graceful"),
            "execution": {
                "mode": job.execution.mode,
                "command": execution_commands,
                "test_commands": test_commands,
            },
            "test_commands": test_commands,
        }

        # Initialize OpenHands executor if needed (thread-safe)
        if self._openhands_executor is None:
            with self._openhands_init_lock:
                if self._openhands_executor is None:
                    config = OpenHandsConfig(
                        base_url=self.config.openhands_url if hasattr(self.config, "openhands_url") else "http://localhost:3000",
                        api_key=self.config.openhands_api_key if hasattr(self.config, "openhands_api_key") else None,
                        timeout_seconds=job.time_limit_seconds + 60,
                        auto_start=hasattr(self.config, "openhands_auto_start") and self.config.openhands_auto_start,
                    )
                    self._openhands_executor = SyncOpenHandsExecutor(config, self.worker_id, self.data_dir)

        if self._local_fallback is None:
            self._local_fallback = LocalFallbackExecutor(self.workspaces.workspaces_root)

        progress("workspace", "Creating isolated workspace for OpenHands", 5)
        workspace = self.workspaces.prepare(job)
        progress("executing", "Delegating to OpenHands", 20)

        actual_mode = "openhands"
        try:
            # Try OpenHands when configured; otherwise use the local fallback.
            result = None
            actual_mode = "openhands"
            if self._openhands_executor is not None:
                progress("executing", "Running via OpenHands", 30)
                result = self._openhands_executor.execute_job(job.job_id, payload)

            if result is None or not result.success:
                # OpenHands unavailable/failed: run the job's command locally.
                progress("executing", "OpenHands unavailable; using local fallback", 35)
                fallback = self._local_fallback.execute_job(job.job_id, payload)
                if fallback.success or result is None:
                    result = fallback
                    actual_mode = "local-fallback"
                elif fallback.error not in ("NO_REPOSITORY",):
                    # Keep the more informative OpenHands error, but log the fallback attempt.
                    self.logger.warning(
                        "Local fallback failed for %s: %s", job.job_id, fallback.error
                    )

            if result is None:  # defensive; should not happen
                raise RuntimeError("no execution adapter produced a result")

            if result.success:
                status = "succeeded"
                failure_reason = None
                failure_code = None
            else:
                status = "failed"
                failure_reason = result.error or result.summary
                failure_code = result.error or "EXECUTION_OPENHANDS_FAILED"

            # Build test results. The fallback reports per-command results; the
            # OpenHands adapter reports success at the job level.
            test_results = []
            reported = getattr(result, "test_results", {}) or {}
            if reported:
                for cmd, info in reported.items():
                    passed = bool(info.get("passed"))
                    test_results.append(TestResult(
                        command=str(cmd),
                        exit_code=int(info.get("exit_code", 0 if passed else -1)),
                        passed=passed,
                        output_tail=(info.get("stdout") or "")[:2000],
                    ))
            else:
                for cmd in payload.get("test_commands", []):
                    test_results.append(TestResult(
                        command=cmd,
                        exit_code=0 if result.success else -1,
                        passed=result.success,
                        output_tail=result.logs[-2000:] if not result.success else "OpenHands executed tests",
                    ))

            changes = {
                "changed_files": result.changed_files,
                "branch": result.branch_ref,
                "commit": None,
            }

            # Convert artifacts
            artifacts = []
            for ref in result.artifact_refs:
                artifacts.append(Artifact(
                    name=ref.get("name", "artifact"),
                    size=ref.get("size", 0),
                    sha256=ref.get("sha256", ""),
                    content_base64=None,
                ))

        except Exception as e:
            self.logger.exception("OpenHands execution failed for job %s", job.job_id)
            status = "failed"
            failure_reason = f"OPENHANDS_EXECUTOR_ERROR: {e}"
            failure_code = "EXECUTOR_OPENHANDS_ERROR"
            test_results = []
            changes = {"changed_files": [], "branch": None, "commit": None}
            artifacts = []

        duration = round(time.monotonic() - started_monotonic, 3)
        log_text = (
            f"Execution for job {job.job_id}\n"
            f"Mode: {actual_mode}\nDuration: {duration}s\nStatus: {status}"
        )

        if failure_reason:
            log_text += f"\nFailure: {failure_reason}"

        summary = self._summary(job, status, changes, test_results)
        result = JobResult(
            job_id=job.job_id,
            worker_id=self.worker_id,
            status=status,
            summary=summary,
            failure_reason=failure_reason,
            changed_files=changes.get("changed_files", []),
            branch=changes.get("branch"),
            commit=changes.get("commit"),
            test_commands=[redact(" ".join(cmd)) for cmd in payload.get("test_commands", [])],
            test_results=test_results,
            exit_code=None,
            logs_tail=tail(log_text, self.config.max_log_bytes),
            artifacts=artifacts,
            usage={
                "model_alias": job.model_alias,
                "duration_seconds": duration,
                "attempt": job.attempt,
                "execution_mode": actual_mode,
            },
            started_at=started_at,
            finished_at=utcnow_iso(),
            human_decision_requested=bool(getattr(job, "approval_required", False)),
        )

        if workspace is not None:
            try:
                self.workspaces.persist_evidence(
                    workspace,
                    {
                        "result": result.to_wire(),
                        "failure_code": failure_code,
                        "diff_stat": None,
                    },
                    log_text,
                    changes,
                )
            except Exception as exc:
                self.logger.warning("Could not persist evidence for %s: %s", job.job_id, exc)

        return ExecutionOutcome(
            result=result,
            logs=log_text,
            changes=changes,
        )

    def _validate_job(self, job: Job, capabilities: Optional[CapabilityReport]) -> None:
        mode = job.execution.mode
        if mode == "docker":
            if not self.runtime.execution_ready:
                raise ExecutionError(
                    "NOT_EXECUTION_READY",
                    "worker is not execution-ready: Docker daemon is unavailable",
                    retryable=True,
                )
            image = job.execution.image or self.config.docker.default_image
            if not image:
                raise ExecutionError("IMAGE_REQUIRED", "job does not specify a Docker image")
            if job.allowed_network and not self.config.docker.allow_network_jobs:
                raise ExecutionError(
                    "NETWORK_NOT_ALLOWED",
                    "job requests network access but this worker forbids network jobs",
                )
        elif mode == "openhands":
            # OpenHands executes on its own server; no local image is required.
            # When it is unavailable the executor falls back to a local command,
            # which requires the explicit local-execution opt-in.
            if not self.runtime.execution_ready and not self.config.allow_unsafe_local_execution:
                raise ExecutionError(
                    "NOT_EXECUTION_READY",
                    "worker is not execution-ready and local fallback is disabled",
                    retryable=True,
                )
        elif mode == "local":
            if not self.config.allow_unsafe_local_execution:
                raise ExecutionError(
                    "UNSAFE_LOCAL_EXECUTION_DISABLED",
                    "local execution is disabled; enable allow_unsafe_local_execution only "
                    "for development workers",
                )
        else:
            raise ExecutionError("UNSUPPORTED_MODE", f"unsupported execution mode {mode!r}")

        free = measure_disk(self.config.data_dir)
        required = max(512, int(job.resource_limits.disk_mb))
        if free is not None and free < required:
            raise ExecutionError(
                "INSUFFICIENT_DISK",
                f"worker has {free} MB free, job requires at least {required} MB",
            )

    @staticmethod
    def _summary(
        job: Job,
        status: str,
        changes: Dict[str, Any],
        test_results: List[TestResult],
    ) -> str:
        files = len(changes.get("changed_files") or [])
        passed = sum(1 for item in test_results if item.passed)
        parts = [
            f"{job.agent_role} job {job.job_id} {status}",
            f"{files} changed file(s)",
        ]
        if test_results:
            parts.append(f"{passed}/{len(test_results)} test command(s) passed")
        return "; ".join(parts)
