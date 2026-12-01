"""Second research pass: specific free-tier and trial pages."""
from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

OUT = Path("scripts/research")
OUT.mkdir(parents=True, exist_ok=True)

URLS = [
    "https://console.groq.com/docs/rate-limits",
    "https://console.groq.com/docs/models",
    "https://docs.github.com/en/github-models/use-github-models/prototyping-with-ai-models",
    "https://docs.github.com/en/github-models/use-github-models/rate-limits-for-ai-models",
    "https://ai.google.dev/gemini-api/docs/models",
    "https://aistudio.google.com/llms.txt",
    "https://docs.mistral.ai/getting-started/models/models_overview/",
    "https://api-docs.deepseek.com/quick_start/pricing",
    "https://platform.moonshot.ai/docs/pricing/chat",
    "https://docs.z.ai/guides/overview/pricing",
    "https://inference-docs.cerebras.ai/models/overview",
    "https://www.alibabacloud.com/help/en/model-studio/model-pricing",
    "https://api-docs.deepinfra.com/",
    "https://docs.together.ai/docs/serverless-models",
    "https://openrouter.ai/docs/api-reference/limits",
    "https://platform.openai.com/docs/pricing",
]

KEYWORDS = re.compile(
    r"(free|trial|credit|no cost|\$0|rate limit|requests per|tokens per|RPM|RPD|TPM|TPD|"
    r"per day|per minute|hackathon|student|startup|open[- ]source|sign.?up)",
    re.IGNORECASE,
)


def clean_text(html: str) -> str:
    html = re.sub(r"<script[\s\S]*?</script>", " ", html)
    html = re.sub(r"<style[\s\S]*?</style>", " ", html)
    html = re.sub(r"<[^>]+>", " ", html)
    for a, b in [("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">")]:
        html = html.replace(a, b)
    return re.sub(r"\s+", " ", html).strip()


def extract_snippets(text: str, limit: int = 30) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text)
    hits = [s.strip() for s in sentences if KEYWORDS.search(s) and 15 < len(s) < 400]
    seen, out = set(), []
    for h in hits:
        if h[:70] in seen:
            continue
        seen.add(h[:70])
        out.append(h)
        if len(out) >= limit:
            break
    return out


async def crawl_one(url: str) -> dict:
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
                return {"url": url, "ok": True, "source": "crawl4ai", "text": text[:50000]}
    except Exception:
        pass
    try:
        import httpx
        async with httpx.AsyncClient(timeout=25, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as c:
            r = await c.get(url)
            return {"url": url, "ok": r.status_code < 400, "source": "httpx", "status": r.status_code, "text": clean_text(r.text)[:50000]}
    except Exception as exc:
        return {"url": url, "ok": False, "source": "none", "error": str(exc), "text": ""}


async def main():
    results = []
    for url in URLS:
        print(f"Crawling {url} ...", flush=True)
        res = await crawl_one(url)
        res["snippets"] = extract_snippets(res.get("text", ""))
        res.pop("text", None)
        results.append(res)
        print(f"  ok={res.get('ok')} snippets={len(res['snippets'])}", flush=True)

    (OUT / "free_ai_raw2.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    lines = ["# Free / Trial AI — Second Pass", ""]
    for res in results:
        lines.append(f"## {res['url']} (ok={res.get('ok')})")
        for s in res.get("snippets", []):
            lines.append(f"- {s}")
        lines.append("")
    (OUT / "free_ai_report2.md").write_text("\n".join(lines), encoding="utf-8")
    print("done")


if __name__ == "__main__":
    asyncio.run(main())
