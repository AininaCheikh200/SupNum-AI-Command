"""OpenHands adapter — translates bridge jobs to OpenHands execution requests."""

from __future__ import annotations

import asyncio
import json
import logging
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)


@dataclass
class OpenHandsConfig:
    """OpenHands connection configuration."""
    base_url: str = "http://openhands:3000"
    api_key: str | None = None
    timeout_seconds: int = 300


@dataclass
class ExecutionResult:
    """Result of an OpenHands execution."""
    success: bool
    summary: str
    changed_files: list[str]
    branch_ref: str | None
    test_commands: list[str]
    test_results: dict
    exit_codes: list[int]
    logs: str
    artifact_refs: list[dict]
    usage_metadata: dict | None
    error: str | None = None


class OpenHandsAdapter:
    """
    Adapter for executing coding tasks via OpenHands.

    This translates a bridge job payload into an OpenHands conversation,
    monitors execution, and returns structured results.
    """

    def __init__(self, config: OpenHandsConfig | None = None):
        self.config = config or OpenHandsConfig()
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            base_url=self.config.base_url,
            timeout=httpx.Timeout(self.config.timeout_seconds),
            headers={"Authorization": f"Bearer {self.config.api_key}"} if self.config.api_key else {},
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._client:
            await self._client.aclose()

    async def execute_job(self, job_id: str, payload: dict) -> ExecutionResult:
        """
        Execute a coding job via OpenHands.

        The payload should contain:
        - objective: the coding task
        - repository: {url, branch, base_ref}
        - allowed_tools: list of tool names
        - allowed_network: list of allowed domains
        - time_limit_seconds: max execution time
        - model_alias: which model to use
        - resource_limits: {cpu, memory, disk}
        - required_result_schema: optional JSON schema
        """
        objective = payload.get("objective", "")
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
                error="No objective provided",
            )

        # Build the OpenHands instruction
        instruction = self._build_instruction(payload)

        try:
            # Start OpenHands conversation
            conversation_id = await self._start_conversation(instruction)

            # Monitor execution with timeout
            result = await self._monitor_execution(conversation_id, time_limit)

            return result

        except TimeoutError:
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
            logger.exception("OpenHands execution failed")
            return ExecutionResult(
                success=False,
                summary=f"Execution failed: {e!s}",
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

    def _build_instruction(self, payload: dict) -> str:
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

    async def _start_conversation(self, instruction: str) -> str:
        """Start an OpenHands conversation and return conversation ID."""
        if not self._client:
            raise RuntimeError("Client not initialized")

        # OpenHands API: start a new conversation
        response = await self._client.post(
            "/api/conversations",
            json={"initial_message": instruction},
        )
        response.raise_for_status()
        data = response.json()
        return data.get("conversation_id") or data.get("id")

    async def _monitor_execution(self, conversation_id: str, timeout: int) -> ExecutionResult:
        """Monitor OpenHands execution until completion or timeout."""
        if not self._client:
            raise RuntimeError("Client not initialized")

        start_time = time.time()
        poll_interval = 5

        while time.time() - start_time < timeout:
            try:
                # Check conversation status
                response = await self._client.get(f"/api/conversations/{conversation_id}")
                response.raise_for_status()
                data = response.json()

                status = data.get("status", "running")
                if status == "completed":
                    return self._parse_result(data)
                elif status == "failed":
                    return ExecutionResult(
                        success=False,
                        summary=data.get("error", "OpenHands execution failed"),
                        changed_files=[],
                        branch_ref=None,
                        test_commands=[],
                        test_results={},
                        exit_codes=[],
                        logs=data.get("logs", ""),
                        artifact_refs=[],
                        usage_metadata=data.get("usage"),
                        error="OPENHANDS_FAILED",
                    )

                await asyncio.sleep(poll_interval)

            except httpx.HTTPError as e:
                logger.warning("Error polling OpenHands: %s", e)
                await asyncio.sleep(poll_interval)

        # Timeout
        raise TimeoutError(f"Execution exceeded {timeout}s")

    def _parse_result(self, data: dict) -> ExecutionResult:
        """Parse OpenHands result into structured format."""
        result_data = data.get("result", {})
        return ExecutionResult(
            success=data.get("success", True),
            summary=result_data.get("summary", "Task completed"),
            changed_files=result_data.get("changed_files", []),
            branch_ref=result_data.get("branch_ref"),
            test_commands=result_data.get("test_commands", []),
            test_results=result_data.get("test_results", {}),
            exit_codes=result_data.get("exit_codes", []),
            logs=data.get("logs", ""),
            artifact_refs=result_data.get("artifact_refs", []),
            usage_metadata=data.get("usage"),
            error=None,
        )


# Synchronous wrapper for worker daemon integration
class SyncOpenHandsAdapter:
    """Synchronous wrapper for the async OpenHands adapter."""

    def __init__(self, config: OpenHandsConfig | None = None):
        self.config = config or OpenHandsConfig()

    def execute_job(self, job_id: str, payload: dict) -> ExecutionResult:
        """Execute job synchronously (for worker daemon)."""
        async def _run():
            async with OpenHandsAdapter(self.config) as adapter:
                return await adapter.execute_job(job_id, payload)

        return asyncio.run(_run())


# Local execution fallback (when OpenHands is not available)
class LocalExecutionAdapter:
    """
    Fallback adapter that executes tasks locally via bash/python.

    Used when OpenHands is not available or for simple tasks.
    """

    def __init__(self, workspace_root: Path):
        self.workspace_root = workspace_root

    def execute_job(self, job_id: str, payload: dict) -> ExecutionResult:
        """Execute a simple coding task locally."""
        repository = payload.get("repository", {}) or {}
        repo_url = repository.get("url", "")
        base_ref = repository.get("base_ref", "main")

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

        # Create workspace
        work_dir = self.workspace_root / f"job_{job_id}"
        work_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Clone repository
            clone_result = subprocess.run(  # noqa: PLW1510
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

            # For MVP: just run a simple test to verify the repo works
            # In Phase 2+, this would invoke OpenHands with the objective
            test_result = subprocess.run(  # noqa: PLW1510
                ["python", "-m", "pytest", "--collect-only", "-q"],
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=60,
            )

            # Get changed files (none for dry run)
            changed_files = []

            return ExecutionResult(
                success=test_result.returncode == 0,
                summary="Local dry-run execution completed" if test_result.returncode == 0 else "Tests failed to collect",
                changed_files=changed_files,
                branch_ref=base_ref,
                test_commands=["python -m pytest --collect-only -q"],
                test_results={"collected": test_result.returncode == 0, "output": test_result.stdout[:500]},
                exit_codes=[test_result.returncode],
                logs=test_result.stdout + "\n" + test_result.stderr,
                artifact_refs=[],
                usage_metadata=None,
                error=None if test_result.returncode == 0 else "TEST_COLLECTION_FAILED",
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
        except Exception as e:  # noqa: BLE001
            return ExecutionResult(
                success=False,
                summary=f"Local execution failed: {e!s}",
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
            # Cleanup (optional - keep for debugging)
            pass