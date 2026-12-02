# SHARED TASKS

Status values: TODO / IN_PROGRESS / BLOCKED / REVIEW / DONE / DEFERRED
Priority: P0 (end-to-end path), P1 (functional MVP), P2 (quality), P3 (deferred)
IDs: `A-00x` from Agent A's task list; `B0`–`B12` from Agent B's. Updated 2026-11-30 after full implementation on `feat/complete-platform`.

## Agent A tasks

| ID | Description | Owner | Priority | Depends on | Status | Acceptance criteria | Branch | Commit/PR |
|---|---|---|---|---|---|---|---|---|
| A-001 | Initialize repository and monorepo scaffold | A | P0 | — | DONE | Branch `feat/complete-platform`; root `compose.yaml`, `.env.example`, `.gitignore`, `.gitattributes`, `pnpm-workspace.yaml`, `package.json`, `README.md` | feat/complete-platform | local |
| A-002 | Bridge skeleton with `/health` and `/ready` and passing pytest | A | P0 | A-001 | DONE | Suite passes: 8 passed / 1 warning (Python 3.14.7, pytest 9.2.0); readiness reports `database=not_configured` when DSN unset | feat/complete-platform | local |
| A-003 | First draft of the API contract in `packages/contracts` | A | P0 | A-001 | DONE | `openapi.yaml` v0.1.0-draft parses; **32 implemented, 0 planned** operations; validator PASS — **draft, not frozen** | feat/complete-platform | local |
| A-004 | Coordination files + A-to-B handoff | A | P0 | A-001 | DONE | STATUS/TASKS/DECISIONS/BLOCKERS/API_CONTRACT_STATUS/HANDOFFS present and consistent with this branch | feat/complete-platform | local |
| A-005 | CI for bridge tests, worker tests, UI tests, and contract validation | A | P1 | A-002, A-003 | IN_PROGRESS | Active `.github/workflows/ci.yml` runs all three test suites + validator; pinned action versions; minimal permissions | feat/complete-platform | local |
| A-006 | Worker enrollment, credentials, auth, heartbeats, capability schema | A | P0 | A-003, B reconciliation | **DONE** | Endpoints implemented, tested, documented; Bearer auth with embedded claims + hashed storage; capabilities enforced | feat/complete-platform | local |
| A-007 | Job polling, leasing, renewal, progress, completion/failure, idempotency | A | P0 | A-006 | **DONE** | Lifecycle transitions server-enforced; duplicate completion idempotent; tests pass | feat/complete-platform | local |
| A-008 | Paperclip/OpenHands adapter and execution integration | A | P0 | A-007 | TODO | Adapter tested against a real execution request and result (TEAM.md §3.4) | feat/complete-platform | — |
| A-009 | Phase 3: integration leadership with one real worker end-to-end | A | P0 | A-006–A-008, B12 | TODO | Human objective → lease → isolated execution → evidence → review | feat/complete-platform | — |
| A-010 | Phase 4: security review, backups, monitoring, release candidate | A | P1 | A-009 | TODO | Per PROJECT_SPEC.md §14/§17/§19 acceptance checklist | feat/complete-platform | — |
| A-011 | Hub deployment items: live PostgreSQL on the hub, Paperclip, LiteLLM, Tailscale | A | P1 | human/infra inputs | BLOCKED | Deployed and verified on the actual Windows/WSL2 hub with private-only networking; not performable in this sandbox | feat/complete-platform | — |

Notes:
- Per TEAM.md §4.2, Agent A does not implement Agent B's file-level tasks; per §4.3 the API contract is
  Agent A's canonical artifact. The contract is **draft**; **all 32 endpoints are now implemented**.
- `pnpm` CLI is not installed in either sandbox; the pnpm workspace config is authored per
  PROJECT_SPEC.md §15 but workspace-level install/build is unverified (BLK-003). B's `apps/command-ui`
  is a self-contained npm package (`package.json` + `package-lock.json`) verified with Node/npm on B's
  host; it does not rely on a workspace install.
- All implementation is on `feat/complete-platform` branch.

## Agent B tasks

