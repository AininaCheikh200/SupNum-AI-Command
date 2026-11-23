# DECISIONS

## D-B001 — Proceed with a provisional, adapter-isolated contract
Date: 2026-11-23
Decision: Agent B implements the worker client and UI API layer against a documented provisional
schema (handoff B-to-A-001) until Agent A publishes `packages/contracts/`.
Reason: `Team.md` §4.3 explicitly requires Agent B not to idle while the contract is unavailable,
and forbids inventing incompatible structures silently.
Alternatives considered: (a) wait for Agent A — rejected, wastes parallel capacity;
(b) scatter ad-hoc request shapes through the UI — rejected, unmaintainable and hard to reconcile.
Impact: Worker/UI code will need one reconciliation pass when canonical contracts land. All wire
shapes are confined to `workers/daemon/supnum_worker/protocol.py`, `api_client.py` and
`apps/command-ui/lib/api/`.
Agents involved: B (author), A (to confirm).

## D-B002 — Worker executes one job at a time by default
Date: 2026-11-23
Decision: The daemon enforces `max_concurrent_jobs = 1` by default; concurrency is a server/worker
config knob. Fleet-level initial concurrency stays 2–4 per `Project.md` §6.6.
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
Reason: `Project.md` §6.3 and §12.5 require untrusted work to be container-isolated.
Alternatives considered: host execution fallback — rejected as unsafe.
Impact: Capability schema and job filters include `execution_ready`.
Agents involved: B.
