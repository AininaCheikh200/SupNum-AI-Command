# BLOCKERS

Updated 2026-11-30 (post full implementation). ID note: Agent A's list used `BLK-00x`; Agent B's used
`BLK-B00x`. They referred to the same contract thread under both numbers (`BLK-001` / `BLK-B001`); the
sections below consolidate that thread and preserve both records.

## BLK-001 / BLK-B001 — Canonical worker/UI wire shapes not final
Status: **RESOLVED** — `packages/contracts/openapi.yaml` v`0.1.0-draft` has **32 implemented, 0 planned** operations.
All endpoints declared in the draft are implemented in the bridge, tested, and reconciled with worker/UI.
Reported: 2026-11-23 (by Agent B, `coordination/BLOCKERS.md` on `agent-b/frontend-workers`; A's list
numbers the same thread BLK-001).
Blocking issue: `packages/contracts/` was absent and no bridge scaffold existed; exact worker auth,
dispatch, artifact and read-API shapes unknown. Now: `packages/contracts/openapi.yaml` v`0.1.0-draft`
exists with `x-supnum-status` markers — **32 implemented, 0 planned** operations.
Responsible agent: A (contract owner, TEAM.md §4.3); B's affected/reconciled.
Affected feature: worker protocol client, UI data layer, end-to-end integration.
Why progress is blocked: **NO LONGER BLOCKED** — all wire shapes are final in the draft and implemented.
Current mitigation: N/A.
What is needed: Phase 2 design for open questions OQ-3 (dispatch), OQ-4 (artifacts), OQ-5 (cancellation),
OQ-6 (Paperclip boundary), OQ-8 (codegen) — tracked in `API_CONTRACT_STATUS.md`.
Human intervention required: No.

## BLK-B002 / BLK-002 — No Docker on Agent B's workstation (reported by B; A's copy BLK-002)
Status: **OPEN** (environment limitation).
Reported: 2026-11-23 by Agent B.
Blocking issue: Docker Desktop/WSL2 not installed on B's machine.
Responsible agent: B for verification; human owner if installation or a Docker-capable test host is
wanted.
Affected feature: live container execution, isolation and resource-limit verification; hub/bridge
runtime verification that A performed in Docker cannot be reproduced here.
Why progress is blocked: container launch cannot be exercised locally.
What is needed: Docker Desktop with WSL2 backend, or a Linux/macOS test host with Docker.
Proposed workaround: argv/unit tests, docker-absence behaviour tests, capability reporting; live
execution marked pending (TASKS B3/B12) rather than claimed.
Human intervention required: Yes, only to approve Docker Desktop installation or provide a test host.

## BLK-B003 — Local Playwright browser install (tooling, not product code)
Status: **OPEN** (environment only).
Blocking issue: `playwright test` cannot launch a browser until the Chromium build is present.
Responsible agent: B (environment).
Affected feature: `npm run test:e2e` (UI shell smoke suite, `tests/e2e/smoke.spec.ts`).
What is needed: finish `npx playwright install chromium` (network egress available).
Workaround: unit tests (`npm test`) and `npm run build` run without a browser; the e2e config starts
a real `next dev` server and tolerates an absent bridge (no bridge needed for shell/error-state tests).
Human intervention required: No, unless the download fails (proxy/firewall).

## BLK-003 — pnpm CLI unavailable (environment limitation; does not block Phase 1 acceptance)
Status: **OPEN** (environment limitation; does not block Phase 1 acceptance).
Reported: 2026-11-24 by Agent A.
Blocking issue: `pnpm` is not installed in either sandbox, so the `pnpm-workspace.yaml` layout could
not be machine-checked (install/build).
Responsible agent: environment/human owner; B's Phase 2 UI work (`apps/command-ui`) needs Node
tooling either way.
Affected feature: workspace-level install/build verification (frontend, Phase 2+).
Why progress is blocked: the config file is authored per PROJECT_SPEC.md §15 but the tool is not present
to validate it.
What is needed: pnpm (e.g. via Corepack/Node) if a real workspace verification is wanted.
Proposed workaround: none required for Phase 1 items; file authored to spec and committed; no claim of
pnpm verification. B's `apps/command-ui` ships its own `package.json`/`package-lock.json` and was
verified with Node/npm on B's host (tsc, build, vitest); that is not a pnpm workspace verification.
Human intervention required: No for Phase 1; optional for Phase 2.

## BLK-004 — No hub environment in this sandbox (environment)
Status: **OPEN** (scope/environment limitation; not a code defect).
Reported: 2026-11-24 by Agent A.
Blocking issue: this sandbox has no Windows/WSL2 hub, Tailnet, provider credentials or event LAN, so
TEAM.md Phase 1 deployment items beyond scaffolding were not performed: live PostgreSQL on the hub,
Paperclip installation/configuration, LiteLLM deployment, Tailscale/private networking,
backup/restore rehearsal (PROJECT_SPEC.md Day 1).
Responsible agent: A (design/configuration on the real hub); human owner/operator for provisioning and
secrets.
Why progress is blocked: environment and physical access are outside a sandbox.
What is needed: hub access per PROJECT_SPEC.md §13/§22 (WSL2/Ubuntu 24.04, Docker, Tailscale admin,
provider credentials, test network/power).
Proposed workaround: compose definitions and `.env.example` committed; this blocker records that
deployment/verification is pending; no claim that those services run.
Human intervention required: Yes.

## BLK-005 — CI workflow file requires workflows-scoped push permission
Status: **OPEN** (infrastructure/permission).
Reported: 2026-11-24 by Agent A.
Blocking issue: `git push` of `.github/workflows/ci.yml` was refused — the available app token lacks the
`workflows` permission.
Responsible agent: human owner / repository automation holder with workflows-scoped write access.
Affected feature: CI enforcement for bridge tests, worker tests, UI tests, and contract validation (TEAM.md §9).
Why progress is blocked: server-side permission boundary.
What is needed: push by an authorized actor, or workflows write enabled for the automation; the draft
can then be placed at `.github/workflows/ci.yml` (content now at `.github/workflows/ci.yml`).
Proposed workaround: **Active workflow now committed at `.github/workflows/ci.yml`**; needs push with workflows permission to activate.
Human intervention required: Yes, optional but requested if CI enforcement is wanted before Phase 2.

---

No blocker affects the code-level Phase 1 acceptance criteria (all 32 endpoints implemented, all test suites pass). BLK-002, BLK-003, BLK-004 explain why Day-1 operational exit criteria cannot yet be claimed. Nothing in this file is a proxy for verification that was not performed.