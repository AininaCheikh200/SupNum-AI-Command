# DECISIONS

Updated 2026-11-30 after the merge/reconciliation (A's `D-A00x` and B's `D-B00x` preserved; D-B001
amended to reflect that the canonical draft now exists and was compared).

## D-B001 — Proceed with a provisional, adapter-isolated contract
Date: 2026-11-23 (amended 2026-11-30)
Decision: Agent B implements the worker client and UI API layer against a documented provisional
schema (handoff B-to-A-001) rather than idling, with all wire shapes confined to adapter modules.
Reason: TEAM.md §4.3 requires Agent B not to idle while the contract is unavailable and forbids
inventing incompatible structures silently.
Alternatives considered: (a) wait for Agent A — rejected, wastes parallel capacity;
(b) scatter ad-hoc request shapes through the UI — rejected, unmaintainable and hard to reconcile.
Impact (amended): Agent A published `packages/contracts/openapi.yaml` `0.1.0-draft` on 2026-11-24;
B compared its provisional shapes against the draft + PROJECT_SPEC.md §10 on 2026-11-30 (paths align
where reserved; non-reserved reads and emergency-stop flagged; OQ-1/2/7 defaults consistent with B's
implementation; OQ-3/4/5/6/8 remain open). Wire shapes remain confined to
`workers/daemon/supnum_worker/protocol.py` + `api_client.py` and `apps/command-ui/lib/api/` for one
Phase-2 reconciliation pass; the draft is not frozen, so `x-supnum-status` markers govern what exists.
Agents involved: B (author), A (confirmed via contract draft + A-to-B-001).

## D-B002 — Worker executes one job at a time by default
Date: 2026-11-23
Decision: The daemon enforces `max_concurrent_jobs = 1` by default; concurrency is a server/worker
config knob. Fleet-level initial concurrency stays 2–4 per PROJECT_SPEC.md §6.6.
Reason: Predictable isolation and resource limits; avoids oversubscribing student laptops.
Alternatives considered: multiple containers per worker — deferred until measured stable.
Impact: Worker must report `running_jobs` and refuse a second lease while busy.
Agents involved: B.

## D-B003 — Windows service via Scheduled Task, POSIX via systemd/launchd
Date: 2026-11-23
Decision: The Windows installer registers a startup Scheduled Task (no NSSM/pywin32 dependency);
Linux uses a systemd unit; macOS uses a launchd LaunchAgent/LaunchDaemon.
Reason: Minimizes third-party service-wrapper dependencies and keeps one Python codebase.
Alternatives considered: NSSM, pywin32 service — extra binaries/deps, harder to audit.
Impact: Installer must run elevated for machine-wide install; user-mode install documented.
Agents involved: B.

## D-B004 — Docker execution is mandatory for job eligibility
Date: 2026-11-23
Decision: A worker without a healthy Docker runtime enrolls as `ONLINE_NOT_EXECUTION_READY` and
reports `capabilities.execution_ready=false`; it must not claim execution jobs. A local command
runner exists only for opt-in development/testing and never in production defaults.
Reason: PROJECT_SPEC.md §6.3 and §12.5 require untrusted work to be container-isolated.
Alternatives considered: host execution fallback — rejected as unsafe.
Impact: Capability schema and job filters include `execution_ready`.
Agents involved: B.

## D-A001 — Monorepo layout and tooling split
Date: 2026-11-24
Decision: One Git repository; pnpm workspace at the root for directory/package layout (PROJECT_SPEC.md
§15); each Python service keeps its own pinned `requirements*.txt` and virtual environment. No root
Python environment.
Reason: PROJECT_SPEC.md §15/§4 mandate both a pnpm workspace and pinned Python dependencies; separate
per-service envs keep runtime/test pins independent.
Alternatives considered: single root uv/poetry workspace (not in the spec; adds a second tool
manager), installing everything globally (rejected: unpinned, pollutes host).
Impact: Two documented toolchains and `services/bridge/README.md` quickstart commands; `pnpm` itself
was not installed in either sandbox, so workspace install/build is unverified (BLK-003). B's
`apps/command-ui` is a self-contained npm package verified with Node/npm on B's host; that is not a
pnpm workspace verification.
Agents involved: A (author); B affected by the contract/workspace conventions.

## D-A002 — `/health` is liveness, `/ready` is readiness
Date: 2026-11-24
Decision: `GET /health` performs no dependency checks. `GET /ready` probes configured dependencies; an
unset optional PostgreSQL DSN is explicitly reported as `database=not_configured` (HTTP 200) rather than
reported as verified or failed. A configured-but-failing database yields `unready`/503.
Reason: Liveness must not depend on recoverable services (a DB blip must not trigger restarts). Honesty
over convenience: Phase 1 has no DB wiring, and "ready" must not imply a dependency was checked when it
was not.
Alternatives considered: single `/health` for both (rejected: conflates concerns); always-503 without
DB (rejected: would make the scaffold un-ready in every environment that has not wired Phase 2 yet,
including the test suite).
Impact: Consumers can rely on the explicit `checks` map; Phase 2 must revisit readiness once a real
driver and DSN are pinned.
Agents involved: A.

