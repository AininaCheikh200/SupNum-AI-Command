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
| B1 | Worker daemon core (config, platform detection, credentials, API client) | B | P0 | B0 | DONE | Unit tests cover OS/arch detection, config validation, DPAPI/0600 credential storage, HTTP error handling | agent-b/frontend-workers | — |
| B2 | Worker lifecycle loop (enroll, heartbeat, poll, lease renew, progress, complete/fail, cancellation, outbox retry) | B | P0 | B1, A contract | DONE | Fake-hub integration test drives a complete job lifecycle and survives hub outage; no Docker required | agent-b/frontend-workers | — |
| B3 | Docker execution + isolated workspace (worktree, resource limits, no docker socket, timeout/cancel) | B | P0 | B2 | IN_PROGRESS | Unit tests validate docker argv and workspace isolation; live execution verified where Docker exists | agent-b/frontend-workers | — |
| B4 | Cross-platform installers (Windows/Linux/macOS) + uninstall + service registration | B | P0 | B2 | TODO | Scripts pass static checks; install tested on Windows this workstation; Linux/macOS tested on real hardware or marked pending | agent-b/frontend-workers | — |
| B5 | Next.js command UI scaffold, design system, navigation, responsive shell | B | P0 | B0 | TODO | `pnpm/npm run build` passes; keyboard nav; mobile layout; no fake data | agent-b/frontend-workers | — |
| B6 | UI views: overview, operations, tasks + detail, workers + detail, divisions/agents, approvals, models | B | P0 | B5, A contract | TODO | Each view has loading/empty/error/offline states; wired to typed API client | agent-b/frontend-workers | — |
| B7 | Live updates (SSE + polling fallback), stale indicators, timezone display | B | P1 | B6 | TODO | Connection state is honest; stale data is visually distinct; event source reconnect tested | agent-b/frontend-workers | — |
| B8 | Emergency stop and dangerous-action confirmations | B | P0 | B6 | TODO | Confirmation required; failure is surfaced (never faked); permission errors displayed | agent-b/frontend-workers | — |
| B9 | Frontend tests (unit/component + Playwright e2e with intercepted API) | B | P1 | B6 | TODO | `npm test` and Playwright suite pass in CI/locally | agent-b/frontend-workers | — |
| B10 | Agent definitions package (divisions, roles, prompts, tool/model permissions) | B | P1 | B0 | TODO | JSON schema validation test passes; definitions match `Project.md` §5 and model aliases §8.2 | agent-b/frontend-workers | — |
| B11 | Documentation: worker-installation, competition-playbook, troubleshooting, acceptance-report | B | P1 | B3, B4, B9 | TODO | Documents match tested reality; untested OSes marked pending | agent-b/frontend-workers | — |
| B12 | End-to-end test suite (UI ↔ bridge ↔ worker) | B | P1 | A integration | TODO | One objective reaches a real worker and returns evidence; recorded results | agent-b/frontend-workers | — |

## Contract reconciliation log

| Date | Contract version | Action | Status |
|---|---|---|---|
| 2026-11-23 | provisional-v1 | Agent B defined provisional worker + UI schemas in handoff B-to-A-001 | WAITING_FOR_A |
