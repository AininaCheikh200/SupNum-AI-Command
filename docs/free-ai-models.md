# Free & Trial AI Models for Nuit de l'Info

Verified 2026-12-01 by crawling provider pages (crawl4ai + HTTP) and querying the
OpenRouter catalog API live. Re-verify quotas before the event — providers change
them often.

## TL;DR — ranked shortlist

| Rank | Provider | What you get free | Best for | Credit card? |
|---|---|---|---|---|
| 1 | **OpenRouter** free models | 14 `:free` models; free-model limit **10,000 requests/day** (resets 00:00 UTC) | One key, many models, no card | No |
| 2 | **Google AI Studio (Gemini)** | Free tier with RPM/RPD quotas; several models priced "Free of charge"; mobile verification required | Strong reasoning + vision | No |
| 3 | **Groq** | Free tier with org-level RPM/TPM; very fast open-model inference | Fast coding loops | No |
| 4 | **GitHub Models** | Free with a GitHub account, rate-limited playground/API for popular models | Zero-setup GPT/Llama access | No |
| 5 | **Cloudflare Workers AI** | **10,000 Neurons/day** on the Workers Free plan | Edge inference, small models | No |
| 6 | **Cerebras** | Free Trial tier + one-time **$5 promo credit** (30 days, payment method) | Very fast Llama/Qwen | Yes (for promo) |
| 7 | **Mistral** | Free plan; students get Pro for **$5.99/mo** (normally $14.99) | EU models, code chat | No |
| 8 | **Hugging Face** | Monthly inference credits on PRO/Team; PAYG beyond | Open models, experiments | No for free tier |
| 9 | **Fireworks / Together / DeepInfra** | Promo credits and occasional free models | Cheap production inference | Sometimes |
| 10 | **OpenAI / Anthropic** | No meaningful free API; education plans and plan-bundled API credits | Frontier quality when budget allows | Yes |

## OpenRouter free models (live catalog, 2026-12-01)

All are `$0` prompt and completion. Context and capabilities from the API:

| Model ID | Context | Tools | Vision |
|---|---|---|---|
| `particle-ai/particle-1:free` | 1,048,576 | yes | yes |
| `baidu/ernie-5.5-flash-preview:free` | 1,024,000 | yes | — |
| `scaledown/toolcall:free` | 1,000,000 | yes | — |
| `nvidia/nemotron-3.5-super-vl:free` | 1,000,000 | yes | yes |
| `nvidia/nemotron-3.5-lightning:free` | 1,000,000 | yes | — |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | 1,000,000 | yes | — |
| `google/gemma-4-26b-a4b-it:free` | 262,144 | yes | yes |
| `google/gemma-4-31b-it:free` | 262,144 | yes | yes |
| `liquid/lfm-3-1.7b:free` | 262,144 | yes | — |
| `recursive/flint-v1.0:free` | 262,144 | yes | — |
| `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | 256,000 | yes | yes |
| `openrouter/free` (router) | 200,000 | yes | yes |

Notes
- Free-model requests are **not** subject to the in-flight budget, so a zero
  balance still works.
- Free models are rate-limited per minute and per day; the daily cap defaults to
  **10,000 requests/day** (see `GET /api/v1/key` for `free_model_daily_requests`).
- `openrouter/free` picks a random free model and filters for the requested
  features — a good default when a specific model is rate-limited.

## Cheapest capable paid models (for when free tiers run dry)

Prices per 1M tokens, from the live OpenRouter catalog:

| Model | Prompt | Completion | Context |
|---|---|---|---|
| `upstage/solar-mini-4-5` | $0.010 | $0.040 | 524k |
| `deepseek/deepseek-v4.1-flash-1017` | $0.020 | $0.200 | 1.05M |
| `inclusionai/ling-3.0-flash` | $0.021 | $0.063 | 262k |
| `openai/gpt-oss-20b:batch` | $0.024 | $0.112 | 131k |
| `openai/gpt-5-nano:batch` | $0.025 | $0.200 | 400k |
| `mistralai/mistral-nemo` | $0.029 | $0.030 | 131k |
| `qwen/qwen3.7-flash` | $0.030 | $0.130 | 1M |
| `amazon/nova-micro-v1` | $0.035 | $0.140 | 128k |
| `z-ai/glm-5.3-flash` | $0.036 | $0.082 | 1.05M |

## Trial credits (verify at signup)

- **Google Cloud**: $300 free trial credit, usable for Gemini via Vertex AI.
- **Azure**: $200 free credit, usable for Azure OpenAI models.
- **AWS**: startup/student credits; Bedrock hosts Claude, Llama, Mistral.
- **Cerebras**: $5 one-time promo (30 days) with a payment method.
- **Anthropic**: education plan; API credits bundled with Max/Ultra plans.
- **OpenAI**: API credits bundled with Business plans; no free API tier.
- **Fireworks**: periodic free-model promos (e.g. a 30B model free for a month).

## How to plug this into SUPNUM

1. Get an OpenRouter key (no card) → `OPENROUTER_API_KEY`.
2. Point LiteLLM at OpenRouter and map the five aliases in
   `packages/agent-definitions/model-aliases.json`.
3. Keep a Google AI Studio key as the second fallback.
4. Set a global daily budget and per-agent virtual keys in LiteLLM.
5. Never put provider keys on worker machines — workers call the hub only.

Example LiteLLM config fragment:

```yaml
model_list:
  - model_name: reasoning-strong
    litellm_params: { model: openrouter/particle-ai/particle-1:free, api_key: os.environ/OPENROUTER_API_KEY }
  - model_name: coding-fast
    litellm_params: { model: openrouter/deepseek/deepseek-v4.1-flash-1017, api_key: os.environ/OPENROUTER_API_KEY }
  - model_name: review-independent
    litellm_params: { model: openrouter/baidu/ernie-5.5-flash-preview:free, api_key: os.environ/OPENROUTER_API_KEY }
  - model_name: vision-design
    litellm_params: { model: openrouter/google/gemma-4-31b-it:free, api_key: os.environ/OPENROUTER_API_KEY }
  - model_name: low-cost-general
    litellm_params: { model: openrouter/liquid/lfm-3-1.7b:free, api_key: os.environ/OPENROUTER_API_KEY }
