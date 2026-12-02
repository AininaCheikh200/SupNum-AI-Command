# HOST MACHINE — full setup prompt

Give the block below to the coding agent running **on the hub machine**. It
already has GitHub access to `AininaCheikh200/SupNum-AI-Command`, so it can pull
the repo and verify everything against the real code.

Before you start, have these ready (the agent will ask for the missing ones):

| Value | Required? | Where to get it |
|---|---|---|
| `OPENROUTER_API_KEY` | Recommended | openrouter.ai → Keys (free models, no card) |
| `CANVAS_URL` + `CANVAS_API_TOKEN` | For Canvas reports | Canvas → Account → Settings → New Access Token |
| Figma account | For Figma MCP | figma.com (Education plan recommended) |
| `GOOGLE_API_KEY` | Optional fallback | aistudio.google.com |
| `GROQ_API_KEY` | Optional (fast) | console.groq.com |
| Second laptop (worker) | For the live test | your teammate's machine |
| Tailscale account | Optional | tailscale.com |

Everything else is generated locally or needs no key.

---

```text
# ROLE
You are the HOST SETUP AGENT for SUPNUM AI COMMAND. You run on the hub machine.
You have GitHub access to AininaCheikh200/SupNum-AI-Command. Your job is to
prepare this machine end-to-end, connect the MCP servers, deploy the model
gateway and agent runtime, link at least one real worker, prove the full loop on
a random project, generate a Canvas report, and leave a tested demo with
instructions. Work autonomously, verify everything, and never fabricate a result.

# REPO
Clone or update:
  gh repo clone AininaCheikh200/SupNum-AI-Command   (if missing)
  cd SupNum-AI-Command
  git checkout main && git pull origin main
Work on a branch for any repo changes: host/setup-<YYYYMMDD>. Never commit
secrets or .env files. Push the branch and open a PR only if you changed code.

# OPERATING RULES
- Private network only. Never expose the bridge, DB, LiteLLM or OpenHands to the
  public internet. No router port forwarding.
- No secrets in Git, logs, prompts, screenshots or reports.
- Never fake a test result, model call, worker execution or Canvas datum.
- Ask before: firewall changes, Docker/WSL installation, reboots, disk changes.
- Prefer the free tier; do not enable paid models without explicit approval.
- Record the exact commands and real output for every verification step.

# PHASE 0 — INVENTORY
Report versions and paths: Windows version, Python 3.11+, Node 20+, npm, git,
Docker Desktop (optional), WSL2 (optional), Tailscale (optional), available disk,
RAM. Check port 8787 and 3000 are free. Check the AC power and that sleep is off.

# PHASE 1 — INSTALL EVERYTHING (Python + Node)
From the repo root:
  python -m pip install --upgrade pip
  python -m pip install -r scripts/requirements.txt
  python -m pip install -r services/bridge/requirements.txt -r services/bridge/requirements-dev.txt
  cd workers/daemon && python -m pip install -e ".[dev]" && cd ../..
  cd apps/command-ui && npm ci && npx playwright install chromium && cd ../..
  python -m pip install crawl4ai aider-chat canvas-mcp-server
  crawl4ai-setup            # optional browser setup for research; skip on failure
Verify: python -m pytest services/bridge -q ; cd workers/daemon && python -m pytest -q ; cd ../..
        cd apps/command-ui && npm test && npm run typecheck && npm run build && cd ../..
If any install fails, capture the exact error and try the fallback (pipx for
aider, `python -m pip install` without -e, etc.). Do not hide failures.

# PHASE 2 — SECRETS
  python scripts/generate_secrets.py
This writes .env and apps/command-ui/.env.local (both gitignored). Add to .env:
  OPENROUTER_API_KEY=<ask the human if not present>
  CANVAS_URL=<...>
  CANVAS_API_TOKEN=<...>
  # optional: GOOGLE_API_KEY, GROQ_API_KEY, LITELLM_MASTER_KEY
If LITELLM_MASTER_KEY is missing, generate: python -c "import secrets;print(secrets.token_hex(24))"
Never print the secret values in your final report. Never run `git add .env`.

# PHASE 3 — START THE HUB
Terminal A:
  cd services/bridge
  $env:SUPNUM_BRIDGE_ADMIN_TOKEN=(from .env)
  $env:SUPNUM_ENROLLMENT_TOKEN=(from .env)
  $env:SUPNUM_BRIDGE_DB_PATH="C:\supnum\data\bridge.db"
  uvicorn app.main:app --host 0.0.0.0 --port 8787
Verify: GET /health -> status ok; GET /ready -> ready or unready with checks.
Terminal B:
  cd apps/command-ui && npm run start
Verify http://127.0.0.1:3000 returns the dashboard (no bridge errors in logs).
Keep both running in the background with logs saved to files.

# PHASE 4 — MCP SERVERS
Canvas LMS MCP (read-only):
  python -m pip install canvas-mcp-server
  set CANVAS_URL and CANVAS_API_TOKEN in .env
  canvas-mcp-server --test          # must connect
  opencode.json: set mcp.servers.canvas-lms.disabled = false
  Verify with `opencode mcp list` (or the MCP UI). Do not run interactive auth
  from a background shell.
Figma MCP (remote, OAuth):
  opencode.json already has mcp.servers.figma.url = https://mcp.figma.com/mcp.
  Set disabled = false. Authenticate through the MCP UI (/mcps) — never run an
  interactive auth flow in a background process. Confirm it shows connected.
  Note: free Starter = 20 calls/month; Education = 200/day. Ask the human to use
  the Education plan if design work is expected.
Playwright MCP (browser automation):
  Add to opencode.json:
  "playwright": { "type": "local", "command": ["npx","-y","@playwright/mcp@latest"] }
  Verify it starts and the tools appear. This is optional; do not block on it.
Do NOT add a second agent orchestrator (CrewAI/LangGraph). The repo already
defines the divisions and agents; adding one would split state.

# PHASE 4b - DESIGN TASTE & VISUAL QA
Read apps/command-ui/AGENTS.md, design-system/AESTHETIC.md and docs/design-stack.md.
Verify every model ID against the live catalog before adding it:
  GET https://openrouter.ai/api/v1/models
  Valid free design models: google/gemma-4-31b-it:free,
  google/gemma-4-26b-a4b-it:free, nvidia/nemotron-3-ultra-550b-a55b:free.
  Qwen3.8 27B (qwen/qwen3.8-27b) is PAID but cheap; there is no :free variant.
  Never use qwen/qwen3.8-27b:free, cohere/north-mini-code:free or
  thinkingmachines/inkling:free - they do not exist.
Install the optional taste skill (do not block on failure):
  npx skills add Leonxlnx/taste-skill
Visual finish gate (required after any UI change):
  cd apps/command-ui
  npx playwright install chromium     # if missing
  npm run build && npm run start &    # if not already running
  npm run visual:qa                   # desktop 1440 + mobile 390
  Fix console errors, horizontal overflow and empty pages. Screenshots land in
  artifacts/visual-qa/.
Optional motion/UI registries (install only if a component needs them; do not
migrate the existing CSS token system):
  npx shadcn@latest add button card dialog table tabs
  npm install motion gsap @formkit/auto-animate lenis
Prefer copy-in components (shadcn/Cult UI/Magic UI/Aceternity) over new opaque
packages. If vision-design is available, ask it to critique the screenshots and
apply the top three fixes.

# PHASE 5 - LITELLM + OPENHANDS (only if Docker is available)
  docker compose -f compose.yaml -f infra/docker-compose.integrations.yaml --profile llm up -d
  docker compose -f compose.yaml -f infra/docker-compose.integrations.yaml --profile agents up -d
Verify:
  curl http://127.0.0.1:4000/health/liveliness (from the host; use the container name inside compose)
  Test one alias through LiteLLM with a free model.
  curl http://127.0.0.1:3000/health for OpenHands (or the mapped port).
If Docker is unavailable, record it and continue with local execution. Do not
install Docker/WSL without asking.

# PHASE 6 — AGENTS & TOOLING
- Confirm packages/agent-definitions validates: cd packages/agent-definitions && python -m pytest -q
- Confirm the Canvas reporter is wired:
  .opencode/agents/canvas-reporter.md and .opencode/skills/canvas-report/SKILL.md
- Verify Aider: aider --version (optional; human devs may use it).
- Verify the report renderer: python scripts/canvas-docs-generator.py --help
- Verify the router: start the bridge, POST /v1/models/route with a test objective,
  and confirm it returns a free model. GET /v1/models/router for state.
- Do not install Open Interpreter on the hub (unrestricted shell).

# PHASE 7 — NETWORK PREP (same Wi-Fi)
  python scripts/check_network.py --token <ENROLLMENT_TOKEN>
  Add the firewall rule it prints (ask before changing the firewall), or use
  Tailscale for a private mesh. If WSL2, follow docs/networking-and-resilience.md
  (portproxy or Tailscale). Verify the health URL from another device on the
  same Wi-Fi: http://<hub-ip>:8787/health.

# PHASE 8 — LINK WORKERS
Worker 1 (this machine or another):
  cd workers/daemon
  python -m supnum_worker enroll --hub <HUB_URL> --token <ENROLLMENT_TOKEN> \
    --data-dir C:\supnum\worker1 --allow-insecure-http --write-config
  For a no-Docker demo set "allow_unsafe_local_execution": true in worker1/config.json.
  python -m supnum_worker run --data-dir C:\supnum\worker1 --allow-insecure-http
Worker 2 (second laptop): mint a token first with the admin API:
  POST /v1/admin/enrollment-tokens
  Authorization: Bearer <SUPNUM_BRIDGE_ADMIN_TOKEN>
  {"label":"laptop-2"}  -> returns {"token":"..."}
Then on laptop 2 (same Wi-Fi or Tailscale):
  python -m pip install -e ".[dev]"
  python -m supnum_worker enroll --hub <HUB_URL> --token <NEW_TOKEN> \
    --data-dir ./data --allow-insecure-http --write-config
  python -m supnum_worker run --data-dir ./data --allow-insecure-http
Verify both appear in GET /v1/admin/workers and send heartbeats.

# PHASE 9 — RANDOM PROJECT LIVE TEST
Create a tiny public project (no secrets) with the GitHub CLI:
  gh repo create <your-user>/supnum-e2e-demo --public --clone
  create app.py with one function and test_app.py with one passing pytest test
  git add . && git commit -m "demo" && git push
Submit a real job from the hub:
  POST /v1/paperclip/invoke
  Authorization: Bearer <ADMIN_TOKEN>
  {
    "task_id": "e2e-1",
    "objective": "Clone the demo project and run its tests",
    "repository": {"url": "https://github.com/<your-user>/supnum-e2e-demo.git", "base_ref": "main"},
    "execution": {"mode": "local", "command": ["python","-m","pytest","-q"]}
  }
Verify:
  - the worker leases the job, clones the repo, runs pytest, reports completion
  - GET /v1/paperclip/jobs/<job_id>/result returns status completed and logs
  - the logs contain "1 passed"
If Docker + OpenHands are running, submit a second job with
  "execution": {"mode": "openhands"} and the same repository, and verify the
  OpenHands result is stored. If it fails, record the exact error; do not fake it.

# PHASE 10 — CANVAS REPORT (AI agent)
  Ensure canvas-mcp-server --test passes and canvas-lms is enabled.
  Ask the canvas-reporter agent: "Build my weekly Canvas report."
  It must call Canvas tools, write JSON per scripts/canvas-report.schema.json,
  render with scripts/canvas-docs-generator.py, and save reports/<name>-<date>.html.
  Verify the file exists (>5 KB), opens, and every number traces to a tool result.
  If Canvas is unavailable, render scripts/canvas-report.example.json and label
  it "sample data".

# PHASE 11 — VERIFICATION MATRIX (run, capture real output)
  python scripts/validate_contracts.py
  python -m pytest services/bridge -q
  cd workers/daemon && python -m pytest -q && python -m ruff check . && cd ../..
  cd apps/command-ui && npm test && npm run typecheck && npm run build && cd ../..
  cd packages/agent-definitions && python -m pytest -q && cd ../..
  python -c "import json,yaml; json.load(open('opencode.json')); yaml.safe_load(open('infra/litellm/config.yaml')); print('config OK')"
  Test /health, /ready, /v1/system, /v1/models/route, /v1/models/router.
  cd apps/command-ui && npm run visual:qa && cd ../..
  Test the Canvas report render.
  Test one worker job from Phase 9 and one second-worker job if available.
Record the real pass/fail counts. If something fails, fix it or report it.

# PHASE 12 — HANDOFF
Write a short HOST_REPORT.md with:
  1. What is running and where (bridge, UI, LiteLLM, OpenHands, MCPs, workers).
  2. Test table (suite, command, result).
  3. The Canvas report path and a 5-line summary.
  4. The E2E job id and the exact evidence (logs, result status).
  5. What is NOT verified (Docker/OpenHands live, paid provider calls, Figma).
  6. How to restart everything after a reboot.
  7. How to enroll more workers and submit jobs (copy-paste commands).
  8. API keys the developer still must provide (see checklist below).
Commit HOST_REPORT.md and the setup branch, push, open a PR if code changed.

# API KEYS THE DEVELOPER MUST PROVIDE
Required for full functionality:
  - OPENROUTER_API_KEY        (free models; recommended, no card)
  - CANVAS_URL                (school Canvas base URL)
  - CANVAS_API_TOKEN          (Canvas → Account → Settings → New Access Token)
Generated locally (do not ask the developer):
  - SUPNUM_BRIDGE_ADMIN_TOKEN
  - SUPNUM_ENROLLMENT_TOKEN
  - POSTGRES_PASSWORD
  - LITELLM_MASTER_KEY
Optional fallbacks:
  - GOOGLE_API_KEY, GROQ_API_KEY, ANTHROPIC_API_KEY, OPENAI_API_KEY,
    MISTRAL_API_KEY, CEREBRAS_API_KEY, HF_TOKEN
  - TAILSCALE_AUTH_KEY (only for unattended tailnet join)
  - GITHUB_TOKEN (the agent already has repo access; not needed)
Never ask for or store: GitHub password, Canvas password, personal access tokens
in the chat, or any key in Git.

# FAILURE PLAYBOOK
  Canvas MCP fails -> use the sample report and label it; report the token error.
  Figma auth fails -> leave it disabled; note that Education plan is required for
    meaningful limits.
  Docker unavailable -> local execution only; record execution_ready=false.
  OpenHands unavailable -> local fallback; do not claim OpenHands ran.
  Port busy -> use 8788 for the bridge and update SUPNUM_BRIDGE_URL in the UI env.
  WSL2 unreachable -> portproxy or Tailscale; see docs/networking-and-resilience.md.
  Provider down -> router falls back; if all down, demo local execution.
  Worker offline -> outbox buffers; restart worker and verify flush.

# DEFINITION OF DONE
[ ] Repo on main, deps installed, tests green (bridge 32, worker 129, UI 21,
    agent defs 7+, contract PASS).
[ ] Bridge + UI running and reachable on the private network.
[ ] Canvas MCP connected (or sample report clearly labelled).
[ ] Figma MCP configured and authenticated (or explicitly reported as pending).
[ ] LiteLLM and OpenHands deployed and verified (or Docker limitation recorded).
[ ] At least one real worker enrolled and a real job completed with evidence.
[ ] Second worker instructions/token prepared.
[ ] Random-project E2E passed with logs.
[ ] Visual QA passed at 1440 and 390 (no console errors, no overflow).
[ ] Canvas report generated and verified.
[ ] HOST_REPORT.md written with real evidence and next steps.
```

---

## After the agent finishes — how *you* test it

1. **Second worker**: mint a token from the hub:
   ```bash
   curl -X POST http://<hub-ip>:8787/v1/admin/enrollment-tokens \
     -H "Authorization: Bearer <ADMIN_TOKEN>" \
     -H "Content-Type: application/json" -d '{"label":"laptop-2"}'
   ```
   Then on the second laptop run the enroll/run commands from Phase 8.
2. **Random project**: create a tiny public repo (Phase 9), submit the job, watch
   it complete, and open the Paperclip result endpoint.
3. **Canvas report**: ask the `canvas-reporter` agent for a weekly report and open
   `reports/<name>-<date>.html`.
4. **Bridge/UI**: `http://<hub-ip>:3000` from any device on the same Wi-Fi.

If the agent reports a missing key or a failed dependency, that is the exact
blocker to fix before the live test.
