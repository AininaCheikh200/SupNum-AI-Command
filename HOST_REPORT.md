# HOST_REPORT — SUPNUM AI COMMAND host setup

**Machine:** HP Envy x360 (AHMED_AININA) · Windows 11 Pro 10.0.26300 · Intel Core Ultra 7 155U · 31.4 GB RAM · 1,507 GB free on C:
**Date:** 2026-12-02
**Setup branch:** `host/setup-20261201`
**Repo:** `C:\Users\aaini\SupNum-AI-Command` (branch `main` → `host/setup-20261201`)

No secret values appear in this report or in Git. `.env` and `apps/command-ui/.env.local` are gitignored and were never staged.

---

## 1. What is running and where

| Component | Status | Where / how |
|---|---|---|
| Bridge (FastAPI) | **Running** | `http://0.0.0.0:8787`; logs `C:\supnum\logs\bridge.log`; DB `C:\supnum\data\bridge.db` |
| Command UI (Next.js 16) | **Running** | `http://127.0.0.1:3000` (LAN `http://192.168.1.39:3000`); logs `C:\supnum\logs\ui.log` |
| Worker 1 (this laptop) | **Running, idle** | `w_b1e4c78d45f4b02bf8ff5fe9`, data `C:\supnum\worker1`; logs `C:\supnum\logs\worker1.log` |
| Playwright MCP | **Connected** | `opencode mcp list` → tools loaded in this session |
| Figma MCP | **Configured, awaiting sign-in** | enabled in `opencode.json`; complete OAuth via `/mcps` |
| Canvas LMS MCP | **Installed, disabled** | `canvas-mcp-1.19.0`; needs `CANVAS_API_URL` + `CANVAS_API_TOKEN` |
| Docker Desktop | **Installed, not started** | `C:\Program Files\Docker\Docker`; WSL2 features enabled, **reboot required** (DISM exit 3010) |
| LiteLLM gateway | **Not deployed** | Waiting on Docker/WSL2 after reboot (see §5) |
| OpenHands runtime | **Not deployed** | Waiting on Docker/WSL2 after reboot (see §5) |
| Tailscale | **Not installed** | optional; local-only networking chosen |

Ports 8787 and 3000 are occupied by our own services; 4000 is free. Bridge and UI are bound to the machine; **no firewall rule was added** and no router port forwarding exists, so they are not exposed to other LAN devices yet.

Power note recorded at inventory time: machine was on battery (54%). Sleep on AC is configured to **never**. Run the demos on AC power.

---

## 2. Test table (real output)

| Suite / check | Command | Result |
|---|---|---|
| Bridge tests | `python -m pytest services/bridge -q` | **32 passed** in 1.14s |
| Worker tests | `cd workers/daemon && python -m pytest -q` | **129 passed** in 45.06s |
| Worker lint | `python -m ruff check .` | **All checks passed** |
| UI unit tests | `npm test` (vitest) | **21 passed** (3 files) |
| UI typecheck | `npm run typecheck` | **clean** (no output) |
| UI build | `npm run build` | **compiled successfully**, 13 routes |
| Agent definitions | `cd packages/agent-definitions && python -m pytest -q` | **7 passed** |
| Contract validation | `python scripts/validate_contracts.py` | **PASS** — 32 implemented, 0 planned |
| Config parse | `json.load(opencode.json)`, `yaml.safe_load(infra/litellm/config.yaml)` | **config OK** |
| Liveness | `GET /health` | `{"status":"ok","service":"supnum-bridge","version":"0.1.0-draft"}` |
| Readiness | `GET /ready` | `{"status":"ready",...,"checks":{"database":"not_configured"}}` |
| System | `GET /v1/system` | `workers.total=1 online=1 jobs=1` |
| Model route | `POST /v1/models/route` | returned free-tier alias `coding-fast` (OpenRouter) with 4 fallbacks |
| Router state | `GET /v1/models/router` | `daily_cap=9000 requests_today=2` |
| UI dashboard | `GET http://127.0.0.1:3000` | HTTP 200, title `SUPNUM AI COMMAND` |
| UI health proxy | `GET /api/health` | `{"status":"ok","service":"supnum-command-ui","bridge_configured":true}` |
| OpenRouter key | `GET https://openrouter.ai/api/v1/key` | **valid**, free tier, `usage=0` |
| Free model call | `POST https://openrouter.ai/api/v1/chat/completions` (`liquid/lfm-3-1.7b:free`) | HTTP 200, `17` in / `20` out tokens (content empty at `max_tokens=20`); later free calls returned **429** (free-tier rate limit) |
| Canvas renderer | `python scripts/canvas-docs-generator.py --help` | usage printed, exits 0 |

Dependency install notes:
- `canvas-mcp-server` is not a PyPI name; the correct package is **`canvas-mcp`** (provides the binary). Installed cleanly.
- `crawl4ai` + `crawl4ai-setup` installed and completed.
- **`aider-chat` could not be installed** on Python 3.14: `pip`/`pipx` fail building `numpy` (`ModuleNotFoundError: No module named 'distutils'`). Aider is optional and non-blocking.

