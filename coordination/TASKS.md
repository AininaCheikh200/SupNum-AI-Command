# SHARED TASKS

Status values: TODO / IN_PROGRESS / BLOCKED / REVIEW / DONE / DEFERRED
Priority: P0 (end-to-end path), P1 (functional MVP), P2 (quality), P3 (deferred)

## Agent A tasks

A-001 | Initialize repository and monorepo scaffold | A | P0 | — | DONE | Branch `agent-a/platform`; root `compose.yaml`, `.env.example`, `.gitignore`, `.gitattributes`, `pnpm-workspace.yaml`, `package.json`, `README.md` | agent-a/platform | `a9aa741`
A-002 | Bridge skeleton with `/health` and `/ready` and passing pytest | A | P0 | A-001 | DONE | Suite passes: 8 passed / 1 warning (Python 3.14.4, pytest 9.2.0); readiness reports `database=not_configured` when DSN unset | agent-a/platform | `a9f7b22`
A-003 | First draft of the API contract in `packages/contracts` | A | P0 | A-001 | DONE | `openapi.yaml` v0.1.0-draft parses; 2 implemented + 17 planned operations; validator PASS | agent-a/platform | `097a2e7`
A-004 | Coordination files + A-to-B handoff | A | P0 | A-001 | DONE | STATUS/TASKS/DECISIONS/BLOCKERS/API_CONTRACT_STATUS/HANDOFFS present and consistent with this branch | agent-a/platform | coordination commit (this branch)
A-005 | CI for bridge tests and contract validation | A | P1 | A-002, A-003 | BLOCKED | Workflow drafted and preserved at `scripts/ci-workflow-draft.yml`; active `.github/workflows/` placement needs a workflows-scoped push (see `BLOCKERS.md` BLK-005); first real run also pending (not executable in this sandbox) | agent-a/platform | `6554c8b` + draft move commit
A-006 | Phase 2: worker enrollment, credentials, auth, heartbeats, capability schema | A | P0 | A-003, B reconciliation | TODO | Endpoints implemented, tested, documented; auth mechanism confirmed (not draft) | agent-a/platform | —
A-007 | Phase 2: job polling, leasing, renewal, progress, completion/failure, idempotency | A | P0 | A-006 | TODO | Life-cycle transitions server-enforced; duplicate completion idempotent; tests pass | agent-a/platform | —
A-008 | Phase 2: Paperclip/OpenHands adapter and execution integration | A | P0 | A-007 | TODO | Adapter tested against a real execution request and result (TEAM.md §3.4) | agent-a/platform | —
A-009 | Phase 3: integration leadership with one real worker end-to-end | A | P0 | A-006–A-008, B12 | TODO | Human objective → lease → isolated execution → evidence → review | agent-a/platform | —
A-010 | Phase 4: security review, backups, monitoring, release candidate | A | P1 | A-009 | TODO | Per PROJECT_SPEC §14/§17/§19 acceptance checklist | agent-a/platform | —
A-011 | Hub deployment items: live PostgreSQL on the hub, Paperclip, LiteLLM, Tailscale | A | P1 | human/infra inputs | BLOCKED | Deployed and verified on the actual Windows/WSL2 hub with private-only networking; not performable in this sandbox | agent-a/platform | —

Notes:
- Per TEAM.md §4.2, Agent A does not implement Agent B's file-level tasks; per §4.3 the API contract is Agent A's canonical artifact.
- `pnpm` CLI is not installed in this sandbox; the workspace config is authored per PROJECT_SPEC §15 but install/build is unverified (see `BLOCKERS.md` BLK-003).
- Exact short hashes: `a9aa741` (platform), `a9f7b22` (bridge), `097a2e7` (contracts + validator), `6554c8b` (ci); coordination commit(s) follow.

## Agent B tasks (as reported by B; not independently verified by A)

Source: B's `coordination/TASKS.md` on `agent-b/frontend-workers` (`091f0a8`), reproduced for shared visibility.

B0 | Coordination bootstrap and environment audit | B | P0 | — | DONE (reported) | Branch, status/handoff recorded; environment gaps documented | agent-b/frontend-workers | 091f0a8
B1 | Worker daemon core | B | P0 | B0 | DONE (reported) | Unit tests: OS/arch, config, credential store, HTTP errors | agent-b/frontend-workers | 091f0a8
B2 | Worker lifecycle loop | B | P0 | B1, A contract | DONE (reported) | Fake-hub full lifecycle + outage buffering; no Docker required | agent-b/frontend-workers | 091f0a8
B3 | Docker execution + isolated workspace | B | P0 | B2 | IN_PROGRESS (reported) | Docker argv/workspace tests; live execution pending Docker-capable host | agent-b/frontend-workers | 091f0a8
B4 | Cross-platform installers + service registration | B | P0 | B2 | TODO (reported) | Scripts static-checked; per-OS install verified or marked pending | agent-b/frontend-workers | —
B5 | Next.js UI scaffold + design system | B | P0 | B0 | TODO (reported) | Build passes; no fake data | agent-b/frontend-workers | —
B6 | UI views + typed API client | B | P0 | B5, A contract | TODO (reported) | Load/empty/error/offline states; reconciled with canonical contract | agent-b/frontend-workers | —
B7 | Live updates, stale indicators | B | P1 | B6 | TODO (reported) | Honest connection state; reconnect tested | agent-b/frontend-workers | —
B8 | Emergency stop + dangerous-action confirmation | B | P0 | B6 | TODO (reported) | Confirmation required; failures surfaced | agent-b/frontend-workers | —
B9 | Frontend tests (unit/component + Playwright) | B | P1 | B6 | TODO (reported) | Suites pass | agent-b/frontend-workers | —
B10 | Agent definitions package | B | P1 | B0 | TODO (reported) | Schema validation passes | agent-b/frontend-workers | —
B11 | Worker/user documentation | B | P1 | B3, B4, B9 | TODO (reported) | Matches tested reality | agent-b/frontend-workers | —
B12 | End-to-end suite (UI ↔ bridge ↔ worker) | B | P1 | A integration | TODO (reported) | Real objective → real worker → evidence recorded | agent-b/frontend-workers | —

## Contract reconciliation log

| Date | Contract version | Action | Status |
|---|---|---|---|
| 2026-11-24 | 0.1.0-draft | A published first draft (`packages/contracts/openapi.yaml`) in reply to B's provisional schema; OQ-1/2/7 draft defaults, OQ-3/4/5/6/8 open | A DRAFT PUBLISHED — B reconciliation pending |
