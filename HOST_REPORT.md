# HOST_REPORT — design-taste update

**Machine:** HP Envy x360 (AHMED_AININA) · Windows 11 Pro 10.0.26300 · Intel Core Ultra 7 155U · 31.4 GB RAM
**Date:** 2026-12-03
**Branch:** `host/design-update-20261203`
**Repo:** `C:\Users\aaini\SupNum-AI-Command` (base `main` @ `40ae3b9`)

No secret values appear in this report or in Git. `.env` stays gitignored and was never staged.

---

## 1. Scope and art direction

Applied the design-taste stack already merged on `main` (`docs/design-stack.md`,
`apps/command-ui/AGENTS.md`, `apps/command-ui/design-system/AESTHETIC.md`).

- **Direction:** *Ops console* (`AESTHETIC.md` §1) — dark navy, teal accent, mono identifiers,
  dense data, soft glow only behind the hero.
- **One system:** colours, spacing, radii and type sizes still come from `app/globals.css`
  tokens / `design-system/tokens.json`. No second token system, no new orchestrator.
- **Model policy:** only IDs present in the live OpenRouter catalog; no forbidden IDs.

## 2. Services after restart

| Component | Evidence |
|---|---|
| Bridge `:8787` | `/health` → `{"status":"ok","service":"supnum-bridge","version":"0.1.0-draft"}` |
| Bridge readiness | `/ready` → `{"status":"ready",...,"checks":{"database":"not_configured"}}` |
| Command UI `:3000` | HTTP 200; `/api/health` → `{"status":"ok","service":"supnum-command-ui","bridge_configured":true,...}` |
| Worker | 1 online, `execution_ready=1` (Docker 29.10.1) |
| OpenHands `127.0.0.1:3001` | `/health` → `"OK"` |
| Containers | bridge (healthy), litellm (healthy), postgres (healthy), openhands (up) |

Only the bridge and UI were restarted; their code changed. Docker services were left running.

## 3. Model catalog and routing (live OpenRouter)

Catalog fetched from `https://openrouter.ai/api/v1/models`: **435 models**.

| ID | Present |
|---|---|
| `google/gemma-4-31b-it:free` | ✅ |
| `google/gemma-4-26b-a4b-it:free` | ✅ |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | ✅ |
| `qwen/qwen3.8-27b` | ✅ |
| `qwen/qwen3-coder-flash` | ✅ |
| `thinkingmachines/inkling` | ✅ |
| `openrouter/free` | ✅ |
| `qwen/qwen3.8-27b:free` | ❌ absent (forbidden, not used) |
| `cohere/north-mini-code:free` | ❌ absent (forbidden, not used) |
| `thinkingmachines/inkling:free` | ❌ absent (forbidden, not used) |

`POST /v1/models/route` with `prefer=design-code`:

```json
{"task_type":"design","alias":"design-code","provider":"openrouter","model":"qwen/qwen3.8-27b","tier":"cheap","reason":"task=design; alias=design-code; 4 healthy candidates","fallbacks":[{"provider":"openrouter","model":"qwen/qwen3-coder-flash","tier":"cheap"},{"provider":"openrouter","model":"google/gemma-4-31b-it:free","tier":"free"},{"provider":"openrouter","model":"openrouter/free","tier":"router"}]}
```

`GET /v1/models/router` → `{"daily_cap":9000,"requests_today":1,"models":{}}`.
`infra/litellm/config.yaml` was left unchanged; it already references verified design IDs.

## 4. Verification (exact output)

| Suite / check | Command | Result |
|---|---|---|
| Contract validation | `python scripts/validate_contracts.py` | `operations: 32 implemented, 0 planned` · **PASS** |
| Bridge tests | `python -m pytest services/bridge/tests -q` | **33 passed** in 2.28s |
| Worker tests | `cd workers/daemon && python -m pytest tests -q` | **129 passed** in 42.23s |
| Worker lint | `cd workers/daemon && python -m ruff check .` | **All checks passed!** |
| UI unit tests | `npm test` | **21 passed** (3 files) |
| UI typecheck | `npm run typecheck` | clean (no output) |
| UI build | `npm run build` | compiled successfully, 13 routes |
| Visual QA | `npm run visual:qa` | **passed: 14 screenshots** |
| Agent definitions | `python -m pytest packages/agent-definitions/tests -q` | **7 passed** |

## 5. Visual QA — two real bugs fixed

First run failed 14/14 with `page.goto: Timeout 20000ms exceeded ... waiting until "networkidle"`.
Cause: the dashboard keeps a live connection open, so `networkidle` never settles.

1. `apps/command-ui/scripts/visual-qa.mjs` now waits for `load`, then lets hydration finish.
2. `apps/command-ui/lib/bridge.tsx` opened an `EventSource` against
   `/v1/system/events`, which is a JSON list endpoint. Chrome logged
   `EventSource's response has a MIME type ("application/json") ...`. Replaced the
   dead SSE client with a 10 s JSON poll of the same endpoint that bumps the UI
   revision when a new event id appears.

After the fixes: **Visual QA passed: 14 screenshots** in
`apps/command-ui/artifacts/visual-qa` (desktop 1440×900, mobile 390×844, all seven routes).
The artifacts folder is gitignored; screenshots remain on disk as evidence.

## 6. Worker execution

Submitted a fresh Paperclip job after the restart:
`job_b85279f5ac67815c9555070d` → **completed**, `exit_codes: [0]`,
`execution_mode: "local"`, duration 2.225 s, log:
`supnum worker local execution ok`.

The local execution path is proven end to end. The OpenHands path is still **unproven**:
free models return an empty agent message, so those jobs time out and fall back locally.
Proving it needs a capable paid model (approval required).

## 7. MCP status

| Server | Status |
|---|---|
| Playwright | **Available** — used by `visual:qa` and the in-app browser; 14/14 pass |
| Canvas LMS | **Disabled** — no `CANVAS_URL` / `CANVAS_API_TOKEN` in the environment |
| Figma | **Disabled** — remote OAuth must be completed in the MCP UI; not attempted from a shell |

## 8. Known limitations / next steps

- `/ready` reports `database: not_configured`; the bridge runs on SQLite at
  `C:\supnum\data\bridge.db`. Not changed in this update.
- Bridge `ruff` still reports 84 pre-existing `B008` (FastAPI `Depends()` defaults).
  CI only gates `ruff` in `workers/daemon`, which is clean.
- No paid model was called. The design route previews `qwen/qwen3.8-27b` but runtime
  execution still uses free aliases.
- OpenRouter free tier can return 429; rotate the key if that recurs.