---

## 3. Canvas report

- Path: `C:\Users\aaini\SupNum-AI-Command\reports\canvas-sample-2026-12-02.html` (**12,924 bytes**)
- Source JSON: `reports/canvas-sample-2026-12-02.json`
- **This is labelled sample data, not real Canvas data.** No Canvas token was provided, so `canvas-mcp-server --test` exits 1 with `CANVAS_API_TOKEN environment variable is required`. The report title and classification field both read `SAMPLE DATA`.

Five-line summary of the rendered sample:
1. 5 active courses, 9 items due in 14 days, 1 overdue.
2. Average grade shown: 84%.
3. Highest risk: Database Systems milestone + quiz on the same day.
4. Secondary risk: Algorithms problem set unopened, worth 10%.
5. Recommended: clear the overdue lab, start the milestone mid-week, reserve a day for the quiz.

Every figure above comes from `scripts/canvas-report.example.json`, not from Canvas — treat it as a rendering proof only.

---

## 4. End-to-end job (real worker)

- Demo repo (public): `https://github.com/AininaCheikh200/supnum-e2e-demo` (branch `main`, 1 commit `demo`)
- Job id: **`job_e919fba2127f6d8e591dfb0c`** (task id `e2e-1`)
- Submitted via `POST /v1/paperclip/invoke` with `execution: {mode: "local", command: ["python","-m","pytest","-q"]}`

Observed result from `GET /v1/paperclip/jobs/job_e919fba2127f6d8e591dfb0c/result`:

```json
{
  "job_id": "job_e919fba2127f6d8e591dfb0c",
  "task_id": "e2e-1",
  "status": "completed",
  "summary": "unassigned job job_e919fba2127f6d8e591dfb0c succeeded; 3 changed file(s)",
  "changed_files": ["README.md", "app.py", "test_app.py"],
  "branch_ref": "supnum/job_e919fba2127f6d8e591dfb0c-1",
  "exit_codes": [0],
  "logs": "\n$ python -m pytest -q\n.  [100%]\r\n1 passed in 0.01s\r\n",
  "usage_metadata": {"execution_mode": "local", "duration_seconds": 3.88}
}
```

The worker leased the job, cloned the repo, ran pytest, and reported completion. The logs contain **`1 passed`**.

**Second worker token was minted** (`label: laptop-2`) and saved locally to `C:\supnum\worker2-token.txt` (gitignored location outside the repo). It is single-use. Instructions are in §7.

---

## 5. What is NOT verified

| Item | Why | Consequence |
|---|---|---|
| Canvas MCP connection / real report | No `CANVAS_API_TOKEN` / `CANVAS_API_URL` | `canvas-lms` left `disabled: true`; sample report is labelled |
| Figma MCP live connection | OAuth needs an interactive `/mcps` sign-in | server is enabled but `mcp list` shows *needs authentication* |
| LiteLLM + OpenHands live | Docker Desktop is installed but WSL2 needs the pending reboot; the policy has no permissive fallback | jobs ran in **local** mode only; `execution_ready=false` on the worker |
| Paid provider calls | Only a free-tier model was exercised; the free tier returned 429 after the first call | no paid model was used; LiteLLM gateway still not deployed |
| Second physical worker | No second laptop available | token + commands prepared, not executed |
| Cross-device LAN reachability | Firewall rule declined by operator | bridge is local-only for now |
| Aider CLI | Python 3.14/numpy build failure | optional; skipped |

---

## 6. Restart everything after a reboot

All runtime scripts live outside the repo in `C:\supnum\runtime` and read secrets from the gitignored `.env`.

```powershell
# 1. Bridge
powershell -NoProfile -ExecutionPolicy Bypass -File C:\supnum\runtime\start-bridge.ps1

# 2. UI (after `npm run build` has run at least once)
powershell -NoProfile -ExecutionPolicy Bypass -File C:\supnum\runtime\start-ui.ps1

# 3. Worker 1
powershell -NoProfile -ExecutionPolicy Bypass -File C:\supnum\runtime\start-worker1.ps1
```

Each script is a foreground process; start each in its own window, or re-launch with `Start-Process ... -WindowStyle Hidden` as during setup. Logs append to `C:\supnum\logs\*.log`.

Quick health check:

```powershell
Invoke-RestMethod http://127.0.0.1:8787/health
Invoke-RestMethod http://127.0.0.1:8787/ready
Invoke-WebRequest http://127.0.0.1:3000 -UseBasicParsing
```

### After the pending reboot (Docker Desktop / WSL2)

Docker Desktop was installed and the `VirtualMachinePlatform` + `Microsoft-Windows-Subsystem-Linux` features were enabled (DISM exit **3010 = reboot required**). After rebooting:

1. Launch **Docker Desktop** once and accept its licence (interactive, one time).
2. Confirm the engine is up: `docker version` and `docker info`.
3. Confirm WSL: `wsl --status` (if missing, run `wsl --install --no-distribution` again — the first attempt hit a transient download error).
4. Restart Worker 1; its capability report should flip to `execution_ready=true`.
5. Deploy the optional integrations:

