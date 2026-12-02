"""Paperclip HTTP adapter — translates Paperclip invocations to OpenHands execution."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from app.api.auth import get_admin_principal, get_store_dep
from app.core.errors import ApiProblem
from app.core.security import Principal
from app.core.store import Store

router = APIRouter(prefix="/v1/paperclip", tags=["paperclip-adapter"])


# ---------- Models ----------

class PaperclipInvocation(BaseModel):
    """Incoming Paperclip task invocation."""
    task_id: str = Field(..., description="Paperclip task UUID")
    objective: str = Field(..., description="Human-readable objective")
    acceptance_criteria: list[str] = Field(default_factory=list)
    context: dict = Field(default_factory=dict, description="Additional context")
    repository: dict | None = Field(None, description="Repository info: url, branch, base_ref")
    allowed_tools: list[str] = Field(default_factory=list)
    allowed_network: list[str] = Field(default_factory=list)
    time_limit_seconds: int = Field(default=1800, ge=60, le=7200)
    model_alias: str = Field(default="auto", description="Alias or 'auto' to let the router decide")
    task_type: str | None = Field(None, description="planning|code|review|design|docs|general")
    resource_limits: dict | None = Field(None, description="cpu, memory, disk limits")
    required_result_schema: dict | None = Field(None)
    cancellation_behavior: str = Field(default="graceful")
    agent_role: str = Field(default="unassigned")
    execution: dict | None = Field(
        None,
        description="Execution spec: {mode: local|docker|openhands, command, test_commands, image}",
    )


class PaperclipAdapterResponse(BaseModel):
    """Response to Paperclip after job creation."""
    job_id: str
    status: str = "queued"
    message: str = "Job queued for worker execution"
    model_alias: str | None = None
    routing: dict | None = None


class PaperclipResult(BaseModel):
    """Structured result returned to Paperclip.

    Accepts both the bridge's canonical result and the worker daemon's result
    wire, which uses ``branch`` / ``exit_code`` / ``logs_tail`` / ``artifacts``.
    """
    job_id: str
    task_id: str
    status: str  # succeeded, failed, cancelled
    summary: str
    changed_files: list[str] = Field(default_factory=list)
    branch_ref: str | None = None
    test_commands: list[str] = Field(default_factory=list)
    test_results: dict = Field(default_factory=dict)
    exit_codes: list[int] = Field(default_factory=list)
    logs: str = ""
    artifact_refs: list[dict] = Field(default_factory=list)
    usage_metadata: dict | None = None
    started_at: str
    finished_at: str
    human_decision_requested: dict | None = None


# ---------- Endpoints ----------

@router.post(
    "/invoke",
    response_model=PaperclipAdapterResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Paperclip task invocation — creates execution job",
)
async def paperclip_invoke(
    invocation: PaperclipInvocation,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> PaperclipAdapterResponse:
    """
    Accept a Paperclip task invocation and create a queued execution job.

    The bridge validates the payload, persists a job record, and returns a job_id.
    A worker will poll, lease, and execute the job via OpenHands.
    """
    # Validate required fields
    if not invocation.objective or not invocation.objective.strip():
        raise ApiProblem(422, "VALIDATION_ERROR", "objective is required")

    # Route the model before persisting: "auto" is resolved to a concrete alias,
    # and the chosen model is recorded for auditability.
    from app.core.model_router import get_router

    router = get_router()
    if invocation.model_alias in (None, "", "auto"):
        route = router.select(invocation.objective, invocation.task_type)
        model_alias = route.alias
        routing = route.to_dict()
    else:
        model_alias = invocation.model_alias
        routing = {"alias": model_alias, "reason": "explicit"}

    # Create job record
    job_id = f"job_{secrets.token_hex(12)}"

    payload = {
        "task_id": invocation.task_id,
        "objective": invocation.objective,
        "acceptance_criteria": invocation.acceptance_criteria,
        "context": invocation.context,
        "repository": invocation.repository,
        "allowed_tools": invocation.allowed_tools,
        "allowed_network": invocation.allowed_network,
        "time_limit_seconds": invocation.time_limit_seconds,
        "model_alias": model_alias,
        "routing": routing,
        "resource_limits": invocation.resource_limits,
        "required_result_schema": invocation.required_result_schema,
        "cancellation_behavior": invocation.cancellation_behavior,
        "agent_role": invocation.agent_role,
        "source": "paperclip",
        "paperclip_task_id": invocation.task_id,
    }
    if invocation.execution:
        payload["execution"] = invocation.execution

    store.insert_job(job_id, task_id=invocation.task_id, payload=payload)

    # Emit event
    store.insert_event(
        message=f"Paperclip invocation for task {invocation.task_id}",
        severity="info",
        event_type="paperclip_invocation",
        actor=principal.subject,
        task_id=invocation.task_id,
        job_id=job_id,
    )

    return PaperclipAdapterResponse(
        job_id=job_id,
        status="queued",
        message="Job queued for worker execution",
        model_alias=model_alias,
        routing=routing,
    )


@router.get(
    "/jobs/{job_id}/result",
    response_model=PaperclipResult,
    summary="Get structured result for Paperclip",
)
async def paperclip_get_result(
    job_id: str,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> PaperclipResult:
    """Retrieve the structured result of a completed job for Paperclip."""
    job = store.get_job(job_id)
    if not job:
        raise ApiProblem(404, "JOB_NOT_FOUND", "Job not found")

    if job.get("status") not in ("completed", "failed", "cancelled"):
        raise ApiProblem(409, "INVALID_STATE", f"Job not in terminal state: {job.get('status')}")

    # Build Paperclip-compatible result, tolerating both result dialects.
    result = job.get("result") or {}
    failure = job.get("failure") or {}

    raw_tests = result.get("test_results")
    if isinstance(raw_tests, list):
        test_results = {"results": raw_tests}
    elif isinstance(raw_tests, dict):
        test_results = raw_tests
    else:
        test_results = {}

    exit_codes = result.get("exit_codes")
    if not isinstance(exit_codes, list):
        single = result.get("exit_code")
        exit_codes = [single] if isinstance(single, int) else []

    logs = result.get("logs")
    if not logs:
        logs = result.get("logs_tail") or failure.get("logs") or ""

    artifact_refs = result.get("artifact_refs") or result.get("artifacts") or []
    branch_ref = result.get("branch_ref") or result.get("branch")

    decision = result.get("human_decision_requested")
    if isinstance(decision, bool):
        decision = {"requested": decision} if decision else None
    elif not isinstance(decision, dict):
        decision = None

    return PaperclipResult(
        job_id=job["id"],
        task_id=job.get("task_id") or job["id"],
        status=job["status"],
        summary=result.get("summary") or failure.get("message") or "No summary",
        changed_files=result.get("changed_files") or [],
        branch_ref=branch_ref,
        test_commands=result.get("test_commands") or [],
        test_results=test_results,
        exit_codes=exit_codes,
        logs=logs,
        artifact_refs=artifact_refs if isinstance(artifact_refs, list) else [],
        usage_metadata=result.get("usage_metadata") or result.get("usage"),
        started_at=result.get("started_at") or job.get("created_at", ""),
        finished_at=result.get("finished_at") or job.get("finished_at", ""),
        human_decision_requested=decision,
    )


@router.post(
    "/jobs/{job_id}/callback",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Paperclip callback — notifies Paperclip of job completion",
)
async def paperclip_callback(
    job_id: str,
    principal: Principal = Depends(get_admin_principal),
    store: Store = Depends(get_store_dep),
) -> None:
    """
    Callback endpoint for Paperclip to acknowledge receipt of result.

    In Phase 2 this is a no-op; in later phases it could trigger webhook delivery.
    """
    job = store.get_job(job_id)
    if not job:
        raise ApiProblem(404, "JOB_NOT_FOUND", "Job not found")

    # Mark that Paperclip has been notified
    store.update_job(job_id, paperclip_notified=True)

    # Emit event
    store.insert_event(
        message=f"Paperclip notified of job {job_id} completion",
        severity="info",
        event_type="paperclip_callback",
        actor=principal.subject,
        job_id=job_id,
    )