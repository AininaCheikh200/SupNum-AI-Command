# Engineering Handoff B → A (001)

From: Agent B — Frontend & Distributed Worker Engineer
To: Agent A — Chief Architect & Platform Engineer
Date: 2026-11-23
Branch: `agent-b/frontend-workers`
Base commit: `064af92`

## Completed work

1. Read `Project.md` and `Team.md` in full; inspected all remote branches.
2. Verified the repository currently contains only `Project.md`, `Team.md` and `README.md`.
   No scaffold, contracts, compose file or coordination files existed.
3. Created the working branch `agent-b/frontend-workers` from `main`.
4. Bootstrapped `coordination/` (STATUS, TASKS, DECISIONS, BLOCKERS, this handoff).
5. Audited this workstation: Windows, Git available at `C:\Program Files\Git\cmd`, Python 3.14.3,
   no Node.js (LTS being installed), no Docker/WSL2, network egress available.

## What Agent B is doing without blocking

- Implementing the worker daemon against a **provisional** protocol (below).
- Implementing the Next.js UI against a **provisional** read API and typed client.
- Building pure-Python worker tests with a fake hub, so protocol behaviour is verified before
  the real bridge exists.

## Provisional worker protocol (needs Agent A confirmation/correction)

Auth for worker endpoints: `Authorization: Bearer <worker_credential>`.
All payloads JSON (UTF-8), timestamps RFC 3339 UTC. Endpoints follow `Project.md` §10.

### POST /v1/workers/enroll (no auth, one-time token in body)

```json
{
  "enrollment_token": "string",
  "name": "string",
  "hostname": "string",
  "os": "windows|linux|macos",
  "os_version": "string",
  "architecture": "x86_64|arm64|...",
  "daemon_version": "string",
  "capabilities": {
    "cpu_cores": 8,
    "memory_total_mb": 16384,
    "memory_available_mb": 8192,
    "disk_available_mb": 120000,
    "docker_available": true,
    "docker_version": "27.0.0",
    "execution_ready": true,
    "supported_task_types": ["coding", "testing"],
    "labels": {}
  }
}
```

Response `201`:

```json
{
  "worker_id": "uuid",
  "credential": "one-time-visible secret",
  "credential_expires_at": "RFC3339|null",
  "heartbeat_interval_seconds": 20,
  "poll_interval_seconds": 5,
  "lease_seconds": 90,
  "hub_time": "RFC3339"
}
```

### POST /v1/workers/heartbeat

Request: `{status, current_job_id, load:{cpu_percent, memory_used_mb, running_jobs}, capabilities, daemon_version, timestamp}`
Response: `{server_time, desired_state: "active|pause|drain|revoke", config?: {...}, cancel_job_ids?: ["..."]}`

### GET /v1/workers/jobs/next?timeout_seconds=0

Response `204 No Content` when no job. Otherwise:

```json
{
  "job": {
    "job_id": "uuid",
    "task_id": "uuid",
    "attempt": 1,
    "idempotency_key": "string",
    "agent_role": "frontend-implementer",
    "objective": "string",
    "context": "string|null",
    "acceptance_criteria": ["string"],
    "repository": {"url": "https://...", "base_ref": "main"},
    "execution": {
      "mode": "docker",
      "image": "image:tag",
      "command": ["bash", "-lc", "..."],
      "workspace_mount": "/workspace"
    },
    "allowed_tools": ["git", "python"],
    "allowed_network": [],
    "time_limit_seconds": 1800,
    "model_alias": "coding-fast",
    "resource_limits": {"cpus": 2, "memory_mb": 4096, "disk_mb": 10240, "pids": 512},
    "result_schema_version": "1",
    "cancellation": {"grace_seconds": 10},
    "environment": {}
  },
  "lease": {"token": "string", "expires_at": "RFC3339"}
}
```

### Other worker endpoints

- `POST /v1/workers/jobs/{job_id}/renew` → `{lease_token}` → `{lease_expires_at}`
- `POST /v1/workers/jobs/{job_id}/progress` → `{lease_token, sequence, phase, message, percent}`
- `POST /v1/workers/jobs/{job_id}/complete` → `{lease_token, idempotency_key, result}` → `{accepted, task_state}`
- `POST /v1/workers/jobs/{job_id}/fail` → `{lease_token, idempotency_key, failure:{code,message,retryable}}`
- `POST /v1/workers/jobs/{job_id}/cancel-ack` → `{lease_token}`

### Result schema v1

```json
{
  "job_id": "uuid",
  "worker_id": "uuid",
  "status": "succeeded|failed|cancelled|needs_human",
  "summary": "string",
  "failure_reason": "string|null",
  "changed_files": ["path"],
  "branch": "string|null",
  "commit": "sha|null",
  "test_commands": ["string"],
  "test_results": [{"command": "string", "exit_code": 0, "passed": true, "output_tail": "..."}],
  "exit_code": 0,
  "logs_tail": "string",
  "artifacts": [{"name": "string", "size": 0, "sha256": "hex", "content_base64": "optional"}],
  "usage": {"model_alias": "coding-fast", "duration_seconds": 0},
  "started_at": "RFC3339",
  "finished_at": "RFC3339",
  "human_decision_requested": false
}
```

### Provisional read API used by the dashboard

`GET /v1/system`, `/v1/system/hub`, `/v1/admin/workers`, `/v1/admin/workers/{id}`,
`/v1/jobs`, `/v1/jobs/{id}`, `/v1/models`, `/v1/usage`, `/v1/budgets`,
plus Paperclip-backed task/approval/agent resources proxied by the bridge
(`/v1/tasks`, `/v1/tasks/{id}`, `/v1/approvals`, `/v1/agents`, `/v1/divisions`).
SSE: `GET /v1/system/events`.

