"""Analyze OpenRouter catalog for free and cheap coding models."""
import json
import sys

with open(r"C:\temp\or_models.json", "r", encoding="utf-8") as f:
    data = json.load(f)

models = data.get("data", [])

def is_free(m):
    p = m.get("pricing") or {}
    try:
        return float(p.get("prompt", "1")) == 0 and float(p.get("completion", "1")) == 0
    except (TypeError, ValueError):
        return False

def ctx(m):
    return m.get("context_length") or 0

def modalities(m):
    a = m.get("architecture") or {}
    return a.get("input_modalities") or []

def supports_tools(m):
    return "tools" in (m.get("supported_parameters") or [])

free = sorted([m for m in models if is_free(m)], key=lambda x: -ctx(x))

print(f"TOTAL MODELS: {len(models)}")
print(f"FREE MODELS: {len(free)}")
print("=" * 120)
print(f"{'ID':<55} {'CTX':>8} {'TOOLS':>6} {'VISION':>7}")
print("=" * 120)
for m in free:
    mid = m.get("id", "")
    vision = "yes" if "image" in modalities(m) else ""
    tools = "yes" if supports_tools(m) else ""
    print(f"{mid:<55} {ctx(m):>8} {tools:>6} {vision:>7}")

# Also list cheap coding-capable models (prompt <= $0.50 / 1M tokens)
print("\n" + "=" * 120)
print("CHEAP CODING MODELS (prompt <= $0.50/1M, completion <= $2.00/1M, tools supported)")
print("=" * 120)
print(f"{'ID':<55} {'PROMPT':>10} {'COMPLETION':>11} {'CTX':>8}")
print("=" * 120)
cheap = []
for m in models:
    p = m.get("pricing") or {}
    try:
        pp = float(p.get("prompt", "999")) * 1_000_000
        cp = float(p.get("completion", "999")) * 1_000_000
    except (TypeError, ValueError):
        continue
    if pp <= 0.50 and cp <= 2.00 and supports_tools(m) and ("coder" in m.get("id", "").lower() or ctx(m) >= 64000):
        cheap.append((pp, cp, m))

cheap.sort(key=lambda x: (x[0], -ctx(x[2])))
for pp, cp, m in cheap[:40]:
    print(f"{m['id']:<55} {pp:>10.4f} {cp:>11.4f} {ctx(m):>8}")
