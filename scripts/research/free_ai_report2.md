# Free / Trial AI — Second Pass

## https://console.groq.com/docs/rate-limits (ok=True)
- Rate limits apply at the organization level, not individual users.
- **Example:** Let's say your RPM = 50 and your TPM = 200K.
- ### [Input and Output Token Rate Limits (ITPM / OTPM)](https://console.groq.com/docs/rate-limits#input-and-output-token-rate-limits-itpm--otpm)
In addition to the combined TPM limit, some organizations are also subject to separate per-minute limits on input tokens (ITPM) and output tokens (OTPM).
- For example, an OTPM limit caps how many completion tokens your organization can generate per minute, regardless of how many input tokens are sent.
- If these limits are configured on your account, you'll see your TPM value on the [Limits page](https://console.groq.com/settings/limits) — hover over it to see the **"X in / Y out"** breakdown.
- If no breakdown appears, your organization has a single combined TPM cap with no separate input/output limits.
- ## [Rate Limits](https://console.groq.com/docs/rate-limits#rate-limits)
The following is a high level summary and there may be exceptions to these limits.
- You can view the current, exact rate limits for your organization on the [limits page](https://console.groq.com/settings/limits) in your account settings.
- **Need higher rate limits?** Upgrade to [Developer plan](https://console.groq.com/settings/billing/plans) to access higher limits, [Batch](https://console.groq.com/docs/batch) and [Flex](https://console.groq.com/docs/flex-processing) processing, and more.
- **Note** : `retry-after` is only set if you hit the rate limit and status code 429 is returned.

## https://console.groq.com/docs/models (ok=True)

## https://docs.github.com/en/github-models/use-github-models/prototyping-with-ai-models (ok=True)
- [GitHub Docs](https://docs.github.com/en)


Select your plan:
Free, Pro, & Team
Search or ask Copilot/
Menu
English
[Sign up](https://github.com/signup?ref_cta=Sign+up&ref_loc=docs+header&ref_page=docs)
Collapse sidebar
Expand sidebar
  1.
- All Docs are open source.

## https://docs.github.com/en/github-models/use-github-models/rate-limits-for-ai-models (ok=True)

## https://ai.google.dev/gemini-api/docs/models (ok=True)

## https://aistudio.google.com/llms.txt (ok=True)
- - [Plans and access — Google AI plans](https://aistudio.google.com/docs/google-ai-plans.md): Use your Google AI subscription plan in Google AI Studio and claim monthly Gemini API credits directly in AI Studio.
- - [Rate limits](https://aistudio.google.com/docs/rate-limits.md): Understand request quotas, token limits, and rate limits for the Gemini API.
- - [Project and account verification](https://aistudio.google.com/docs/verification.md): Verify your Google Cloud project or Google Account with a mobile device to use the Gemini API free tier and Google AI Studio.

## https://docs.mistral.ai/getting-started/models/models_overview/ (ok=True)

## https://api-docs.deepseek.com/quick_start/pricing (ok=True)
- (3) For more details on concurrency limits, please refer to [Rate Limit & Isolation](https://api-docs.deepseek.com/quick_start/rate_limit/).
- | Item  | Unit  | Price  |  
| --- | --- | --- |  
| Search API (text)  | Per 1,000 successful requests  | $0.75  |  
| Fetch API  | Per 1,000 successful requests  | $0.75  |  
For the billing rules, see [Search & Fetch](https://api-docs.deepseek.com/guides/search/).

## https://platform.moonshot.ai/docs/pricing/chat (ok=True)
- File-related APIs (file content extraction and file storage) are **temporarily free** : uploading and extracting a document alone incurs no file API charges.
- File-related APIs (file content extraction and file storage) are `,_jsx(_components.strong,{children:`temporarily free`}),`: uploading and extracting a document alone incurs no file API charges.

## https://docs.z.ai/guides/overview/pricing (ok=True)
- | Model  | Price  |  
| --- | --- |  
| CogView-4  | $0.01  |  
###  [](https://docs.z.ai/guides/overview/pricing#video-generation-models)Video Generation Models
Prices per video.
- | Model  | Price  |  
| --- | --- |  
| CogVideoX-3  | $0.2  |  
###  [](https://docs.z.ai/guides/overview/pricing#audio-models)Audio Models  
| Model  | Price  |  
| --- | --- |  
| GLM-ASR-2512  | $0.03 / MTok (equivalent to approximately $0.0024/minute)  |  
Was this page helpful?

## https://inference-docs.cerebras.ai/models/overview (ok=True)
- You can use models available with Cerebras Shared Inference on the Free Trial and Pay as You Go tiers, subject to [rate limits](https://inference-docs.cerebras.ai/support/rate-limits) and [pricing](https://inference-docs.cerebras.ai/support/pricing).
- We host a variety of open-source models from the community.

## https://www.alibabacloud.com/help/en/model-studio/model-pricing (ok=True)

## https://api-docs.deepinfra.com/ (ok=False)

## https://docs.together.ai/docs/serverless-models (ok=True)
- For rate limits and pricing, see the [Serverless overview](https://docs.together.ai/docs/serverless/overview).
- Calling image models requires a positive credit balance.
- At $0.04 per megapixel, a 1024×1024 image (1.05 MP) costs about $0.042, while a 4096×4096 image (16.8 MP) costs about $0.67.
- The catalog above quotes the 1K and 2K estimate of about $0.134 per image.
- At 4K it is about $0.24 per image.
- For model-specific rate limits, see [Rate limits](https://docs.together.ai/docs/serverless/rate-limits).

## https://openrouter.ai/docs/api-reference/limits (ok=True)
- Suggestions
How do I use the best free models in OpenRouter?How do I get started using decision models like Jev?
- We do however have different rate limits for different models, so you can share the load that way if you do run into issues.
- (current UTC month)

    byok_usage: float  # Same for external BYOK usage
    byok_usage_daily: float
    byok_usage_weekly: float
    byok_usage_monthly: float

    is_free_tier: bool  # Whether the user has paid for credits before

    free_model_daily_requests: FreeModelDailyRequests
    # rate_limit: { ...
- **Account balance** , your available credits across the account.
- If your account has a negative credit balance, you may see  errors, including for free models.
- Adding credits to put your balance above zero allows you to use those models again.
- **Per-key credit limits** , an optional spending cap configured on an individual API key.
- The total that can be held at once is your in-flight spending budget: a fraction of your current credit balance, up to a fixed ceiling.
- * `"reason": "weight_exceeds_budget"` with `"limit_source": "openrouter_credits"`: this single request’s estimated cost is larger than your whole budget, so retrying will not help.
- Lower `max_tokens` or the prompt size, or add credits.
- ```
{
  "error": {
    "code": 402,
    "message": "This request would exceed your available credits given your current in-flight requests.
- Retry after in-flight requests settle, or add credits.",
    "metadata": {
      "reason": "in_flight_budget_exhausted",
      "limit_source": "openrouter_in_flight_budget",
      "remedy_hint": "Retry after your in-flight requests settle (see the Retry-After header).
- Adding credits at https://openrouter.ai/settings/credits raises your in-flight budget, up to a capped ceiling."
    }
  }
}

```

The budget applies to prepaid accounts spending their own credits, and only to a subset of them: accounts whose balance is below a threshold, and, while the mechanism is being rolled out, newer accounts without an established spending history.
- It does not apply to requests to free models, to requests served entirely with your own provider keys (see [BYOK](https://openrouter.ai/docs/guides/overview/auth/byok)) that use no paid plugins, or to enterprise, paid-subscription, or invoice-billed accounts.
- `openrouter_key_limit` means the API key’s credit limit is exhausted.
- `openrouter_credits` means your balance cannot cover the request, or the single request is too expensive for your in-flight budget.
- * **Add credits** to bring your account balance above zero, or to raise your in-flight spending budget.
- * **Check per-key limits.** If `limit_remaining` on the key is exhausted, raise the key’s credit limit or wait for it to reset (see `limit_reset`).
- ##  [](https://openrouter.ai/docs/api_reference/limits#rate-limits)Rate limits
Rate limits govern how many requests you can make.
- There are a few rate limits that apply to certain types of requests, regardless of account status:
  1.
- Accounts and endpoints exempt from free-model limits, and BYOK requests, are not gated by it, so `remaining` reflects the tier policy rather than an enforced ceiling for them.
- The `limit` tier is selected by all-time credits purchased, independently of `is_free_tier`.
- To absorb rounding and top-up fees, the higher daily ceiling is granted starting one credit below the table’s threshold (currently  credits); an account that has purchased fewer credits than that reports `is_free_tier: false` together with the lower daily ceiling.
- The limit is 10,000 requests per day by default, and it resets at 00:00 UTC.
- * Reading keys, usage, or credits doesn’t count toward it.
- **OpenRouter** , when you hit one of the platform limits above (free-model requests per minute or per day, key-management requests per day, per-IP burst limits, or DDoS protection).
- **The upstream provider** , when the provider serving your request is rate limiting or at capacity.
- When OpenRouter itself returns a  error for a free-model or key-management limit, the error response carries `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset` headers describing the limit that was hit.
- To monitor your remaining free-model daily quota before hitting a limit, call `GET /api/v1/key` as shown above.
- To resolve  errors:
  * **Retry with exponential backoff.** Rate limits are transient; wait and retry rather than immediately re-sending.

## https://platform.openai.com/docs/pricing (ok=True)
