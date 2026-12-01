"""Crawl high-value provider pages to extract free-tier / trial / credit info.

Uses crawl4ai if available; falls back to httpx + regex extraction.
Outputs a ranked markdown report to scripts/research/free_ai_report.md
"""
from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

OUT = Path("scripts/research")
OUT.mkdir(parents=True, exist_ok=True)

URLS = [
    # Google
    "https://ai.google.dev/gemini-api/docs/pricing",
    "https://ai.google.dev/gemini-api/docs/rate-limits",
    # Groq
    "https://groq.com/pricing",
    # Mistral
    "https://mistral.ai/pricing",
    # Cerebras
    "https://www.cerebras.ai/pricing",
    # GitHub Models
    "https://docs.github.com/en/github-models/about-github-models",
    # Cloudflare
    "https://developers.cloudflare.com/workers-ai/platform/pricing/",
    # Together
    "https://www.together.ai/pricing",
    # HuggingFace
    "https://huggingface.co/docs/inference-providers/pricing",
    # Fireworks
    "https://fireworks.ai/pricing",
    # DeepInfra
    "https://deepinfra.com/pricing",
    # OpenRouter free models
    "https://openrouter.ai/models?max_price=0",
    # OpenHands
    "https://docs.all-hands.dev/usage/llms/openhands-llms",
    # Aider leaderboard
    "https://aider.chat/docs/leaderboards/",
    # SWE-bench
    "https://www.swebench.com/",
    # OpenAI pricing
    "https://openai.com/api/pricing/",
    # Anthropic pricing
    "https://www.anthropic.com/pricing",
    # xAI
    "https://x.ai/api",
    # SambaNova
    "https://cloud.sambanova.ai/pricing",
    # Nebius
    "https://nebius.com/prices-ai-studio",
]

KEYWORDS = re.compile(
    r"(free|trial|credit|no cost|\\$0|rate limit|requests per|tokens per|RPM|RPD|TPM|"
    r"generous|hackathon|student|startup|open source|open-source)",
    re.IGNORECASE,
)


def clean_text(html: str) -> str:
    html = re.sub(r"<script[\s\S]*?</script>", " ", html)
    html = re.sub(r"<style[\s\S]*?</style>", " ", html)
    html = re.sub(r"<[^>]+>", " ", html)
    html = re.sub(r"&nbsp;", " ", html)
    html = re.sub(r"&amp;", "&", html)
    html = re.sub(r"&lt;", "<", html)
    html = re.sub(r"&gt;", ">", html)
    html = re.sub(r"\s+", " ", html)
    return html.strip()


def extract_snippets(text: str, limit: int = 25) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text)
    hits = [s.strip() for s in sentences if KEYWORDS.search(s) and 20 < len(s) < 400]
    # dedupe preserving order
    seen = set()
    out = []
    for h in hits:
        key = h[:80]
        if key in seen:
            continue
        seen.add(key)
        out.append(h)
        if len(out) >= limit:
            break
    return out


async def crawl_one(url: str) -> dict:
    """Crawl one URL with crawl4ai, falling back to httpx."""
    try:
        from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode

        browser = BrowserConfig(headless=True, verbose=False)
        run = CrawlerRunConfig(cache_mode=CacheMode.BYPASS, page_timeout=30000)
        async with AsyncWebCrawler(config=browser) as crawler:
            result = await crawler.arun(url=url, config=run)
            if getattr(result, "success", False):
                md = getattr(result, "markdown", None)
                text = md if isinstance(md, str) else getattr(md, "raw_markdown", "") if md else ""
                if not text:
                    text = clean_text(getattr(result, "html", "") or "")
                return {"url": url, "ok": True, "source": "crawl4ai", "text": text[:40000]}
    except Exception as exc:  # noqa: BLE001
        pass

    # fallback
    try:
        import httpx

        async with httpx.AsyncClient(timeout=25, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as c:
            r = await c.get(url)
            return {"url": url, "ok": r.status_code < 400, "source": "httpx", "status": r.status_code, "text": clean_text(r.text)[:40000]}
    except Exception as exc:  # noqa: BLE001
        return {"url": url, "ok": False, "source": "none", "error": str(exc), "text": ""}


async def main():
    results = []
    for url in URLS:
        print(f"Crawling {url} ...", flush=True)
        res = await crawl_one(url)
        snippets = extract_snippets(res.get("text", ""))
        res["snippets"] = snippets
        res.pop("text", None)
        results.append(res)
        print(f"  ok={res.get('ok')} snippets={len(snippets)}", flush=True)

    (OUT / "free_ai_raw.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    lines = ["# Free / Trial AI Model Research Report", "", f"Sources crawled: {len(results)}", ""]
    for res in results:
        lines.append(f"## {res['url']}")
        lines.append(f"source={res.get('source')} ok={res.get('ok')} status={res.get('status', '')}")
        if res.get("error"):
            lines.append(f"error: {res['error']}")
        for s in res.get("snippets", []):
            lines.append(f"- {s}")
        lines.append("")
    (OUT / "free_ai_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {OUT/'free_ai_report.md'}")


if __name__ == "__main__":
    asyncio.run(main())
