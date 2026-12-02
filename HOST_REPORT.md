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
| Worker 1 (this laptop) | **Running, idle, execution-ready** | `w_a980c57b513864adf4f0bf0c`, data `C:\supnum\worker1`; Docker 29.10.1; logs `C:\supnum\logs\worker1.log` |
| Playwright MCP | **Connected** | `opencode mcp list` → `✓ playwright connected` |
| Figma MCP | **Connected** | `opencode mcp list` → `✓ figma connected`; OAuth completed via `/mcps` |
| Canvas LMS MCP | **Installed, disabled** | `canvas-mcp-1.19.0`; needs `CANVAS_API_URL` + `CANVAS_API_TOKEN` |
| Docker Desktop | **Running** | engine 29.10.1; WSL2 default distro `docker-desktop` (version 2) |
| LiteLLM gateway | **Running, healthy** | internal only; `http://litellm:4000` on the compose network (no host port) |
| OpenHands runtime | **Running** | `http://127.0.0.1:3001` (loopback only); sandbox runtime image still pulling |
| Tailscale | **Not installed** | optional; local-only networking chosen |

Ports 8787 and 3000 are occupied by our own services. LiteLLM publishes **no host port** by design, so `127.0.0.1:4000` is not reachable from the host; query it inside the compose network. OpenHands is mapped to **loopback only** (`127.0.0.1:3001`). Bridge and UI are bound to the machine; **no firewall rule was added** and no router port forwarding exists, so they are not exposed to other LAN devices yet.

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
| LiteLLM liveness | `docker exec … /health/liveliness` | **200 OK**, container `healthy` |
| LiteLLM alias call | `POST /v1/chat/completions` `model=low-cost-general` | reply **`SUPNUM OK`**, `cost=0` (free model) |
| OpenHands liveness | `GET http://127.0.0.1:3001/health` | **`OK`** |
| OpenHands via worker | paperclip jobs `job_6ec03f3bb4fd900c75b4c890`, `job_4851bf26861d6a620d811f75` | OpenHands conversation + sandbox **started**; free model produced no usable action, so the job timed out and ran via **local-fallback** (now labelled correctly) — see §5a |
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
| Figma MCP live connection | — | **now connected** (`✓ figma connected`); no design was read or written yet |
| LiteLLM + OpenHands live | LiteLLM is healthy and served a real call; OpenHands is up but its sandbox runtime image was still pulling | no OpenHands-executed job yet; earlier E2E used **local** mode |
| Paid provider calls | Only a free-tier model was exercised; the free tier returned 429 after the first call | no paid model was used; LiteLLM gateway still not deployed |
| Second physical worker | No second laptop available | token + commands prepared, not executed |
| Cross-device LAN reachability | Firewall rule declined by operator | bridge is local-only for now |
| Aider CLI | Python 3.14/numpy build failure | optional; skipped |

### 5a. Docker / LiteLLM / OpenHands — what actually happened

- **Docker Desktop** engine `29.10.1` is running; WSL2 default distro `docker-desktop` (v2).
- **Compose fixes required to boot** (committed on this branch):
  1. `infra/docker-compose.integrations.yaml` mounted `./litellm/config.yaml`, which Compose resolved against the repo root and created as an **empty directory** → LiteLLM crashed with `IsADirectoryError: '/app/config.yaml'`. Changed to `./infra/litellm/config.yaml`.
  2. LiteLLM exits when `DATABASE_URL` is missing, so a `litellm` database was created in the compose Postgres and `LITELLM_DATABASE_URL` added to `.env` (gitignored).
  3. OpenHands publishes no host port, so the host worker could not reach it. Added a **loopback-only** `127.0.0.1:3001:3000` mapping (never LAN/public).
- **LiteLLM** is healthy and served a real free-tier completion:
  `model=low-cost-general`, reply `SUPNUM OK`, `cost=0`, `24` prompt + `51` completion tokens.
- **Full OpenHands job run: infrastructure verified, task execution not.** With the pinned runtime image, the chain works up to a live agent:
  - worker creates the conversation (`initial_user_msg`, HTTP 200),
  - OpenHands starts a sandbox container `openhands-runtime-<conversation-id>`,
  - conversation status goes `STARTING` → `RUNNING` (`STATUS$READY`),
  - the adapter polls until its time limit, then falls back.
  What failed is the model step: with the free `low-cost-general`/`coding-fast` aliases the agent emitted an **empty message** and never called a tool, so the job ran out its time limit and the local fallback executed `pytest --collect-only`. Real evidence:
  - `job_6ec03f3bb4fd900c75b4c890` — 906 s, `Mode: openhands`, status succeeded **via fallback**
  - `job_4851bf26861d6a620d811f75` — 95 s, `Mode: local-fallback`, `execution_mode: local-fallback`
  No paid model was used. A capable (paid or higher-quota) model is required before an OpenHands-authored change can be demonstrated.
- **Lease renewal was broken and is fixed.** The bridge's `POST /v1/workers/jobs/{id}/renew` returned `JobActionResponse` without `lease_expires_at`, so the worker logged `lease renewal did not return lease_expires_at` every cycle; it also rotated the lease token unnecessarily. The endpoint now extends the existing lease and returns `lease_expires_at`. Verified live: `Renewed lease for job job_6ec03f3bb4fd900c75b4c890 until …`.
- **Settings were lost on container recreate.** OpenHands stores settings under `FILE_STORE_PATH=/.openhands`, but the volume was mounted at `/home/openhands/.openhands`. Mount corrected to `/.openhands`; settings now survive restarts.
- **OpenHands/runtime images pinned** (`openhands:0.59.0`, `runtime:0.59.0-nikolaik`); the floating `latest` runtime image has a different entrypoint (`micromamba` vs `miniforge3`) and fails to boot the sandbox.
- **Fallback was mislabelled.** The bridge used to report every `mode=openhands` job as `execution_mode: openhands` even when the local fallback ran it. The worker now reports `openhands` or `local-fallback` truthfully (verified on `job_4851bf26861d6a620d811f75`).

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

### Docker Desktop / WSL2 (completed)

Docker Desktop is installed and running (engine `29.10.1`); the `VirtualMachinePlatform` + `Microsoft-Windows-Subsystem-Linux` features were enabled and the machine rebooted. `wsl --status` reports default distro `docker-desktop` (v2). To bring the stack back up:

```powershell
# Docker Desktop must be running first
cd C:\Users\aaini\SupNum-AI-Command
docker compose -f compose.yaml -f infra/docker-compose.integrations.yaml --profile llm --profile agents up -d
docker ps
docker exec supnum-ai-command-integrations-litellm-1 python -c "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:4000/health/liveliness').read().decode())"
Invoke-RestMethod http://127.0.0.1:3001/health   # OpenHands (loopback only)
```

If the `litellm` database is ever missing: `docker exec -e PGPASSWORD=$env:POSTGRES_PASSWORD supnum-ai-command-integrations-postgres-1 psql -U supnum -d postgres -c "CREATE DATABASE litellm"`.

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
- `infra/docker-compose.integrations.yaml`: fixed the LiteLLM config mount path (`./infra/litellm/config.yaml`); added a loopback-only OpenHands port (`127.0.0.1:3001:3000`).
- `compose.yaml`: replaced the bridge healthcheck's `wget` (absent from the slim image) with a Python `urllib` probe, so the container reports healthy.
- `HOST_REPORT.md`: this file.

No secrets, `.env` files, reports, or worker data were staged or committed.