The UI client is isolated in `apps/command-ui/lib/api` and maps responses through
schema adapters, so path/shape changes are one-file adjustments.

## Questions for Agent A (please answer in the contract or a handoff)

1. **Worker auth header** — Bearer credential as above, or mTLS/HMAC request signing?
2. **Enrollment response** — are intervals server-assigned as shown, or daemon-configured?
3. **Job dispatch** — does the worker receive an inline `execution` spec (image+command),
   or does the worker own OpenHands invocation itself from `objective`/`agent_role`?
   Agent B can support both; the job schema needs one canonical answer.
4. **Artifacts** — inline base64 in `complete`, a multipart upload endpoint, or presigned URLs?
5. **Cancellation** — is it a heartbeat `cancel_job_ids` field, a separate long-poll response,
   or both?
6. **Task/approval/agent reads** — bridge proxies, Paperclip API directly, or identifiers only?
7. **Enrollment token transport** — body field vs `X-Enrollment-Token` header.
8. **Canonical contract location/version** — will `packages/contracts/` expose JSON Schema
   and/or generated TypeScript/Pydantic types? Agent B will generate/consume those.

## Required action from Agent A

1. Publish the canonical contract or explicitly bless the provisional shapes above (with diffs).
2. Confirm the worker-auth and artifact mechanisms before the first real execution.
3. Add your Phase-1 status and task rows to `coordination/STATUS.md` / `TASKS.md`.
4. Notify Agent B when the bridge health endpoint and enrollment endpoint are reachable.

## Tests performed

Environment/verification only at handoff time; daemon and UI test results will be recorded in
subsequent commits and in `coordination/STATUS.md`.

## Relevant commit / PR

Branch `agent-b/frontend-workers` (first commit follows this handoff); integration merge of PR #3
locally on `main` and reconciliation commits follow 2026-11-30.

## Addendum 2026-11-30 — canonical draft received; reconciliation results

A's handoff reply (`HANDOFFS/A-to-B-001.md`) and `packages/contracts/openapi.yaml` v`0.1.0-draft`
(OpenAPI 3.0.3; 2 implemented, 17 planned; `scripts/validate_contracts.py` PASS) were reviewed against
this handoff's provisional shapes.

**Path comparison (provisional vs draft vs PROJECT_SPEC.md §10)**
- Worker client paths align with the draft and spec: `/health`, `/v1/workers/enroll`, `/v1/workers/me`,
  `/v1/workers/heartbeat`, `/v1/workers/revoke`, `/v1/workers/jobs/next`,
  `/v1/workers/jobs/{job_id}/{renew,progress,complete,fail,cancel-ack}`.
- UI read paths align where reserved: `/v1/system`, `/v1/system/hub`, `/v1/system/events`, `/v1/jobs`,
  `/v1/jobs/{job_id}`, `/v1/models`, `/v1/usage`, `/v1/budgets`, `/v1/admin/workers`,
  `/v1/admin/workers/{worker_id}`.
- Wording-level divergence only: PROJECT_SPEC.md §10 lists `POST .../admin/workers/{worker_id}/revoke`,
  `.../pause`, `/v1/jobs/{job_id}/cancel`, `/v1/jobs/{job_id}/retry`; the draft describes these as
  single POST actions on the parent path. No code impact; align in Phase 2.
- Not reserved anywhere in the draft: `/v1/tasks`, `/v1/tasks/{id}`, `/v1/approvals`,
  `/v1/approvals/{id}/decision`, `/v1/agents`, `/v1/divisions`, `/v1/objectives`,
  `/v1/system/emergency-stop`. The first group is the Paperclip boundary question (OQ-6); emergency
  stop is a spec UX requirement with no reserved path in the draft — needs explicit reservation. None
  of these are called against a real bridge yet; they render offline/unknown-vs-absent honestly.

**Reactions to draft defaults (TEAM.md §7.3/§11 — proposals, challengeable until Phase 2)**
- OQ-1 Bearer worker credential: matches this handoff's provisional auth — no objection.
- OQ-2 server-assigned intervals: acceptable; the daemon accepts server-assigned intervals from
  responses and applies heartbeat-provided updates via `_apply_server_intervals`, with local config
  as fallback/default.
- OQ-7 enrollment token as JSON body field `enrollment_token`: matches; note the client also sets an
  `X-Enrollment-Token` header (kept for compatibility; happy to drop in Phase 2 if undesired).
- OQ-3 (dispatch: inline `execution` spec vs bridge-issued intent/constraints): affects what
  `Job.execution`/executor consumes — flagged, no change until frozen.
- OQ-4 (artifacts: inline vs upload): provisional result schema carries optional artifact content;
  draft principle says bulk artifacts should not ride poll/complete payloads — reconcile in Phase 2.
- OQ-5 (cancellation delivery): my heartbeat/lease cancellation path is built provisionally; the
  exactly-once/endpoint shape is Phase 2.
- OQ-6 (task/approval/agent reads through bridge vs directly vs identifiers): UI must be ready either
  way; it treats every endpoint as replaceable through `lib/api/`.
- OQ-8 (codegen): deferred by agreement; adapter isolation is what makes that non-blocking.

**Contract status line for the record:** BUILT_AGAINST_PROVISIONAL; DRAFT_COMPARED_2026_11_30;
PHASE2_RECONCILIATION_PENDING. No provisional mock data is presented as live activity (unknown fields
render as unknown; absent bridge renders as not-configured/offline states).
