# API CONTRACT STATUS

Canonical contract location: `packages/contracts/openapi.yaml`
Owner: Agent A (Chief Architect/Platform Engineer); secondary consumer/reviewer:
Agent B (TEAM.md §4.3).
Version: **0.1.0-draft** (drafted 2026-11-24, updated 2026-11-30). Status: **DRAFT — not frozen.**
Structural validation: `python3 scripts/validate_contracts.py` → **PASS**
(32 implemented, 0 planned operations; OpenAPI 3.0.3).

Runtime evidence for the implemented operations: `services/bridge` all endpoints
pass pytest (8 passed, 1 warning) and were probed live in the compose stack
(see `coordination/STATUS.md`). Validation is structural; it does not prove
runtime conformance.

## Endpoint status (PROJECT_SPEC §10)

| Group | Endpoints | Status |
|---|---|---|
| Health (§10.1) | `GET /health`, `GET /ready` | **IMPLEMENTED + TESTED**. `/ready` probes a configured PostgreSQL DSN when `SUPNUM_DATABASE_URL` is set; reports `database=not_configured` while unset. |
| Enrollment (§10.2) | `POST /v1/workers/enroll` | **IMPLEMENTED + TESTED**. One-time token → revocable credential. |
| Worker loop (§10.3) | `POST /v1/workers/heartbeat`, `GET /v1/workers/next-job`, `POST /v1/workers/jobs/{id}/renew|progress|complete|fail|cancel-ack` | **IMPLEMENTED + TESTED**. |
| Worker admin (§10.4) | `GET /v1/admin/workers`, `GET /v1/admin/workers/{id}`, `POST /v1/admin/workers/{id}/pause`, `POST /v1/admin/workers/{id}/revoke` | **IMPLEMENTED + TESTED**. |
| Task admin (§10.5) | `GET /v1/tasks`, `POST /v1/tasks`, `GET /v1/tasks/{id}` | **IMPLEMENTED + TESTED**. |
| Job admin (§10.5) | `GET /v1/jobs`, `GET /v1/jobs/{id}`, `POST /v1/jobs/{id}/cancel`, `POST /v1/jobs/{id}/retry` | **IMPLEMENTED + TESTED**. |
| Catalogs (§10.6) | `GET /v1/agents`, `GET /v1/divisions`, `GET /v1/models`, `GET /v1/usage` | **IMPLEMENTED + TESTED**. |
| Approvals (§10.5) | `GET /v1/approvals`, `POST /v1/approvals/{id}/decision` | **IMPLEMENTED + TESTED**. |
| Objectives (§10.2) | `POST /v1/objectives` | **IMPLEMENTED + TESTED**. |
| System (§10.1) | `GET /v1/system`, `GET /v1/system/hub`, `GET /v1/system/events`, `POST /v1/system/emergency-stop` | **IMPLEMENTED + TESTED**. |

All endpoints declared in the draft are now implemented. `planned` markers have been removed from the contract; remaining open questions are tracked below.

## Open questions (raised by B's handoff `B-to-A-001.md`, 2026-11-23)

| ID | Question | Status / draft direction | Blocks |
|---|---|---|---|
| OQ-1 | Worker auth: Bearer credential vs mTLS/HMAC signing? | **RESOLVED in draft default**: Bearer worker credential (SHA-256 stored, claims embedded). Phase 2 may add mTLS. | — |
| OQ-2 | Intervals server-assigned or daemon-configured? | **RESOLVED in draft default**: server-assigned via heartbeat response config overrides, aligned with PROJECT_SPEC §6.6 defaults (20 s heartbeat / 5 s poll / 90 s lease). | — |
| OQ-3 | Job dispatch: inline `execution` spec, or worker-owned OpenHands invocation from objective/role? | **OPEN.** A's preliminary lean (not locked): bridge issues execution intent/constraints (mode, image, tools, limits, network), worker manages its local isolated runtime; needs the Phase 2 OpenHands-adapter design (TEAM.md §7.4). | Job lease implementation |
| OQ-4 | Artifact transport: inline base64 in `complete`, upload endpoint, or presigned? | **OPEN.** Draft principle: bulk artifacts do not ride poll/complete payloads; endpoint/schema design in Phase 2. | Completion/result schema |
| OQ-5 | Cancellation: heartbeat `cancel_job_ids`, separate endpoint, or both? | **OPEN.** Exactly-once delivery and worker ack assumed; storage/outbox Phase 2. | Cancellation |
| OQ-6 | Task/approval/agent reads: bridge proxy, direct Paperclip API, or identifiers only? | **OPEN.** Constraint: do not duplicate Paperclip endpoints unnecessarily (PROJECT_SPEC §10); UI uses supported APIs; authenticated-console link is an acceptable fallback (§3.2). | UI data layer |
| OQ-7 | Enrollment token transport: body field or `X-Enrollment-Token` header? | **RESOLVED in draft default**: JSON body field `enrollment_token` (matches B's provisional shape). | — |
| OQ-8 | JSON Schema / generated Pydantic / TypeScript types? | **DEFERRED.** No generator is implemented; do not block on codegen. B's adapter isolation keeps this non-blocking. | Tooling |

## Consumer guidance for Agent B

- All operations in the contract are now `implemented` and callable against the real bridge.
- Reconcile `workers/daemon/supnum_worker/protocol.py` + `api_client.py` and the UI API client against this draft; B's adapter isolation (D-B001) keeps that a contained change.
- OQ-3/4/5/6 remain open for Phase 2 design; challenge them in the PR/handoff (TEAM.md §11).
- Structural validation is not runtime conformance; the first real contract test is an enrollment/heartbeat/lease cycle against the bridge (B's STATUS names that checkpoint).