# BLOCKERS

## BLK-B001 — Canonical API contract not published
Status: OPEN (mitigated)
Reported: 2026-11-23
Blocking issue: `packages/contracts/` is absent; no bridge scaffold exists. Exact worker auth,
dispatch, artifact and read-API shapes are unknown.
Responsible agent: A
Affected feature: worker protocol client, UI data layer, end-to-end integration.
Why progress is blocked: final integration cannot be tested; wire shapes may need reconciliation.
What is needed: canonical contract or explicit approval of the provisional schema in
`coordination/HANDOFFS/B-to-A-001.md`.
Proposed workaround: build against provisional schema confined to adapter modules; test with a
fake hub; reconcile when the contract lands.
Human intervention required: No.

## BLK-B002 — No Docker on the Agent B workstation
Status: OPEN
Reported: 2026-11-23
Blocking issue: Docker Desktop / WSL2 is not installed on this machine.
Responsible agent: B (environment) / human owner if installation is desired.
Affected feature: live container execution verification.
Why progress is blocked: container launch, isolation and resource-limit tests cannot run locally.
What is needed: Docker Desktop with WSL2 backend, or a Linux/macOS test machine.
Proposed workaround: thorough argv/unit tests, docker-absence behaviour tests, capability detection
verified; live execution marked PENDING until a Docker-capable host is available.
Human intervention required: Yes, only to approve installing Docker Desktop or provide a test host.
