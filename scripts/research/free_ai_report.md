# Free / Trial AI Model Research Report

Sources crawled: 20

## https://ai.google.dev/gemini-api/docs/pricing
source=httpx ok=True status=200
- {% card-grid %} {% card title=&quot;Free&quot; %} For developers and small projects getting started with the Gemini API.
- {% callout type=&quot;note&quot; %} Gemini 4 Carbon is not available on the Free tier.
- {% /callout %} {% tabs %} {% tab title=&quot;Standard&quot; %} {% table %} * Feature * Free Tier * Paid Tier, per 1M tokens in USD --- * Input price * Not available * $2.00 through November 30, 2026.
- --- * Grounding with Google Search{% sup %}*{% /sup %} * Not available * 5,000 free search requests per month (shared across all Gemini 3 and newer models), then $14 per 1,000 requests (subject to a [daily cap](/docs/pricing#pricing-for-tools) of 1,500 requests per day).
- --- * Grounding with Google Maps * Not available * 5,000 requests per month (free, shared across all Gemini 3 and newer models), then $14 / 1,000 search queries.
- {% /tab %} {% tab title=&quot;Batch&quot; %} {% table %} * Feature * Free Tier * Paid Tier, per 1M tokens in USD --- * Input price * Not available * $1.00 through November 30, 2026.
- --- * Used to improve our products * Not available * [No](/docs/terms) {% /table %} {% /tab %} {% tab title=&quot;Flex&quot; %} {% table %} * Feature * Free Tier * Paid Tier, per 1M tokens in USD --- * Input price * Not available * $1.00 through November 30, 2026.
- {% callout type=&quot;note&quot; %} Gemini 4 Argon is not available on the Free tier.
- {% /callout %} {% table %} * Feature * Free Tier * Paid Tier, per 1M tokens in USD{% sup %}*{% /sup %} --- * Input price * Not available * $1.00 --- * Output price (including thinking tokens) * Not available * $5.00 --- * Context caching price * Not available * $0.05 Implicit caching only (explicit caching is not supported).
- {% callout type=&quot;note&quot; %} Gemini 4 Neon is not available on the Free tier.
- {% tabs %} {% tab title=&quot;Standard&quot; %} {% table %} * Feature * Free Tier * Paid Tier, per 1M tokens in USD --- * Input price * Free of charge * $0.75 through December 31, 2026.
- --- * Output price (including thinking tokens) * Free of charge * $3.75 through December 31, 2026.
- --- * Context caching price * Free of charge * $0.075 through December 31, 2026.
- $0.50 / 1,000,000 tokens per hour (storage price) through December 31, 2026.
- $1.00 / 1,000,000 tokens per hour (storage price) starting January 1, 2027.
- --- * Grounding with Google Search * Not available * 5,000 free search requests per month (shared across all Gemini 3 and newer models), then $14 per 1,000 requests (subject to a [daily cap](/docs/pricing#pricing-for-tools) of 1,500 requests per day).
- --- * Used to improve our products * [Yes](/docs/terms) * [No](/docs/terms) {% /table %} {% /tab %} {% tab title=&quot;Batch&quot; %} {% table %} * Feature * Free Tier * Paid Tier, per 1M tokens in USD --- * Input price * Not available * $0.375 through December 31, 2026.
- --- * Output price (including thinking tokens) * Free of charge * $6.75 through December 31, 2026.
- --- * Context caching price * Free of charge * $0.135 through December 31, 2026.
- --- * Grounding with Google Search{% sup %}*{% /sup %} * Not available{% sup %}**{% /sup %} * 5,000 free search requests per month (shared across all Gemini 3 and newer models), then $14 per 1,000 requests (subject to a [daily cap](/docs/pricing#pricing-for-tools) of 1,500 requests per day).
- --- * Grounding with Google Maps * Not available{% sup %}**{% /sup %} * 5,000 requests per month (free, shared across all Gemini 3 and newer models), then $14 / 1,000 search queries.

## https://ai.google.dev/gemini-api/docs/rate-limits
source=httpx ok=True status=200
- For example, if your RPM limit is 20, making 21 requests within a minute will result in an error, even if you haven&#39;t exceeded your TPM or other limits.
- Rate limits are applied per project, not per API key.
- Requests per day (**RPD**) quotas reset at midnight Pacific time.
- For example, Images per minute, or IPM, is only calculated for models capable of generating images (Nano Banana), but is conceptually similar to TPM.
- Built-in tools also have specific rate limits.
- For example, Grounding with Google Search on Gemini 3 and newer models is subject to a default limit of 1,500 requests per day (RPD) per project on the Gemini Developer API (see [Grounding with Google Search](/docs/google-search#pricing)).
- Rate limits are more restricted for experimental and preview models.
- ### Spend-based rate limits {% id=&quot;spend-rate-limits&quot; %} In addition to requests per minute (RPM) and tokens per minute (TPM) limits, the Gemini API enforces spend-based rate limits to protect against unexpected charges.
- The following table shows the spend-based rate limits for each [usage tier](/docs/rate-limits#usage-tiers).
- | Usage tier | Spend rate limit (per 10 minutes) | | :--- | :--- | | **Free** | N/A | | **Tier 1** | $10 | | **Tier 2** | $200 | | **Tier 3** | $200 | Toward the rolling 10-minute spend limit, cache-hit input tokens (`cached_content_token_count` or `total_cached_tokens`) count at the discounted cached token rate, while uncached input tokens and output tokens count at their standard rates.
- By contrast, standard tokens per minute (TPM) limits count cached input tokens at a 1:1 ratio toward total input tokens.
- If you hit a spend-based rate limit, the API returns a `429 RESOURCE_EXHAUSTED` error.
- * If you consistently hit this limit during normal usage, [request a rate limit increase](/docs/rate-limits#request-rate-limit-increase).
- ## Usage tiers {% id=&quot;usage-tiers&quot; %} Rate limits are tied to the project&#39;s usage tier.
- As your API usage and spending increase, you&#39;ll be automatically upgraded to a higher tier with increased rate limits.
- ## Gemini API rate limits {% id=&quot;current-rate-limits&quot; %} Rate limits depend on a variety of factors (such as your usage tier) and can be viewed in Google AI Studio.
- As your tier and account status change over time, your rate limits will automatically update.
- {% button href=&quot;https://aistudio.google.com/rate-limit?timeRange=last-28-days&quot; variant=&quot;primary&quot; %}View your active rate limits in AI Studio{% /button %} Specified rate limits are not guaranteed and actual capacity may vary.
- ## Priority inference rate limits {% id=&quot;priority&quot; %} [Priority](/docs/priority-inference) consumption holds its own rate limits even though consumption is counted towards overall interactive traffic rate limits.
- **Default rate limits are: 0.3x the [standard rate limit](https://aistudio.google.com/rate-limit) for each model and tier** ## Batch API rate limits {% id=&quot;batch-api&quot; %} [Batch API](/docs/batch-api) requests are subject to their own rate limits, separate from the non-batch API calls.
- * **Concurrent batch requests:** 100 * **Input file size limit:** 2GB * **File storage limit:** 20GB * **Enqueued tokens per model:** The **Batch enqueued tokens** table lists the maximum number of tokens that can be enqueued for batch processing across all your active batch jobs for a given model.
- Tier upgrades from the Free to Tier 1 will typically take effect instantly, and subsequent tier upgrades will take effect within 10 minutes.
- ## Request a rate limit increase {% id=&quot;request-rate-limit-increase&quot; %} Each model variation has an associated rate limit (requests per minute, RPM).
- For details on those rate limits, see the [AI Studio Rate Limit](https://aistudio.google.com/rate-limit) page.
- {% button href=&quot;https://forms.gle/ETzX94k8jf7iSotH9&quot; variant=&quot;primary&quot; %}Request paid tier rate limit increase{% /button %} We offer no guarantees about increasing your rate limit, but we&#39;ll do our best to review your request.

## https://groq.com/pricing
source=crawl4ai ok=True status=

## https://mistral.ai/pricing
source=crawl4ai ok=True status=
- [ Start Free ](https://chat.mistral.ai/chat)
Popular
![](https://mistral.ai/cms-media/api/media/file/icon-plan-1.svg)![Icon Education](https://mistral.ai/cms-media/api/media/file/icon-education.svg)
Pro
Education plan
Full access to Vibe for all-day coding and long-running tasks.
- Valid for a maximum of 12 months for verified students at accredited higher institutions and if you haven't used Vibe (or Le Chat) before.
- I'm a student
  * More access and usage.
- |   | Up to 6x free  | Up to 6x free  |   |  
|  Voice mode  Record or upload audio, get transcriptions, ask questions, or generate summaries.
- |   |   |   |   |  
| Web searches  |   | Up to 5x free  | Up to 5x free  |   |  
|  Libraries and document upload  Organize and include information for your chats.
- |   | Up to 40x free  | Up to 40x free  |   |  
|  Verified news  Fetch reliable and verified news content in responses.
- |  
|  Extend usage with PAYG credits  Keep going past your plan limit by paying only for what you use beyond it at API rate.
- Does Mistral have a free plan?
- Yes, Mistral’s Free plan provides limited access to [Vibe](https://mistral.ai/products/vibe), including our latest models, chat, search, creation, and Vibe for code for agentic coding in your terminal.
- On the Free plan, you also get access to [Mistral Studio](https://mistral.ai/products/studio/).
- What’s the difference between Mistral Free and Pro plans?
- The Free plan is ideal for getting started with the Vibe or Studio.
- Pro has higher ceilings compared to Free (e.g.
- Are there discounts for students?
- Verified students can get Mistral Pro for $5.99 / month (normally $14.99).

## https://www.cerebras.ai/pricing
source=crawl4ai ok=True status=
- *** Add a valid payment method to receive a one-time $5 promotional credit.
- The credit expires 30 days after activation.
- API and Playground access will pause when the credit expires or is exhausted unless you separately purchase PayGo credits.
- Promotional credits are non-transferable, have no cash value, and may be withheld or revoked in cases of fraud, abuse, or duplicate accounts._
## Developer Tier Pricing
_Full list of supported models can be found[here](https://inference-docs.cerebras.ai/dedicated/overview#supported-models)_.

## https://docs.github.com/en/github-models/about-github-models
source=crawl4ai ok=True status=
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

## https://developers.cloudflare.com/workers-ai/platform/pricing/
source=crawl4ai ok=True status=
- /Pricing


# Pricing
Last updated Nov 18, 2026|Copy as Markdown|[View as Markdown](https://developers.cloudflare.com/workers-ai/platform/pricing/index.md)|[Agent setup](https://developers.cloudflare.com/agent-setup/)
Overview Pay with AI Gateway credits What are Neurons?
- Workers AI is included in both the [Free and Paid Workers plans](https://developers.cloudflare.com/workers/platform/pricing/) and is priced at **$0.011 per 1,000 Neurons**.
- Our free allocation allows anyone to use a total of **10,000 Neurons per day at no charge**.
- On Workers Paid, you will be charged at $0.011 / 1,000 Neurons for any usage above the free allocation of 10,000 Neurons per day.
- |   | Free   
allocation  | Pricing  |  
| --- | --- | --- |  
| Workers Free  | 10,000 Neurons per day  | N/A - Upgrade to Workers Paid  |  
| Workers Paid  | 10,000 Neurons per day  | $0.011 / 1,000 Neurons  |  
Note
Some models require a paid billing method.
- You can access these models with either the [Workers Paid plan](https://developers.cloudflare.com/workers/platform/pricing/#workers) or prepaid [AI Gateway credits](https://developers.cloudflare.com/ai-gateway/features/unified-billing/).
- ## Pay with AI Gateway credits
[](https://developers.cloudflare.com/workers-ai/platform/pricing/#pay-with-ai-gateway-credits)
You can use prepaid [AI Gateway credits](https://developers.cloudflare.com/ai-gateway/features/unified-billing/) to pay for Workers AI inference.
- Requests to frontier models that use prepaid credits receive [higher rate limits](https://developers.cloudflare.com/workers-ai/platform/limits/#paid-models).

## https://www.together.ai/pricing
source=crawl4ai ok=True status=

## https://huggingface.co/docs/inference-providers/pricing
source=crawl4ai ok=True status=
- ##  [](https://huggingface.co/docs/inference-providers/pricing#included-monthly-credits) Included Monthly Credits
PRO users and Team or Enterprise organizations receive monthly credits to use with Inference Providers.
- They are credited every month and applied automatically before any pay-as-you-go usage is billed.
- > Your monthly credits automatically apply when you route requests through Hugging Face.
- For Team or Enterprise organizations, credits are shared among all members.
- ##  [](https://huggingface.co/docs/inference-providers/pricing#pay-as-you-go-details) Pay-as-you-Go Details
To benefit from Team or Enterprise included credits, you need to explicitly specify the organization to be billed when performing the inference requests.
- **All users** can use the API beyond their included monthly credits (if any) by purchasing additional credits.
- Past your included credits (if any), you get charged for every inference request based on the compute time x price of the underlying hardware.
- Team & Enterprise organizations receive a pool of free usage credits based on the number of seats in the subscription.

## https://fireworks.ai/pricing
source=crawl4ai ok=True status=
- Usage draws down prepaid credits.
- **Best for:** Data residency and existing GPU capacity
  * Inference and response handling stay inside your boundary
  * Achieve over 2x tokens per GPU dollar with our engine
  * Optional overflow to Fireworks-managed capacity


**Commitment:** Yes
[Talk to us](https://fireworks.ai/contact)
## Pick a model.
- ### Fast
100+ tokens per second for interactive apps.
- ## Muse Glimmer 30B SFT is free through November 30
In the UI and the Serverless Training API.
- No credit card required.
- You buy credits, and usage draws them down: per token for Serverless, per GPU-second for On Demand, and per token or GPU-hour for training.
- Auto Reload is separate: it buys more credits when your balance runs low, so production keeps running, and it never raises your limit.
- Overage isn’t covered by the SLA and follows your Serverless rate limits.
- When utilization is high, when rate limits get in your way, or when you want to serve a model that isn’t on Serverless, including one you trained.

## https://deepinfra.com/pricing
source=crawl4ai ok=True status=

## https://openrouter.ai/models?max_price=0
source=crawl4ai ok=True status=

## https://docs.all-hands.dev/usage/llms/openhands-llms
source=crawl4ai ok=True status=
- The free tier does not apply to self-hosted deployments, other provider endpoints, or lookalike model names served elsewhere.

## https://aider.chat/docs/leaderboards/
source=crawl4ai ok=True status=

## https://www.swebench.com/
source=crawl4ai ok=True status=

## https://openai.com/api/pricing/
source=crawl4ai ok=True status=
- The free version of ChatGPT is available to everyone.
- ### Is ChatGPT free to use?
- We offer [ChatGPT for Teachers⁠(opens in a new window)](https://chatgpt.com/plans/k12-teachers/), a free plan for verified U.S.
- Go, Free, and Plus plans are designed to be used by individuals.
- You can purchase ChatGPT Go, Plus, Pro, or Business with any major credit card.
- Disclaimers
_*_[_Credit-based⁠_ ⁠(opens in a new window)](https://help.openai.com/articles/11481834-chatgpt-rate-card-business-enterpriseedu)_pricing and_[ _token-based_ ⁠(opens in a new window)](https://help.openai.com/articles/20001415)_pricing are available for Enterprise plans._
_**Activation and eligibility requirements apply.
- Unused credits expire at the end of the applicable billing cycle.
- Annual Business plans receive credits annually.
- The API credit benefit is subject to change or discontinuation, including credit amounts and future renewals.
- More information available_[ __here__ _⁠_ ⁠(opens in a new window)](https://developers.openai.com/api/docs/guides/chatgpt-api-credits)_._
## Start creating with OpenAI’s powerful models.

## https://www.anthropic.com/pricing
source=crawl4ai ok=True status=
- ### Education plan
Get a comprehensive university‐wide plan for an institution, including its students, faculty, and staff.
- 50 free hours of usage daily per organization.
- The [Pro plan](https://support.claude.com/en/articles/8325606-what-is-the-pro-plan) gives you everything in a Free plan with more usage and more of Claude's capabilities.
- Both plans include Fable, our top model, for up to half your weekly limit, and a monthly API credit to build on the Claude Platform: $100 on Max, $200 on Ultra.
- Free covers everyday questions.
- Pro gives you at least 5x more usage per 5-hour session than Free.
- When you reach a limit, you can wait for it to reset, move to a higher plan, or, on paid plans, turn on [usage credits](https://support.claude.com/en/articles/12429409-manage-usage-credits-for-paid-claude-plans) to keep working at standard API rates.
- For heavy coding sessions, you can also switch to pay-as-you-go API credits through a [Console account](https://platform.claude.com/).
- If you're already on a monthly plan, you can switch to annual in [Settings > Billing](https://claude.ai/settings/billing), and any unused time is credited toward your first annual invoice.
- Upgrades take effect right away, and any unused time on your current plan is credited toward the new one, so you won't pay twice for the same days.
- Moving from monthly to annual works the same way, with your remaining time credited to the first annual invoice.
- In this case, the excess will be stored as credit, which will automatically get used for future purchases.
- Your chats, projects, and files stay with your account, though some features aren't available on the Free plan.
- For Pro, Max, and Ultra, your account moves to the Free plan once the period ends.

## https://x.ai/api
source=crawl4ai ok=True status=
- [Full pricing](https://docs.grok.com/developers/pricing)
Prepaid credits or invoicing.
- Rate limits rise with use.
- A team on the Business plan shares keys, credits and usage by user; the Enterprise plan adds the rest.
- The Console holds keys, usage, credits, billing and your team.
- Free to try on the web, iOS and Android.

## https://cloud.sambanova.ai/pricing
source=crawl4ai ok=True status=

## https://nebius.com/prices-ai-studio
source=crawl4ai ok=True status=
