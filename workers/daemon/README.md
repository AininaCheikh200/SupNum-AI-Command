# SUPNUM Worker Daemon

Python daemon that enrolls a Windows, Linux or macOS computer into SUPNUM AI COMMAND,
heartbeats, leases jobs and executes them inside an isolated Docker container.

Status: **in development** (Agent B). The wire protocol is provisional until Agent A
publishes `packages/contracts/`. See `coordination/HANDOFFS/B-to-A-001.md`.

Quick start (development checkout):

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"     # Windows
.venv/bin/python -m pip install -e ".[dev]"          # Linux/macOS
.venv/Scripts/python -m supnum_worker doctor
.venv/Scripts/python -m supnum_worker enroll --hub https://hub.example.ts.net --token <one-time-token>
.venv/Scripts/python -m supnum_worker run
```

Tests:

```bash
.venv/Scripts/python -m pytest
```

Supported job execution modes:

| Mode | Status | Notes |
|---|---|---|
| `docker` | Required for real work | Hardened `docker run`: no host socket, no capabilities, CPU/memory/PID limits, `--network none` by default, read-only root with workspace/tmp mounts. |
| `local` | Development only, opt-in | Refused unless `allow_unsafe_local_execution=true`. Never used for untrusted tasks. |
| `openhands` | Reserved | Runs the configured OpenHands command in the same hardened container path. |

The daemon enrols even when Docker is unavailable, reporting
`execution_ready=false` / `ONLINE_NOT_EXECUTION_READY`, and refuses execution jobs.
