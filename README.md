# SUPNUM AI COMMAND

Command center for a 22-person student team at Nuit de l'Info 2026: a private,
distributed control plane that coordinates human operators, AI agents and a pool
of remote Windows/Linux/macOS worker machines.

The authoritative product and technical reference is **PROJECT_SPEC.md**; team
responsibilities, communication rules and the five-day plan are in **TEAM.md**.
Live engineering state lives in **coordination/** (`STATUS.md`, `TASKS.md`,
`DECISIONS.md`, `BLOCKERS.md`, `API_CONTRACT_STATUS.md`, `HANDOFFS/`).

## Where the codebase stands

Branch `feat/complete-platform` carries the full Phase 1 implementation:

- Root monorepo scaffold: `compose.yaml`, `.env.example`, `.gitignore`,
  `.gitattributes`, `pnpm-workspace.yaml`, `package.json`.
- `services/bridge/`: FastAPI service with **32 implemented endpoints** —
  health, enrollment, worker loop (heartbeat, job lease, progress, completion),
  admin (workers, tasks, jobs, catalogs), approvals, objectives, system
  (info, hub, events, emergency-stop), passing pytest suite, SQLite persistence,
  bearer auth with capabilities, pinned requirements and a Dockerfile.
- `packages/contracts/`: canonical bridge API contract (`openapi.yaml`,
  `v0.1.0-draft`, **32 implemented, 0 planned** operations) plus
  `scripts/validate_contracts.py` → **PASS**.
- `workers/daemon/`: Python worker daemon — **129 tests passed**, `ruff` clean.
  Critical fixes: git URL allowlist (RCE prevention), config rollback on validation
  failure, shutdown outbox flush, credential file permissions, outbox collision
  prevention, and more.
- `apps/command-ui/`: Next.js 16 / React 19 dashboard — **21 vitest tests passed**,
  `tsc --noEmit` clean, `npm run build` clean. Fixes: request sequencing in
  `useLiveData` (race prevention), SSE debounce, `WorkerActions` error rethrow,
  `requireAccepted` positive-ack enforcement, timezone validation, shared clock.
- `coordination/`: status, tasks, decisions, blockers, contract status and
  engineering handoffs — all reconciled.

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
workers/daemon/               # Python worker daemon (129 tests pass)
apps/command-ui/              # Next.js 16 / React 19 dashboard (21 vitest tests pass)
packages/agent-definitions/   # divisions, model aliases, role prompts (+ tests)
scripts/                      # contract validation, secrets, backups, docs, research
coordination/                 # shared Agent A / Agent B engineering communication
docs/                         # free models, networking/resilience, reports
```

## Run it in 3 commands

```bash
python scripts/generate_secrets.py          # writes .env + apps/command-ui/.env.local
docker compose --env-file .env up -d --build # or run uvicorn locally
# open http://localhost:3000
```

## Connect workers (same Wi-Fi)

```bash
# On the hub: prints the LAN IP, firewall rule and ready-to-paste enroll command
python scripts/check_network.py --token <ENROLLMENT_TOKEN>

# Then bind the bridge to all interfaces and start a worker
uvicorn app.main:app --host 0.0.0.0 --port 8787
python -m supnum_worker enroll --hub http://<hub-ip>:8787 --token <enroll> --allow-insecure-http
python -m supnum_worker run --data-dir ./data --allow-insecure-http
```

See **docs/networking-and-resilience.md** for Tailscale, hotspot, WSL2 and
offline setups, plus the full outage playbook.

## Optional integrations

```bash
# LiteLLM gateway + OpenHands runtime (private, no host ports)
docker compose -f compose.yaml -f infra/docker-compose.integrations.yaml --profile llm up -d
docker compose -f compose.yaml -f infra/docker-compose.integrations.yaml --profile agents up -d
```

- `infra/litellm/config.yaml` — five aliases + `router-model` (Jev/Pareto)
- `opencode.json` — Canvas LMS MCP + Figma remote MCP (disabled until tokens)
- `docs/open-source-agents.md`, `docs/education-plans.md` — research shortlists

## Canvas reporter agent (AI-powered)

`.opencode/agents/canvas-reporter.md` + `.opencode/skills/canvas-report/SKILL.md`
turn real Canvas LMS data into a beautiful weekly report. The agent calls the
Canvas MCP tools (read-only), builds JSON that matches
`scripts/canvas-report.schema.json`, then renders it with the report generator.
The Python script only renders; the analysis and prose are the agent's.

Enable it: install `canvas-mcp-server`, set `CANVAS_URL` + `CANVAS_API_TOKEN`,
run `canvas-mcp-server --test`, then set `canvas-lms` to `"disabled": false` in
`opencode.json`. Ask: “Use the canvas-reporter agent to build my weekly report.”

## Host machine prompt

`HOST_AGENT_PROMPT.md` is a copy-paste prompt that makes the host agent set up
secrets, start the bridge/UI, connect Canvas MCP, generate a report, enroll a
worker, run a job, and verify the full matrix — with honest fallbacks.

## Model routing

`services/bridge/app/core/model_router.py` classifies every objective, picks the
free/cheapest healthy model, learns latency and cools down failures. Preview with
`POST /v1/models/route`; inspect with `GET /v1/models/router`. Free/trial
provider research lives in **docs/free-ai-models.md**.

## Reports

`python scripts/canvas-docs-generator.py --template sprint-report --data scripts/sample-sprint-data.json --output report.html`
writes a self-contained HTML/PDF report with Mermaid diagrams. It is offline and
does not connect to Canvas LMS.

## Quick checks (verified locally before commit; repeat anytime)

```bash
# Bridge tests — Python 3.14 venv with pinned dev requirements
python3 -m venv /tmp/supnum-venv
/tmp/supnum-venv/bin/python -m pip install -r services/bridge/requirements.txt -r services/bridge/requirements-dev.txt
cd services/bridge && python -m pytest -v

# Worker daemon tests
cd workers/daemon
python -m pip install -e ".[dev]"
python -m pytest -v

# Frontend tests
cd apps/command-ui
npm test
npm run typecheck
npm run build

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