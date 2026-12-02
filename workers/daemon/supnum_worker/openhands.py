"""OpenHands execution adapter for the worker daemon."""

from __future__ import annotations

import asyncio
import json
import logging
import platform
import shlex
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger("supnum_worker.openhands")


@dataclass
class OpenHandsConfig:
    """OpenHands connection configuration for worker."""
    base_url: str = "http://localhost:3000"  # OpenHands server URL
    api_key: Optional[str] = None
    timeout_seconds: int = 300
    auto_start: bool = False  # Whether to start OpenHands locally


@dataclass
class ExecutionResult:
    """Result of an OpenHands execution."""
    success: bool
    summary: str
    changed_files: List[str]
    branch_ref: Optional[str]
    test_commands: List[str]
    test_results: Dict[str, Any]
    exit_codes: List[int]
    logs: str
    artifact_refs: List[Dict[str, Any]]
    usage_metadata: Optional[Dict[str, Any]]
    error: Optional[str] = None


class OpenHandsAdapter:
    """
    Worker-side adapter for executing jobs via OpenHands.

    This runs on the worker machine and communicates with an OpenHands
    instance (local or remote) to execute coding tasks.
    """

    def __init__(self, config: OpenHandsConfig, worker_id: str, data_dir: Path):
        self.config = config
        self.worker_id = worker_id
        self.data_dir = data_dir
        self.logger = logging.getLogger("supnum_worker.openhands.adapter")
        self._server_process: Optional[subprocess.Popen] = None
        self._started_locally = False
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        if self.config.auto_start:
            await self._start_local_server()
        # Create shared HTTP client
        self._client = httpx.AsyncClient(
            base_url=self.config.base_url,
            timeout=httpx.Timeout(self.config.timeout_seconds),
            headers={"Authorization": f"Bearer {self.config.api_key}"} if self.config.api_key else {},
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._client:
            await self._client.aclose()
            self._client = None
        if self._started_locally and self._server_process:
            self._server_process.terminate()
            try:
                loop = asyncio.get_running_loop()
                await asyncio.wait_for(
                    loop.run_in_executor(None, self._server_process.wait),
                    timeout=10,
                )
            except asyncio.TimeoutError:
                self._server_process.kill()

    async def _start_local_server(self) -> None:
        """Start OpenHands server locally using Docker."""
        # Check if already running
        try:
            async with httpx.AsyncClient(timeout=2) as client:
                resp = await client.get(f"{self.config.base_url}/health")
                if resp.status_code == 200:
                    self.logger.info("OpenHands already running at %s", self.config.base_url)
                    return
        except Exception:
            pass

        self.logger.info("Starting OpenHands locally via Docker...")

        # Determine Docker socket path based on platform
        docker_socket = "/var/run/docker.sock"
        if platform.system().lower().startswith("win"):
            # On Windows with Docker Desktop, use the named pipe
            docker_socket = "//./pipe/docker_engine"

        self._server_process = subprocess.Popen([
            "docker", "run", "--rm",
            "--name", f"openhands-{self.worker_id}",
            "-p", "3000:3000",
            "-v", f"{docker_socket}:/var/run/docker.sock",
            "-v", f"{self.data_dir}/openhands:/workspace",
            "-e", f"OPENHANDS_API_KEY={self.config.api_key or ''}",
            "ghcr.io/openhands/openhands:latest",
        ])
        self._started_locally = True

        # Wait for server to be ready
        for _ in range(30):
            try:
                async with httpx.AsyncClient(timeout=2) as client:
                    resp = await client.get(f"{self.config.base_url}/health")
                    if resp.status_code == 200:
                        self.logger.info("OpenHands started successfully")
                        return
            except Exception:
                pass
            await asyncio.sleep(1)

        # Cleanup on failure
        if self._server_process:
            self._server_process.terminate()
            try:
                await asyncio.wait_for(
                    asyncio.get_event_loop().run_in_executor(None, self._server_process.wait),
                    timeout=5,
                )
            except asyncio.TimeoutError:
                self._server_process.kill()
            self._server_process = None
            self._started_locally = False

        raise RuntimeError("OpenHands failed to start within 30 seconds")

    async def execute_job(self, job_id: str, payload: Dict[str, Any]) -> ExecutionResult:
        """
        Execute a coding job via OpenHands.

        Args:
            job_id: Unique job identifier
            payload: Job payload containing objective, repository, tools, etc.

        Returns:
            ExecutionResult with structured outcome
        """
        objective = payload.get("objective", "")
        repository = payload.get("repository", {})
        repo_url = repository.get("url", "")
        time_limit = payload.get("time_limit_seconds", 1800)

        if not objective:
            return ExecutionResult(
                success=False,
                summary="No objective provided",
                changed_files=[],
                branch_ref=None,
                test_commands=[],
                test_results={},
                exit_codes=[],
                logs="",
                artifact_refs=[],
                usage_metadata=None,
                error="NO_OBJECTIVE",
            )

        if not repo_url:
            return ExecutionResult(
                success=False,
                summary="No repository URL provided",
                changed_files=[],
                branch_ref=None,
                test_commands=[],
                test_results={},
                exit_codes=[],
                logs="",
                artifact_refs=[],
                usage_metadata=None,
                error="NO_REPOSITORY",
            )

        # Build instruction for OpenHands
        instruction = self._build_instruction(payload)

        try:
            if not self._client:
                raise RuntimeError("HTTP client not initialized. Use async context manager.")
            client = self._client

            # Start conversation
            conversation_id = await self._start_conversation(client, instruction)

            # Monitor execution
            return await self._monitor_execution(client, conversation_id, time_limit)

        except asyncio.TimeoutError:
            return ExecutionResult(
                success=False,
                summary=f"Execution timed out after {time_limit}s",
                changed_files=[],
                branch_ref=None,
                test_commands=[],
                test_results={},
                exit_codes=[],
                logs="Timeout",
                artifact_refs=[],
                usage_metadata=None,
                error="TIMEOUT",
            )
        except Exception as e:
            self.logger.exception("OpenHands execution failed")
            return ExecutionResult(
                success=False,
                summary=f"Execution failed: {str(e)}",
                changed_files=[],
                branch_ref=None,
                test_commands=[],
                test_results={},
                exit_codes=[],
                logs=str(e),
                artifact_refs=[],
                usage_metadata=None,
                error=str(e),
            )

    def _build_instruction(self, payload: Dict[str, Any]) -> str:
        """Build the natural language instruction for OpenHands."""
        parts = []

        # Objective
        parts.append(f"## Objective\n{payload.get('objective', '')}")

        # Acceptance criteria
        criteria = payload.get("acceptance_criteria", [])
        if criteria:
            parts.append("## Acceptance Criteria\n" + "\n".join(f"- {c}" for c in criteria))

        # Context
        context = payload.get("context", {})
        if context:
            parts.append(f"## Context\n{json.dumps(context, indent=2)}")

        # Repository
        repo = payload.get("repository", {})
        if repo.get("url"):
            parts.append(f"## Repository\n- URL: {repo['url']}")
            if repo.get("branch"):
                parts.append(f"- Branch: {repo['branch']}")
            if repo.get("base_ref"):
                parts.append(f"- Base ref: {repo['base_ref']}")

        # Tools
        tools = payload.get("allowed_tools", [])
        if tools:
            parts.append(f"## Allowed Tools\n{', '.join(tools)}")

        # Network
        network = payload.get("allowed_network", [])
        if network:
            parts.append(f"## Allowed Network Destinations\n{', '.join(network)}")

        # Time limit
        time_limit = payload.get("time_limit_seconds", 1800)
        parts.append(f"## Time Limit\n{time_limit} seconds")

        # Result schema
        schema = payload.get("required_result_schema")
        if schema:
            parts.append(f"## Required Result Schema\n{json.dumps(schema, indent=2)}")

        # Cancellation behavior
        cancel_behavior = payload.get("cancellation_behavior", "graceful")
        parts.append(f"## Cancellation Behavior\n{cancel_behavior}")

        return "\n\n".join(parts)

    async def _start_conversation(self, client, instruction: str) -> str:
        """Start an OpenHands conversation and return conversation ID.

        OpenHands 0.59+ expects ``initial_user_msg`` (``InitSessionRequest``).
        Older builds used ``initial_message`` / ``message``; keep those as
        fallbacks so the adapter survives either API shape.
        """
        endpoints = [
            "/api/conversations",
            "/conversations",
            "/api/v1/conversations",
        ]
        payloads = [
            {"initial_user_msg": instruction},
            {"initial_message": instruction},
            {"message": instruction},
        ]

        last_error = "no response"
        for endpoint in endpoints:
            for payload in payloads:
                try:
                    response = await client.post(endpoint, json=payload)
                except Exception as exc:  # network/transport failure
                    last_error = f"{endpoint}: {type(exc).__name__}: {exc}"
                    continue

                if response.status_code in (200, 201):
                    data = response.json()
                    conversation_id = data.get("conversation_id") or data.get("id")
                    if conversation_id:
                        return conversation_id
                    last_error = f"{endpoint}: response had no conversation id"
                else:
                    last_error = (
                        f"{endpoint} ({next(iter(payload))}) -> "
                        f"HTTP {response.status_code}: {response.text[:200]}"
                    )

        raise RuntimeError(f"Failed to start OpenHands conversation - {last_error}")

    async def _monitor_execution(self, client, conversation_id: str, timeout: int) -> ExecutionResult:
        """Monitor OpenHands execution until it reaches a terminal state or times out."""
        start_time = time.time()
        poll_interval = 5
        terminal_states = {"STOPPED", "ERROR", "ARCHIVED"}

        while time.time() - start_time < timeout:
            # Try multiple status endpoints
            endpoints = [
                f"/api/conversations/{conversation_id}",
                f"/conversations/{conversation_id}",
                f"/api/v1/conversations/{conversation_id}",
            ]

            for endpoint in endpoints:
                try:
                    response = await client.get(endpoint)
                except Exception as e:
                    self.logger.warning("Error polling OpenHands: %s", e)
                    continue

                if response.status_code != 200:
                    continue

                data = response.json()
                status = str(data.get("status") or "").upper()
                if status in terminal_states:
                    return self._parse_result(data)
                # Conversation is alive; wait for the next poll.
                break

            await asyncio.sleep(poll_interval)

        # Timeout
        raise asyncio.TimeoutError(f"Execution exceeded {timeout}s")

    def _parse_result(self, data: Dict[str, Any]) -> ExecutionResult:
        """Parse an OpenHands conversation payload into the worker result shape."""
        result_data = data.get("result") or {}
        status = str(data.get("status") or "RUNNING").upper()

        if status in ("ERROR", "FAILED"):
            return ExecutionResult(
                success=False,
                summary=data.get("error") or data.get("message") or "OpenHands execution failed",
                changed_files=[],
                branch_ref=data.get("selected_branch"),
                test_commands=[],
                test_results={},
                exit_codes=[],
                logs=data.get("logs", ""),
                artifact_refs=[],
                usage_metadata=data.get("usage"),
                error="OPENHANDS_FAILED",
            )

        return ExecutionResult(
            success=data.get("success", status == "STOPPED"),
            summary=result_data.get(
                "summary",
                f"OpenHands conversation {data.get('conversation_id', '')} finished with status {status}",
            ),
            changed_files=result_data.get("changed_files", []),
            branch_ref=result_data.get("branch_ref") or data.get("selected_branch"),
            test_commands=result_data.get("test_commands", []),
            test_results=result_data.get("test_results", {}),
            exit_codes=result_data.get("exit_codes", []),
            logs=data.get("logs", ""),
            artifact_refs=result_data.get("artifact_refs", []),
            usage_metadata=data.get("usage"),
            error=None,
        )


# Synchronous wrapper for worker daemon
class SyncOpenHandsExecutor:
    """Synchronous executor that runs OpenHands jobs."""

    def __init__(self, config: OpenHandsConfig, worker_id: str, data_dir: Path):
        self.config = config
        self.worker_id = worker_id
        self.data_dir = data_dir

    def execute_job(self, job_id: str, payload: Dict[str, Any]) -> ExecutionResult:
        """Execute job synchronously (safe from sync and async contexts)."""
        import asyncio
        import concurrent.futures

        async def _run() -> ExecutionResult:
            async with OpenHandsAdapter(self.config, self.worker_id, self.data_dir) as adapter:
                return await adapter.execute_job(job_id, payload)

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            # No running loop in this thread: the normal case.
            return asyncio.run(_run())

        # A loop is already running (e.g. called from async code). Running
        # run_until_complete here would raise "loop already running", so run the
        # coroutine in a dedicated worker thread with its own event loop.
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(lambda: asyncio.run(_run())).result()


# Fallback local execution when OpenHands is not available
class LocalFallbackExecutor:
    """
    Fallback executor that runs simple commands locally.

    Used when OpenHands is not available or for development.
    """

    def __init__(self, workspace_root: Path):
        self.workspace_root = workspace_root
        self.logger = logging.getLogger("supnum_worker.local_fallback")

    def execute_job(self, job_id: str, payload: Dict[str, Any]) -> ExecutionResult:
        """Execute a simple coding task locally as fallback.

        Supports two shapes: a repository clone plus test commands, or a direct
        command from ``execution.command`` (used for demo/smoke jobs that have
        no repository).
        """
        repo = payload.get("repository") or {}
        repo_url = repo.get("url", "") if isinstance(repo, dict) else ""
        base_ref = repo.get("base_ref", "main") if isinstance(repo, dict) else "main"
        execution = payload.get("execution") or {}
        direct_command = execution.get("command") if isinstance(execution, dict) else None
        time_limit = payload.get("time_limit_seconds", 1800)

        if not repo_url and not direct_command:
            return ExecutionResult(
                success=False,
                summary="No repository URL or command provided",
                changed_files=[],
                branch_ref=None,
                test_commands=[],
                test_results={},
                exit_codes=[],
                logs="",
                artifact_refs=[],
                usage_metadata=None,
                error="NO_REPOSITORY",
            )

        work_dir = self.workspace_root / f"job_{job_id}"
        work_dir.mkdir(parents=True, exist_ok=True)

        try:
            if repo_url:
                self.logger.info("Cloning repository %s to %s", repo_url, work_dir)
                clone_result = subprocess.run(
                    ["git", "clone", "--depth", "1", "--branch", base_ref, repo_url, "."],
                    cwd=work_dir,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                if clone_result.returncode != 0:
                    return ExecutionResult(
                        success=False,
                        summary="Failed to clone repository",
                        changed_files=[],
                        branch_ref=None,
                        test_commands=[],
                        test_results={},
                        exit_codes=[clone_result.returncode],
                        logs=clone_result.stderr,
                        artifact_refs=[],
                        usage_metadata=None,
                        error="GIT_CLONE_FAILED",
                    )

            # Build the command list from the execution spec or test commands.
            commands: List[str] = []
            if direct_command:
                if isinstance(direct_command, str):
                    commands.append(direct_command)
                else:
                    commands.append(" ".join(str(part) for part in direct_command))
            else:
                commands.extend(payload.get("test_commands") or ["python -m pytest --collect-only -q"])

            all_passed = True
            test_results = {}
            exit_codes = []
            logs: List[str] = []

            for cmd in commands:
                self.logger.info("Running command: %s", cmd)
                try:
                    parts = shlex.split(cmd)
                    result = subprocess.run(
                        parts,
                        cwd=work_dir,
                        shell=False,
                        capture_output=True,
                        text=True,
                        timeout=min(300, max(1, int(time_limit))),
                    )
                    exit_codes.append(result.returncode)
                    logs.append(f"$ {cmd}\n{result.stdout}\n{result.stderr}")
                    test_results[cmd] = {
                        "passed": result.returncode == 0,
                        "exit_code": result.returncode,
                        "stdout": result.stdout[:2000],
                        "stderr": result.stderr[:2000],
                    }
                    if result.returncode != 0:
                        all_passed = False
                except subprocess.TimeoutExpired:
                    all_passed = False
                    exit_codes.append(-1)
                    logs.append(f"$ {cmd}\nTIMEOUT")
                    test_results[cmd] = {"passed": False, "error": "TIMEOUT"}
                except Exception as e:
                    all_passed = False
                    exit_codes.append(-1)
                    logs.append(f"$ {cmd}\nERROR: {e}")
                    test_results[cmd] = {"passed": False, "error": str(e)}

            # Get changed files (only meaningful for a git worktree)
            changed_files = []
            if repo_url:
                try:
                    diff_result = subprocess.run(
                        ["git", "diff", "--name-only"],
                        cwd=work_dir,
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                    if diff_result.returncode == 0:
                        changed_files = [f for f in diff_result.stdout.strip().split("\n") if f]
                except Exception:
                    pass

            return ExecutionResult(
                success=all_passed,
                summary="Local fallback execution completed" if all_passed else "Some tests failed",
                changed_files=changed_files,
                branch_ref=base_ref,
                test_commands=commands,
                test_results=test_results,
                exit_codes=exit_codes,
                logs="\n".join(logs),
                artifact_refs=[],
                usage_metadata=None,
                error=None if all_passed else "TEST_FAILED",
            )

        except subprocess.TimeoutExpired:
            return ExecutionResult(
                success=False,
                summary="Execution timed out",
                changed_files=[],
                branch_ref=None,
                test_commands=[],
                test_results={},
                exit_codes=[],
                logs="Timeout",
                artifact_refs=[],
                usage_metadata=None,
                error="TIMEOUT",
            )
        except Exception as e:
            self.logger.exception("Local fallback execution failed")
            return ExecutionResult(
                success=False,
                summary=f"Local fallback execution failed: {str(e)}",
                changed_files=[],
                branch_ref=None,
                test_commands=[],
                test_results={},
                exit_codes=[],
                logs=str(e),
                artifact_refs=[],
                usage_metadata=None,
                error=str(e),
            )
        finally:
            # Optionally cleanup workspace
            pass