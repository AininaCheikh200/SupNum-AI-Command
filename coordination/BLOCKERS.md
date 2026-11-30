# BLOCKERS

## BLK-B001 — Canonical API contract not published
Status: OPEN (mitigated)
Reported: 2026-11-23
Blocking issue: `packages/contracts/` is absent; no bridge scaffold exists. Exact worker auth,
dispatch, artifact and read-API shapes are unknown.
Responsible agent: A
Affected feature: worker protocol client, UI data layer, end-to-end integration.
Why progress is blocked: final integration cannot be tested against a real hub; wire shapes may
need reconciliation.
What is needed: canonical contract or explicit approval of the provisional schema in
`coordination/HANDOFFS/B-to-A-001.md`.
Proposed workaround: build against provisional schema confined to adapter modules
(`workers/daemon/supnum_worker/protocol.py`, `api_client.py` and `apps/command-ui/lib/api/`);
test with a fake hub; reconcile when the contract lands.
Human intervention required: No.

## BLK-B002 — No Docker on the Agent B workstation
Status: OPEN
Reported: 2026-11-23
Blocking issue: Docker Desktop / WSL2 is not installed on this machine.
Responsible agent: B (environment) / human owner if installation is desired.
Affected feature: live container execution verification.
Why progress is blocked: container launch, isolation and resource-limit behaviour cannot be
exercised against a real Docker daemon here.
What is needed: Docker Desktop with a WSL2 backend, or a Linux/macOS test machine.
Proposed workaround: docker argv construction, image/network/resource validation, workspace
isolation, cancellation plumbing and capability detection are unit/argv tested; live execution
is marked PENDING in TASKS.md (B3) rather than claimed.
Human intervention required: Yes, only to approve installing Docker Desktop or provide a test host.

## BLK-B003 — Local Playwright browser not yet installed (tooling, not product code)
Status: IN_PROGRESS (environment only)
Reported: 2026-11-30
Blocking issue: the Playwright test runner is installed but its Chromium build still needs to be
downloaded on this workstation.
Responsible agent: B (environment).
Affected feature: `npm run test:e2e` (UI shell smoke suite, `tests/e2e/smoke.spec.ts`).
Why progress is blocked: `playwright test` cannot launch a browser until the build is present.
What is needed: `npx playwright install chromium` (network egress available; ~200 MB).
Proposed workaround: unit tests (`npm test`) and `npm run build` run without a browser; the e2e
config starts a real `next dev` server and tolerates an absent bridge.
Human intervention required: No, unless the download fails (proxy/firewall).