## D-A003 — Contract draft format and status markers
Date: 2026-11-24
Decision: Canonical contract is `packages/contracts/openapi.yaml`, `info.version: 0.1.0-draft`,
OpenAPI 3.0.3. Every operation carries `x-supnum-status: implemented | draft | planned`. Draft
conventions: JSON over private HTTPS, RFC 3339 UTC timestamps, Bearer worker credential as the draft
auth default, problem-style JSON errors, server-assigned intervals. Explicitly not frozen; breaking
changes communicated before merge (TEAM.md §7.3).
Reason: Machine-checkable contract that marks exactly what exists vs. reserved, so Agent B can start
against provisional shapes without mistaking them for production API. A validator
(`scripts/validate_contracts.py`) keeps structure honest.
Alternatives considered: prose-only contract (rejected: not machine-checkable, harder to reconcile),
JSON Schema/codegen-first (deferred: no generator exists and shapes are not frozen).
Impact: `services/bridge` implements only the marked implemented operations so far (2 of 19); OQ-1/2/7
have draft defaults, OQ-3/4/5/6/8 remain open and are tracked in `API_CONTRACT_STATUS.md`.
Agents involved: A (author); B (secondary consumer/reviewer per TEAM.md §4.3).

## D-A004 — Secrets and environment handling
Date: 2026-11-24
Decision: `.env.example` is the template; `.env` is gitignored; no real credentials exist in the
repository; compose dev password defaults are convenience-only and documented as overridable.
Reason: PROJECT_SPEC.md §12.4 forbids committed secrets; placeholder defaults must be visibly
non-production.
Alternatives considered: requiring a `.env` to even parse compose (rejected: blocks `docker compose
config` and first-run exploration; production hardening remains a Phase 4 item).
Impact: `.env.example` and `.gitignore` committed; secret scanning/rotation procedures remain future
hardening.
Agents involved: A.

## D-A005 — Compose publishes no host ports
Date: 2026-11-24
Decision: `compose.yaml` defines PostgreSQL and the bridge on the compose network with no `ports:`
publishing. Private access comes later via the Phase 2 reverse proxy / Tailscale path.
Reason: PROJECT_SPEC.md §12.1 — hub private-only, no router port forwarding, no public exposure;
binding to host interfaces by default would be a needless risk.
Alternatives considered: publish `8787:8787` for convenience (rejected: host-wide bind, contrary to
private-only design).
Impact: In-stack probes must run via `docker compose exec`/network; documented in
`services/bridge/README.md` and STATUS evidence.
Agents involved: A.

## D-A006 — Git and commit conventions
Date: 2026-11-24
Decision: Agent A works on `agent-a/platform` branched from `main`; conventional commits per TEAM.md
§8.1; no force-push to `main`; review before merge; PR required.
Reason: TEAM.md §4.1/§7/§8; keeps agent work isolated and mergeable.
Alternatives considered: committing directly to main (rejected: violates team policy); long-lived agent
branch without PR (rejected).
Impact: This branch carries 4 implementation commits + coordination commits; PR into `main` is the
handoff artifact. Integration merge into `main` performed locally by B with §8.4-style conflict
reconciliation recorded in coordination/.
Agents involved: A; B reviews architectural/integration changes as secondary reviewer.

## D-A007 — CI workflow drafted but held inert pending push permissions
Date: 2026-11-24
Decision: Author the bridge/contract CI jobs (Python 3.14, exact pinned requirements, pytest +
`scripts/validate_contracts.py`) but preserve the draft at `scripts/ci-workflow-draft.yml` instead of
`.github/workflows/ci.yml` for this push: the server refused the workflow-file push because the
available app token lacks the `workflows` permission.
Reason: A non-permissioned push must not silently drop work; the draft is versioned, clearly marked
inert, and trivially movable when an actor with workflows-scoped write access (or the repository's
automation) applies it. TEAM.md §9 wants CI, but visibility/completeness of the branch matters more
here.
Alternatives considered: push the branch without the CI work entirely (rejected: loses an authored,
reviewed artifact); push and leave the branch unpushable (rejected: blocks the PR this run must open);
rewrite CI as scripts run ad hoc (rejected: GitHub Actions is the agreed runner shape).
Impact: `.github/workflows/ci.yml` exists in commit `6554c8b` history; the active tree carries the inert
draft and the constraint is recorded in `BLOCKERS.md` BLK-005 and in TASKS A-005.
Agents involved: A; human/automation for the permission if a runnable workflow is wanted.
