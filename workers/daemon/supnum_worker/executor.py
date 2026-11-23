"""Job execution orchestration: workspace -> sandbox -> tests -> evidence."""

from __future__ import annotations

import logging
import time
import traceback
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from .config import WorkerConfig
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
            progress("preparing", "Validating execution environment", 2)
            if job.execution.mode in ("docker", "openhands"):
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

    def _validate_job(self, job: Job, capabilities: Optional[CapabilityReport]) -> None:
        mode = job.execution.mode
        if mode in ("docker", "openhands"):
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