```

## Fixtures to validate the pipeline without a key

The bridge and worker already support a local execution mode. Use it to prove
the loop on stage even if every provider is down:

```json
{
  "task_id": "demo-1",
  "objective": "Prove the command loop",
  "execution": { "mode": "local", "command": ["python", "-c", "print('ok')"] }
}
```

## Figma MCP cost (verified)

Figma's MCP server is **free to use but rate-limited by plan**:

| Seat / plan | Tool calls |
|---|---|
| Starter (free), View/Collab | **20 per month** |
| Full/Dev on Professional, Organization, Enterprise | 200/day, 10–20/min |
| Education plan (Full/Dev) | **200/day, 10/min** |

Students can get Figma's Education plan free, which raises the MCP limit from
20/month to 200/day. The remote server (`https://mcp.figma.com/mcp`) needs no
desktop app; the desktop server requires a Dev/Full seat on a paid/Education
plan. Writing to canvas requires edit access to the file.

## Open-source tools: license, value, verdict

Only adopt what earns its weight during a two-day event.

| Tool | License | Use | Value for SUPNUM | Verdict |
|---|---|---|---|---|
| **Aider** | Apache-2.0 | Git-native CLI pair-programmer | Human teams can code faster on the side; not needed in the runtime | Optional, use locally |
| **OpenHands** | MIT | Coding-agent runtime | **Core**: executes tasks in isolation on workers | **Adopt** (integrated) |
| **LiteLLM** | MIT | Model gateway, aliases, budgets | **Core**: one API for 5 aliases, virtual keys, spend caps | **Adopt** (planned) |
| **Cline** | Apache-2.0 | VS Code agent | Good for human devs, not the distributed runtime | Optional, IDE only |
| **Continue** | Apache-2.0 | IDE agent, local models | Privacy-friendly fallback for devs | Optional, IDE only |
| **Playwright** | Apache-2.0 | Browser e2e | **Core**: proves the UI works | **Adopt** (configured) |
| **crawl4ai** | Apache-2.0 | Research crawler | Used to verify provider pricing/limits | **Adopt for research** |
| **Mermaid** | MIT | Diagrams from text | **Core** for generated reports and architecture docs | **Adopt** (in docs gen) |
| **WeasyPrint** | BSD-3 | HTML → PDF | Turns the report canvas into a PDF judges can read | **Adopt** (optional dep) |
| **shadcn/ui** | MIT | Accessible React components | Speeds up a polished UI without inventing a11y | **Adopt selectively** |
| **Storybook** | MIT | Component workshop | Nice for design review; adds build weight | Optional |
| **Chromatic** | SaaS (free tier) | Visual regression | Only if you have Storybook + time | Optional |
| **Tailscale** | BSD-3 | Private mesh VPN | **Core**: workers reach the hub over any network, no public ports | **Adopt** (strongly) |
| **Caddy** | Apache-2.0 | TLS reverse proxy | Private HTTPS for the UI/bridge on the LAN | **Adopt if TLS needed** |
| **Gitleaks** | MIT | Secret scanning | Prevents a key leak in a public repo | **Adopt in CI** |
| **Trivy** | Apache-2.0 | Container scanning | Catches vulnerable base images | **Adopt in CI** |
| **Ruff** | MIT | Python lint/format | **Core**: already enforcing quality | **Adopt** (in use) |
| **Vitest** | MIT | Unit tests | **Core**: UI logic tests | **Adopt** (in use) |

