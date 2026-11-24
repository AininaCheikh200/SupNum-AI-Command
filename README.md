# SUPNUM AI COMMAND

Command center for a 22-person student team at Nuit de l'Info 2026: a private,
distributed control plane that coordinates human operators, AI agents and a pool
of remote Windows/Linux/macOS worker machines.

The authoritative product and technical reference is **PROJECT_SPEC.md**; team
responsibilities, communication rules and the five-day plan are in **TEAM.md**.
Live engineering state lives in **coordination/** (`STATUS.md`, `TASKS.md`,
`DECISIONS.md`, `BLOCKERS.md`, `API_CONTRACT_STATUS.md`, `HANDOFFS/`).

## Where this branch stands

`agent-a/platform` carries the Agent A Phase 1 foundation:

- Root monorepo scaffold: `compose.yaml`, `.env.example`, `.gitignore`,
  `.gitattributes`, `pnpm-workspace.yaml`, `package.json`.
- `services/bridge/`: FastAPI service with `GET /health` and `GET /ready`, a
  passing pytest suite, pinned requirements and a Dockerfile.
- `packages/contracts/`: first draft of the canonical bridge API contract
  (`openapi.yaml`, `v0.1.0-draft`) plus `scripts/validate_contracts.py`.
- `coordination/`: status, tasks, decisions, blockers, contract status and the
  first `A-to-B` engineering handoff.

See `coordination/STATUS.md` for what has actually been executed and verified.
Nothing in the repository is presented as complete unless it is marked
implemented/tested there.

## Layout (PROJECT_SPEC §15)

```text
compose.yaml                  # PostgreSQL + bridge services (private network only)
.env.example                  # environment template; .env is gitignored
.gitignore / .gitattributes   # LF line endings, no caches or secrets
pnpm-workspace.yaml / package.json
services/bridge/              # FastAPI worker/bridge service + tests
packages/contracts/           # canonical API contract (draft)
workers/daemon/               # Agent B ownership (not implemented in this branch)
apps/command-ui/              # Agent B ownership (not implemented in this branch)
packages/agent-definitions/   # Agent B ownership (not implemented in this branch)
scripts/                      # repository tooling (contract validation)
coordination/                 # shared Agent A / Agent B engineering communication
tests/                        # integration / security test suites (planned, Phase 2+)
infra/ docs/                  # infrastructure and documentation packs (planned)
```

## Quick checks (verified locally before commit; repeat anytime)

```bash
# Bridge tests — Python 3.14 venv with pinned dev requirements
python3 -m venv /tmp/supnum-venv
/tmp/supnum-venv/bin/python -m pip install -r services/bridge/requirements-dev.txt
cd services/bridge && python -m pytest -v

# Contract structural validation (requires PyYAML: scripts/requirements.txt)
python3 -m pip install -r scripts/requirements.txt
python3 scripts/validate_contracts.py

# Compose definition parse (no daemon interaction required)
docker compose -f compose.yaml config
```

## Safety rules that apply to the whole tree

- Private-only deployment: no host ports in `compose.yaml`, no public DNS or port
  forwarding, no public hub exposure (PROJECT_SPEC §2, §12, §13).
- No secrets in Git; `.env` is ignored and `.env.example` carries no real values.
- Untrusted task code runs in isolated containers, never as privileged host users,
  never with the host Docker socket mounted (PROJECT_SPEC §6.8, §12.5).
- Cross-platform and integration claims require real evidence; untested items are
  marked pending in `coordination/STATUS.md`.
