# API CONTRACT STATUS

Canonical contract location: `packages/contracts/openapi.yaml`
Owner: Agent A (Chief Architect/Platform Engineer); secondary consumer/reviewer:
Agent B (TEAM.md §4.3).
Version: **0.1.0-draft** (drafted 2026-11-24). Status: **DRAFT — not frozen.**
Structural validation: `python3 scripts/validate_contracts.py` → **PASS**
(2 implemented, 17 planned operations; OpenAPI 3.0.3).

Runtime evidence for the implemented operations: `services/bridge` `/health` +
`/ready` pass pytest (8 passed, 1 warning) and were probed live in the compose
stack (see `coordination/STATUS.md`). Validation is structural; it does not prove
runtime conformance.

## Endpoint status (PROJECT_SPEC §10)

| Group | Endpoints | Status |
|---|---|---|
| Health (§10.1) | `GET /health`, `GET /ready` | **IMPLEMENTED + TESTED**. `/ready` probes a configured PostgreSQL DSN when `SUPNUM_DATABASE_URL` is set; reports `database=not_configured` while unset. |
| System (§10.1) | `/v1/system`, `/v1/system/events`, `/v1/system/hub` | PLANNED (reserved; real-time mechanism is a Phase 2 agreement per TEAM.md §7.2). |
| Worker enrollment (§10.2) | `POST /v1/workers/enroll`, `GET /v1/workers/me`, `POST /v1/workers/heartbeat`, `POST /v1/workers/revoke` | PLANNED. |
| Worker jobs (§10.3) | `GET /v1/workers/jobs/next`, `.../{job_id}/renew|progress|complete|fail|cancel-ack` | PLANNED. |
| Worker admin (§10.4) | `/v1/admin/workers`, `.../{worker_id}`, `.../revoke`, `.../pause` | PLANNED; admin permission scheme TBD (draft placeholder only). |
| Job admin (§10.5) | `/v1/jobs`, `/v1/jobs/{job_id}`, `.../cancel`, `.../retry` | PLANNED. |
| Models (§10.6) | `/v1/models`, `/v1/usage`, `/v1/budgets` | PLANNED; shaped with LiteLLM rather than duplicating it (OQ-6). |

`planned` means reserved by the draft, not implemented. Only `/health` and
`/ready` exist in the runtime today (`services/bridge/app`).

## Open questions (raised by B's handoff `B-to-A-001.md`, 2026-11-23)

| ID | Question | Status / draft direction | Blocks |
|---|---|---|---|
| OQ-1 | Worker auth: Bearer credential vs mTLS/HMAC signing? | Draft default: Bearer worker credential; confirm in Phase 2. | Phase 2 auth implementation |
| OQ-2 | Intervals server-assigned or daemon-configured? | Draft default: server-assigned, aligned with PROJECT_SPEC §6.6 defaults (20 s heartbeat / 5 s poll / 90 s lease). | Enrollment/heartbeat |
| OQ-3 | Job dispatch: inline `execution` spec, or worker-owned OpenHands invocation from objective/role? | **OPEN.** A's preliminary lean (not locked): bridge issues execution intent/constraints (mode, image, tools, limits, network), worker manages its local isolated runtime; needs the Phase 2 OpenHands-adapter design (TEAM.md §7.4). | Job lease implementation |
| OQ-4 | Artifact transport: inline base64 in `complete`, upload endpoint, or presigned? | **OPEN.** Draft principle: bulk artifacts do not ride poll/complete payloads; endpoint/schema design in Phase 2. | Completion/result schema |
| OQ-5 | Cancellation: heartbeat `cancel_job_ids`, separate endpoint, or both? | **OPEN.** Exactly-once delivery and worker ack assumed; storage/outbox Phase 2. | Cancellation |
| OQ-6 | Task/approval/agent reads: bridge proxy, direct Paperclip API, or identifiers only? | **OPEN.** Constraint: do not duplicate Paperclip endpoints unnecessarily (PROJECT_SPEC §10); UI uses supported APIs; authenticated-console link is an acceptable fallback (§3.2). | UI data layer |
| OQ-7 | Enrollment token transport: body field or `X-Enrollment-Token` header? | Draft default: JSON body field `enrollment_token` (matches B's provisional shape; cheap to change while draft). | Enrollment implementation |
| OQ-8 | JSON Schema / generated Pydantic / TypeScript types? | Deferred. No generator is implemented; do not block on codegen. B's adapter isolation keeps this non-blocking. | Tooling |

## Consumer guidance for Agent B

- Treat only `implemented` operations as callable against the real bridge; `planned` is reserved, not available.
- Reconcile `workers/daemon/supnum_worker/protocol.py` + `api_client.py` and the UI API client against this draft in Phase 2; B's adapter isolation (D-B001) keeps that a contained change.
- OQ-1/2/7 draft defaults are proposals for B to react to, not frozen decisions; challenge them in the PR/handoff (TEAM.md §11).
- Structural validation is not runtime conformance; the first real contract test is an enrollment/heartbeat/lease cycle against the bridge (B's STATUS names that checkpoint).
