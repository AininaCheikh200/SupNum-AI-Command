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

## Open-source tools worth using

| Tool | License | Use |
|---|---|---|
| Aider | Apache-2.0 | CLI pair-programmer, git-native |
| OpenHands | MIT | coding agent runtime (already integrated) |
| LiteLLM | MIT | model gateway (already planned) |
| Cline / Continue | Apache-2.0 | IDE agents for humans |
| Playwright | Apache-2.0 | e2e tests (already used) |
| crawl4ai | Apache-2.0 | research crawler (used for this report) |
| InstaPy? no | — | — |
| Mermaid | MIT | diagrams in generated docs |
| WeasyPrint | BSD-3 | PDF export for reports |
| shadcn/ui | MIT | accessible React components |
| Storybook | MIT | component workshop + visual review |
| Chromatic (free tier) | SaaS | visual regression (optional) |
| Tailscale | BSD-3 | private networking |
| Caddy | Apache-2.0 | private TLS reverse proxy |
| Gitleaks | MIT | secret scanning in CI |
| Trivy | Apache-2.0 | container vulnerability scan |
| Ruff | MIT | Python lint/format (used) |
| Vitest | MIT | unit tests (used) |

## Caveats

- Free tiers change without notice; the numbers above are snapshots.
- Do not assume a model name maps to an available API ID — list the catalog.
- Never commit keys; rotate them after the event.
- Label estimated costs as estimates; do not claim exact accounting.