```powershell
cd C:\Users\aaini\SupNum-AI-Command
docker compose -f compose.yaml -f infra/docker-compose.integrations.yaml --profile llm up -d
docker compose -f compose.yaml -f infra/docker-compose.integrations.yaml --profile agents up -d
Invoke-RestMethod http://127.0.0.1:4000/health/liveliness   # LiteLLM
Invoke-RestMethod http://127.0.0.1:3000/health             # OpenHands (if mapped)
```

Until Docker is running, jobs must use `execution.mode = "local"`.

---

## 7. Enroll more workers and submit jobs

Get the admin token and the `laptop-2` token locally (never paste them into chat or Git):

```powershell
$admin  = (Get-Content C:\Users\aaini\SupNum-AI-Command\.env | Select-String '^SUPNUM_BRIDGE_ADMIN_TOKEN=').Line.Split('=')[1]
$token2 = Get-Content C:\supnum\worker2-token.txt
```

On **laptop 2** (same Wi-Fi, repo cloned, then):

```powershell
cd workers\daemon
python -m pip install -e ".[dev]"
python -m supnum_worker enroll --hub http://192.168.1.39:8787 --token <TOKEN2> `
  --data-dir .\data --allow-insecure-http --write-config
python -m supnum_worker run --data-dir .\data --allow-insecure-http
```

> Note: another device cannot reach `192.168.1.39:8787` until a private-profile firewall rule or Tailscale is added. To do it later (admin PowerShell):
> `New-NetFirewallRule -DisplayName "SUPNUM Bridge 8787" -Direction Inbound -Protocol TCP -LocalPort 8787 -Profile Private -Action Allow`

Mint additional one-time tokens:

```powershell
Invoke-RestMethod http://127.0.0.1:8787/v1/admin/enrollment-tokens -Method Post `
  -Headers @{Authorization="Bearer $admin"} -ContentType 'application/json' `
  -Body '{"label":"laptop-3"}'
```

Submit a job:

```powershell
$body = @{
  task_id = "e2e-2"
  objective = "Clone the demo project and run its tests"
  repository = @{ url = "https://github.com/AininaCheikh200/supnum-e2e-demo.git"; base_ref = "main" }
  execution = @{ mode = "local"; command = @("python","-m","pytest","-q") }
} | ConvertTo-Json -Depth 6

$job = Invoke-RestMethod http://127.0.0.1:8787/v1/paperclip/invoke -Method Post `
  -Headers @{Authorization="Bearer $admin"} -ContentType 'application/json' -Body $body

Invoke-RestMethod "http://127.0.0.1:8787/v1/paperclip/jobs/$($job.job_id)/result" `
  -Headers @{Authorization="Bearer $admin"}
```

---

## 8. API keys the developer still must provide

Required for full functionality (put them in `C:\Users\aaini\SupNum-AI-Command\.env`, never in chat or Git):

| Variable | Purpose | Where to get it |
|---|---|---|
| `OPENROUTER_API_KEY` | free-model calls / real agent work | **provided and verified 2026-12-02** (free tier) |
| `CANVAS_API_URL` | Canvas base URL (canvas-mcp appends `/api/v1`) | your school's Canvas URL |
| `CANVAS_API_TOKEN` | read-only Canvas access | Canvas → Account → Settings → New Access Token |

> **Security:** the OpenRouter key was shared in chat during setup, so treat it as exposed. Rotate it at <https://openrouter.ai/keys> after setup and update `.env`. It is stored only in the gitignored `.env`, never in Git.

Optional fallbacks: `GOOGLE_API_KEY`, `GROQ_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `MISTRAL_API_KEY`, `CEREBRAS_API_KEY`, `HF_TOKEN`, `TAILSCALE_AUTH_KEY`.

Already generated locally (do not re-ask): `SUPNUM_BRIDGE_ADMIN_TOKEN`, `SUPNUM_ENROLLMENT_TOKEN`, `POSTGRES_PASSWORD`, `LITELLM_MASTER_KEY`.

After adding Canvas keys, enable the server and verify:

```powershell
# set CANVAS_API_URL in .env, then in opencode.json set canvas-lms disabled -> false
canvas-mcp-server --test        # must report a successful Canvas connection
opencode mcp list               # canvas-lms should show connected
```

After adding `OPENROUTER_API_KEY`, re-check routing with `POST /v1/models/route`, then ask the `canvas-reporter` agent: *"Build my weekly Canvas report."*

---

## 9. Repo changes made on this branch

- `opencode.json`: added the Playwright MCP server; enabled the Figma remote MCP; fixed the Canvas MCP environment to use `CANVAS_API_URL` (the name `canvas-mcp-server` actually reads) instead of `CANVAS_URL`.
- `.env.example`: documented `CANVAS_API_URL` alongside `CANVAS_URL`.
- `HOST_REPORT.md`: this file.

No secrets, `.env` files, reports, or worker data were staged or committed.