Rule of thumb: adopt a tool only if it removes a real risk (security, contract
drift, recovery) or saves more time than its setup cost. Storybook/Chromatic are
the first to cut when time is short.

## Does the "Canvas" report generator connect to Canvas?

**No.** `scripts/canvas-docs-generator.py` is an offline document renderer: it
takes JSON + Jinja2 templates and writes standalone HTML, PDF (WeasyPrint) or
Markdown with Mermaid diagrams. It does **not** call Canvas LMS, Figma, Notion or
any cloud service, and needs no account or network.

- **"Canvas" here means a report canvas** (a designed page), not Canvas LMS.
- Output is a single HTML file — open it in any browser, print to PDF, attach it
  to a submission, or host it statically.
- If you do need Canvas LMS, the compatible route is **IMS Common Cartridge**
  export (`.imscc` zip). That is a separate exporter and is **not implemented**;
  it is only worth building if the competition explicitly requires Canvas LMS.

## How the router picks a model (speed-aware)

`services/bridge/app/core/model_router.py` is the "model that chooses the model":

1. **Classify** the objective into `planning | code | review | design | docs | general`.
2. **Map** the task to an alias (`reasoning-strong`, `coding-fast`, ...).
3. **Choose** the first healthy model in a ranked ladder (free first).
4. **Learn**: EWMA latency per model; the fastest healthy candidate wins.
5. **Protect**: failed models enter exponential cooldown (90 s → 30 min).
6. **Budget**: a daily request cap; over budget it prefers free tiers and says so.

Preview it with `POST /v1/models/route`; inspect health with `GET /v1/models/router`.
Paperclip invocations with `"model_alias": "auto"` use it automatically, and the
decision is stored in the job payload and returned in the invoke response.

### Optional learned router: Jev / Pareto

OpenRouter exposes two *routers* that pick the underlying model per request:

- **`typesafe/jev-router`** — “Jev Router picks the best model and reasoning
  effort for each request… TypeSafe's first System One model”, 1M context,
  millisecond-scale routing.
- **`openrouter/pareto-code`** — a coding shortlist ranked by Artificial
  Analysis coding percentiles; set `min_coding_score` via the Pareto plugin.
- **`openrouter/auto-code`** — OpenRouter's coding router.

They are wired as the `router-model` alias in `model-aliases.json`, the bridge
ladder and `infra/litellm/config.yaml`. Use one of:

```bash
# Per job
{"objective": "...", "model_alias": "router-model"}

# Global: delegate every auto-routing decision to Jev
SUPNUM_ROUTER_MODE=jev
```

Trade-off: Jev adds one network hop (still fast) and uses a paid router credit;
the local heuristic is free and ~0 ms. Default stays heuristic; switch to `jev`
if you want a learned decision and have credits.

## Design & frontend models (verified 2026-12-02)

| Model | ID | Price | Use |
|---|---|---|---|
| Gemma 4 31B | `google/gemma-4-31b-it:free` | free | Vision critique, 262k ctx |
| Gemma 4 26B A4B | `google/gemma-4-26b-a4b-it:free` | free | Faster vision fallback |
| Nemotron 3 Ultra 550B | `nvidia/nemotron-3-ultra-550b-a55b:free` | free | 1M ctx design spec/architecture |
| Qwen3.8 27B | `qwen/qwen3.8-27b` | paid-cheap | React/JSX implementation |
| Qwen3 Coder Flash | `qwen/qwen3-coder-flash` | paid-cheap | Fast code edits |
| Free router | `openrouter/free` | free | Never-stall fallback |

**Important:** `qwen/qwen3.8-27b:free`, `cohere/north-mini-code:free` and
`thinkingmachines/inkling:free` do **not** exist in the live catalog. Do not use
those IDs. Verify any model with `GET https://openrouter.ai/api/v1/models`.

New alias `design-code` = Qwen3.8 27B → Qwen3 Coder Flash → Gemma 4 31B free →
`openrouter/free`. Design spec uses `reasoning-strong`; screenshot critique uses
`vision-design`. See `docs/design-stack.md` for the full taste/registries/motion
setup and the visual finish gate (`npm run visual:qa`).

## Related docs

- `docs/design-stack.md` — design models, taste skills, UI registries, motion, visual QA
- `docs/education-plans.md` — free student plans/credits (GitHub Pack, Azure $100, Figma Education, Copilot Student, …)
- `docs/open-source-agents.md` — GitHub sweep of agent frameworks and MCP servers, with verdicts
- `docs/networking-and-resilience.md` — same-Wi-Fi/Tailscale/offline worker setup and outage playbook

## Caveats

- Free tiers change without notice; the numbers above are snapshots.
- Do not assume a model name maps to an available API ID — list the catalog.
- Never commit keys; rotate them after the event.
- Label estimated costs as estimates; do not claim exact accounting.
