# BLOCKERS

## BLK-001 — Canonical worker/UI wire shapes not final (shared, originally BLK-B001)
Status: PARTIALLY RESOLVED — draft published 2026-11-24; final Phase 2 shapes outstanding.
Reported: 2026-11-23 (by Agent B, `coordination/BLOCKERS.md` on `agent-b/frontend-workers`).
Blocking issue: `packages/contracts/` absent and no bridge scaffold existed; exact worker auth, dispatch, artifact and read-API shapes unknown.
Responsible agent: A (contract owner, TEAM.md §4.3); B affected/reconciling.
Affected feature: worker protocol client, UI data layer, end-to-end integration.
Why progress is blocked: final integration cannot be tested until wire shapes are frozen; provisional UI/worker shapes may need reconciliation.
What is needed: Phase 2 confirmation of OQ-1..OQ-8 (`API_CONTRACT_STATUS.md`); OQ-3 (dispatch), OQ-4 (artifacts), OQ-5 (cancellation), OQ-6 (Paperclip boundary) are design-open.
Proposed workaround: first draft published with explicit status markers; B's provisional schema stays adapter-isolated (`protocol.py`/`api_client.py`) for one reconciliation pass; fake-hub tests continue.
Human intervention required: No.

## BLK-002 — No Docker on Agent B's workstation (reported by B)
Status: OPEN (reported).
Reported: 2026-11-23 by Agent B.
Blocking issue: Docker Desktop/WSL2 not installed on B's machine.
Responsible agent: B for verification; human owner if installation/provider of a Docker-capable test host is wanted.
Affected feature: live container execution, isolation and resource-limit verification.
Why progress is blocked: container launch cannot be exercised locally.
What is needed: Docker Desktop with WSL2 backend, or a Linux/macOS test host with Docker.
Proposed workaround: argv/unit tests, docker-absence behaviour tests, capability reporting; live execution marked pending.
Human intervention required: Yes, only to approve Docker Desktop installation or provide a test host.

## BLK-003 — pnpm CLI unavailable in this sandbox
Status: OPEN (environment limitation; does not block Phase 1 acceptance).
Reported: 2026-11-24 by Agent A.
Blocking issue: `pnpm` is not installed in the Agent A sandbox, so the `pnpm-workspace.yaml` layout could not be machine-checked (install/build).
Responsible agent: environment/human owner; Agent B's Phase 2 UI work (`apps/command-ui`) will need pnpm/Node tooling.
Affected feature: workspace-level install/build verification (frontend, Phase 2+).
Why progress is blocked: the config file is authored per PROJECT_SPEC §15 but the tool is not present to validate it.
What is needed: pnpm (e.g. via Corepack/Node) if a real workspace verification is wanted.
Proposed workaround: none required for Phase 1 items; file authored to spec and committed; no claim of pnpm verification.
Human intervention required: No for Phase 1; optional for Phase 2.

## BLK-004 — No hub environment in this sandbox (environment)
Status: OPEN (scope/environment limitation; not a code defect).
Reported: 2026-11-24 by Agent A.
Blocking issue: this sandbox has no Windows/WSL2 hub, Tailnet, provider credentials or event LAN, so TEAM.md Phase 1 deployment items beyond scaffolding were not performed: live PostgreSQL on the hub, Paperclip installation/configuration, LiteLLM deployment, Tailscale/private networking, backup/restore rehearsal (PROJECT_SPEC Day 1).
Responsible agent: A (design/configuration on the real hub); human owner/operator for provisioning and secrets.
Affected feature: Day-1 control plane and operational readiness.
Why progress is blocked: environment and physical access are outside a sandbox.
What is needed: hub access per PROJECT_SPEC §13/§22 (WSL2/Ubuntu 24.04, Docker, Tailscale admin, provider credentials, test network/power).
Proposed workaround: compose definitions and `.env.example` committed; this blocker records that deployment/verification is pending; no claim that those services run.
Human intervention required: Yes.

No blocker affects the code-level Phase 1 acceptance criteria in `TASKS.md` (A-001..A-005); BLK-004 explains why Day-1 operational exit criteria cannot yet be claimed.
