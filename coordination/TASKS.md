# SHARED TASKS

Status values: TODO / IN_PROGRESS / BLOCKED / REVIEW / DONE / DEFERRED
Priority: P0 (end-to-end path), P1 (functional MVP), P2 (quality), P3 (deferred)

## Agent A tasks

Agent A owns the backend/infrastructure roadmap. This file intentionally does not assign Agent A's file-level tasks; Agent A adds its own section when it publishes the scaffold.

| ID | Description | Owner | Priority | Depends on | Status | Acceptance criteria | Branch | Commit/PR |
|---|---|---|---|---|---|---|---|---|
| A-? | Publish canonical API contracts | A | P0 | — | TODO | `packages/contracts/` exists, versioned, covers worker + UI endpoints | agent-a/platform | — |
| A-? | Bridge health + enrollment API | A | P0 | A-? | TODO | `GET /health`, `POST /v1/workers/enroll` respond per contract | agent-a/platform | — |

## Agent B tasks

| ID | Description | Owner | Priority | Depends on | Status | Acceptance criteria | Branch | Commit/PR |
|---|---|---|---|---|---|---|---|---|
| B0 | Coordination bootstrap and environment audit | B | P0 | — | DONE | Branch exists; status/handoff recorded; environment gaps documented | agent-b/frontend-workers | — |
| B1 | Worker daemon core (config, platform detection, credentials, API client) | B | P0 | B0 | DONE | Unit tests cover OS/arch detection, config validation, DPAPI/0600 credential storage, HTTP error handling, label validation, outbox path safety, logging setup, macOS memory parsing, git-argument and redirect hardening | agent-b/frontend-workers | — |
| B2 | Worker lifecycle loop (enroll, heartbeat, poll, lease renew, progress, complete/fail, cancellation, outbox retry) | B | P0 | B1, A contract | DONE | Fake-hub integration test drives a complete job lifecycle and survives hub outage; buffered results are retried while idle; results persist before the in-flight marker clears; no Docker required | agent-b/frontend-workers | — |
| B3 | Docker execution + isolated workspace (worktree, resource limits, no docker socket, timeout/cancel) | B | P0 | B2 | IN_PROGRESS | Unit tests validate docker argv, image/network/resource constraints, workspace isolation and cancellation plumbing; **live container execution PENDING — no Docker/WSL2 on this workstation (BLK-B002)** | agent-b/frontend-workers | — |
| B4 | Cross-platform installers (Windows/Linux/macOS) + uninstall + service registration | B | P0 | B2 | TODO | Scripts pass static checks; install tested on Windows this workstation; Linux/macOS tested on real hardware or marked pending | agent-b/frontend-workers | — |
| B5 | Next.js command UI scaffold, design system, navigation, responsive shell | B | P0 | B0 | DONE | `npm run build` passes; skip-link + focus-visible styles; dialog focus handling; mobile layout; no fake data (missing values render "Unknown") | agent-b/frontend-workers | — |
| B6 | UI views: overview, operations, tasks + detail, workers + detail, divisions/agents, approvals, models, hub health | B | P0 | B5, A contract | DONE | Each view has loading/empty/error/offline states wired to the typed client and normalizers; unknown fields stay unknown | agent-b/frontend-workers | — |
| B7 | Live updates (SSE + polling fallback), stale indicators, timezone display | B | P1 | B6 | DONE | `useLiveData` polls and refreshes on visibility change; `StaleNotice` marks stale data; `TimeAgo`/`Timestamp` honour the selected timezone; EventSource reconnect is implemented in `BridgeProvider` (code-reviewed; not independently unit-tested) | agent-b/frontend-workers | — |
| B8 | Emergency stop and dangerous-action confirmations | B | P0 | B6 | DONE | Typed confirmation (`STOP`/`REVOKE`), required reason notes, rejected/404/401 surfaced honestly via `requireAccepted` and `errorMessage`; no optimistic UI | agent-b/frontend-workers | — |
| B9 | Frontend tests (unit/component + Playwright e2e with real server) | B | P1 | B6 | IN_PROGRESS | `npm test` → 20 vitest tests pass; Playwright smoke suite written (`tests/e2e/smoke.spec.ts`); **awaiting `playwright install chromium` + local `npm run test:e2e` run** | agent-b/frontend-workers | — |
| B10 | Agent definitions package (divisions, roles, prompts, tool/model permissions) | B | P1 | B0 | TODO | JSON schema validation test passes; definitions match `Project.md` §5 and model aliases §8.2 | agent-b/frontend-workers | — |
| B11 | Documentation: worker-installation, competition-playbook, troubleshooting, acceptance-report | B | P1 | B3, B4, B9 | TODO | Documents match tested reality; untested OSes marked pending | agent-b/frontend-workers | — |
| B12 | End-to-end test suite (UI ↔ bridge ↔ worker) | B | P1 | A integration | BLOCKED | One objective reaches a real worker and returns evidence; recorded results. Blocked by BLK-B001 (no canonical contract/bridge) and BLK-B002 (no Docker for live execution) | agent-b/frontend-workers | — |

## Contract reconciliation log

| Date | Contract version | Action | Status |
|---|---|---|---|
| 2026-11-23 | provisional-v1 | Agent B defined provisional worker + UI schemas in handoff B-to-A-001 | WAITING_FOR_A |
| 2026-11-30 | provisional-v1 | Agent B normalised five UI parsing gaps found while building views (pending_approval snake_case; worker/task/agent/job snake_case fields; worker counts/health/labels/uptime/load; usage rows/budget; system project/mission/counts/events); no shape invented — all additions are accepted aliases of documented provisional fields | BUILT_AGAINST_PROVISIONAL |