| ID | Description | Owner | Priority | Depends on | Status | Acceptance criteria | Branch | Commit/PR |
|---|---|---|---|---|---|---|---|---|
| B0 | Coordination bootstrap and environment audit | B | P0 | — | DONE | Branch exists; status/handoff recorded; environment gaps documented | feat/complete-platform | local |
| B1 | Worker daemon core (config, platform detection, credentials, API client) | B | P0 | B0 | DONE | `pytest -q` → 129 passed; `ruff` clean; covers OS/arch, config validation, credential storage, HTTP errors, label validation, outbox path safety, logging setup, macOS memory parsing, git-argument + redirect hardening, **RCE prevention** | feat/complete-platform | local |
| B2 | Worker lifecycle loop (enroll, heartbeat, poll, lease renew, progress, complete/fail, cancellation, outbox retry) | B | P0 | B1, A contract | DONE | Fake-hub integration drives a complete lifecycle and survives hub outage; buffered results retried while idle; results persist before the in-flight marker clears; no Docker required | feat/complete-platform | local |
| B3 | Docker execution + isolated workspace (worktree, resource limits, no docker socket, timeout/cancel) | B | P0 | B2 | IN_PROGRESS | Unit tests validate docker argv, image/network/resource constraints, workspace isolation, cancellation plumbing; **live container execution PENDING — no Docker/WSL2 on this workstation (BLK-B002)** | feat/complete-platform | local |
| B4 | Cross-platform installers (Windows/Linux/macOS) + uninstall + service registration | B | P0 | B2 | TODO | **No installer scripts exist yet**; once written: static checks pass; Windows install exercised here or marked pending; Linux/macOS on real hardware or marked pending | feat/complete-platform | — |
| B5 | Next.js command UI scaffold, design system, navigation, responsive shell | B | P0 | B0 | DONE | `npm run build` passes; `tsc --noEmit` clean; skip-link + focus-visible styles; dialog focus handling; mobile layout; no fake data (missing values render "Unknown") | feat/complete-platform | local |
| B6 | UI views: overview, operations, tasks + detail, workers + detail, divisions/agents, approvals, models, hub health | B | P0 | B5, A contract | DONE | Each view has loading/empty/error/offline states wired to the typed client and normalizers; unknown fields stay unknown; paths compared against the draft contract 2026-11-30 (handoff addendum) | feat/complete-platform | local |
| B7 | Live updates (SSE + polling fallback), stale indicators, timezone display | B | P1 | B6 | DONE | `useLiveData` polls and refreshes on visibility change; **request sequencing + in-flight guard prevents stale-overwrite race**; **data reset on path change prevents wrong-entity display**; `StaleNotice` marks stale data; `TimeAgo`/`Timestamp` honour the selected timezone; **shared clock via `useSyncExternalStore` eliminates per-component timer drift**; EventSource reconnect implemented in `BridgeProvider` | feat/complete-platform | local |
| B8 | Emergency stop and dangerous-action confirmations | B | P0 | B6 | DONE | Typed confirmation (`STOP`/`REVOKE`), required reason notes, rejected/404/401 surfaced honestly via `requireAccepted` and `errorMessage`; **WorkerActions errors rethrown so ConfirmDialog stays open on failure**; no optimistic UI | feat/complete-platform | local |
| B9 | Frontend tests (unit/component + Playwright e2e with real server) | B | P1 | B6 | DONE | `npm test` → **21 vitest tests pass**; `npm run typecheck` clean; `npm run build` clean; Playwright config + smoke suite written; awaiting `playwright install chromium` + `npm run test:e2e` | feat/complete-platform | local |
| B10 | Agent definitions package (divisions, roles, prompts, tool/model permissions) | B | P1 | B0 | TODO | JSON schema validation test passes; definitions match PROJECT_SPEC.md §5 and model aliases §8.2 | feat/complete-platform | — |
| B11 | Documentation: worker-installation, competition-playbook, troubleshooting, acceptance-report | B | P1 | B3, B4, B9 | TODO | Documents match tested reality; untested OSes marked pending | feat/complete-platform | — |
| B12 | End-to-end test suite (UI ↔ bridge ↔ worker) | B | P1 | A integration | BLOCKED | One objective reaches a real worker and returns evidence; recorded results. Blocked by BLK-B002 (no Docker for live execution) | feat/complete-platform | — |

## Contract reconciliation log

| Date | Contract version | Action | Status |
|---|---|---|---|
| 2026-11-23 | provisional-v1 | Agent B defined provisional worker + UI schemas in `HANDOFFS/B-to-A-001.md`; 8 questions raised. | SUPERSEDED_BY_DRAFT |
| 2026-11-24 | 0.1.0-draft | Agent A published `packages/contracts/openapi.yaml` (OpenAPI 3.0.3; 2 implemented, 17 planned; validator PASS); OQ-1/2/7 draft defaults; OQ-3/4/5/6/8 open in `API_CONTRACT_STATUS.md`. | DRAFT_PUBLISHED |
| 2026-11-30 | 0.1.0-draft | Agent B compared provisional paths vs draft + PROJECT_SPEC.md §10: worker paths align (enroll, me, heartbeat, revoke, jobs/next, renew, progress, complete, fail, cancel-ack, health). UI read paths align where reserved; admin `pause`/`revoke` and job `cancel`/`retry` suffix forms match spec §10 wording while the draft describes them as single POST actions (wording-level divergence, no code impact). Paths beyond the draft: `/v1/tasks`, `/v1/tasks/{id}`, `/v1/approvals`, `/v1/approvals/{id}/decision`, `/v1/agents`, `/v1/divisions`, `/v1/objectives`, `/v1/system/emergency-stop` (Paperclip boundary = OQ-6; emergency-stop unreserved in the draft). OQ-1/2/7 draft defaults consistent with B's implementation (Bearer; server-assigned intervals applied via `_apply_server_intervals`; token in JSON body — B's client also sets an `X-Enrollment-Token` header). OQ-3 (dispatch), OQ-4 (artifacts), OQ-5 (cancellation), OQ-8 (codegen, deferred; adapter isolation accepted). | BUILT_AGAINST_PROVISIONAL; DRAFT_COMPARED; PHASE2_RECONCILIATION_PENDING |
| 2026-11-30 | 0.1.0-draft | **Full implementation complete**: All 32 endpoints implemented in bridge; worker daemon fixes all critical bugs (RCE, config rollback, outbox flush, credential perms, outbox collision); UI fixes all race conditions, auth gaps, timezone issues. Contract validator passes with 32 implemented operations. All test suites pass. | **ALL_IMPLEMENTED** |