# DECISIONS

## D-A001 — Monorepo layout and tooling split
Date: 2026-11-24
Decision: One Git repository; pnpm workspace at the root for directory/package layout (PROJECT_SPEC §15); each Python service keeps its own pinned `requirements*.txt` and virtual environment. No root Python environment.
Reason: PROJECT_SPEC §15/§4 mandate both a pnpm workspace and pinned Python dependencies; separate per-service envs keep runtime/test pins independent.
Alternatives considered: single root uv/poetry workspace (not in the spec; adds a second tool manager), installing everything globally (rejected: unpinned, pollutes host).
Impact: Two documented toolchains and `services/bridge/README.md` quickstart commands; `pnpm` itself was not installed in this sandbox, so workspace install/build is unverified (see BLOCKERS.md BLK-003).
Agents involved: A (author); B affected by the contract/workspace conventions.

## D-A002 — `/health` is liveness, `/ready` is readiness
Date: 2026-11-24
Decision: `GET /health` performs no dependency checks. `GET /ready` probes configured dependencies; an unset optional PostgreSQL DSN is explicitly reported as `database=not_configured` (HTTP 200) rather than reported as verified or failed. A configured-but-failing database yields `unready`/503.
Reason: Liveness must not depend on recoverable services (a DB blip must not trigger restarts). Honesty over convenience: Phase 1 has no DB wiring, and “ready” must not imply a dependency was checked when it was not.
Alternatives considered: single `/health` for both (rejected: conflates concerns); always-503 without DB (rejected: would make the scaffold un-ready in every environment that has not wired Phase 2 yet, including the test suite).
Impact: Consumers can rely on the explicit `checks` map; Phase 2 must revisit readiness once a real driver and DSN are pinned.
Agents involved: A.

## D-A003 — Contract draft format and status markers
Date: 2026-11-24
Decision: Canonical contract is `packages/contracts/openapi.yaml`, `info.version: 0.1.0-draft`, OpenAPI 3.0.3. Every operation carries `x-supnum-status: implemented | draft | planned`. Draft conventions: JSON over private HTTPS, RFC 3339 UTC timestamps, Bearer worker credential as the draft auth default, problem-style JSON errors, server-assigned intervals. Explicitly not frozen; breaking changes communicated before merge (TEAM.md §7.3).
Reason: Machine-checkable contract that marks exactly what exists vs. reserved, so Agent B can start against provisional shapes without mistaking them for production API. A validator (`scripts/validate_contracts.py`) keeps structure honest.
Alternatives considered: prose-only contract (rejected: not machine-checkable, harder to reconcile), JSON Schema/codegen-first (deferred: no generator exists and shapes are not frozen).
Impact: `services/bridge` implements only the marked implemented operations so far (2 of 19); OQ-1/2/7 have draft defaults, OQ-3/4/5/6/8 remain open and are tracked in `API_CONTRACT_STATUS.md`.
Agents involved: A (author); B (secondary consumer/reviewer per TEAM.md §4.3).

## D-A004 — Secrets and environment handling
Date: 2026-11-24
Decision: `.env.example` is the template; `.env` is gitignored; no real credentials exist in the repository; compose dev password defaults are convenience-only and documented as overridable.
Reason: PROJECT_SPEC §12.4 forbids committed secrets; placeholder defaults must be visibly non-production.
Alternatives considered: requiring a `.env` to even parse compose (rejected: blocks `docker compose config` and first-run exploration; production hardening remains a Phase 4 item).
Impact: `.env.example` and `.gitignore` committed; secret scanning/rotation procedures remain future hardening.
Agents involved: A.

## D-A005 — Compose publishes no host ports
Date: 2026-11-24
Decision: `compose.yaml` defines PostgreSQL and the bridge on the compose network with no `ports:` publishing. Private access comes later via the Phase 2 reverse proxy / Tailscale path.
Reason: PROJECT_SPEC §12.1 — hub private-only, no router port forwarding, no public exposure; binding to host interfaces by default would be a needless risk.
Alternatives considered: publish `8787:8787` for convenience (rejected: host-wide bind, contrary to private-only design).
Impact: In-stack probes must run via `docker compose exec`/network; documented in `services/bridge/README.md` and STATUS evidence.
Agents involved: A.

## D-A006 — Git and commit conventions
Date: 2026-11-24
Decision: Agent A works on `agent-a/platform` branched from `main`; conventional commits per TEAM.md §8.1; no force-push to `main`; review before merge; PR required.
Reason: TEAM.md §4.1/§7/§8; keeps agent work isolated and mergeable.
Alternatives considered: committing directly to main (rejected: violates team policy); long-lived agent branch without PR (rejected).
Impact: This branch carries 4 implementation commits + coordination commits; PR into `main` is the handoff artifact.
Agents involved: A; B reviews architectural/integration changes as secondary reviewer.

## D-A007 — CI workflow drafted but held inert pending push permissions
Date: 2026-11-24
Decision: Author the bridge/contract CI jobs (Python 3.14, exact pinned requirements, pytest + `scripts/validate_contracts.py`) but preserve the draft at `scripts/ci-workflow-draft.yml` instead of `.github/workflows/ci.yml` for this push: the server refused the workflow-file push because the available app token lacks the `workflows` permission.
Reason: A non-permissioned push must not silently drop work; the draft is versioned, clearly marked inert, and trivially movable when an actor with workflows-scoped write access (or the repository's automation) applies it. TEAM.md §9 wants CI, but visibility/completeness of the branch matters more here.
Alternatives considered: push the branch without the CI work entirely (rejected: loses an authored, reviewed artifact); push and leave the branch unpushable (rejected: blocks the PR this run must open); rewrite CI as scripts run ad hoc (rejected: GitHub Actions is the agreed runner shape).
Impact: `.github/workflows/ci.yml` exists in commit `6554c8b` history; the active tree carries the inert draft and the constraint is recorded in `BLOCKERS.md` BLK-005 and in TASKS A-005.
Agents involved: A; human/automation for the permission if a runnable workflow is wanted.
