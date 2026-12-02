"""Validate the agent-definition package: structure, references, prompts."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALIASES = {
    "reasoning-strong",
    "coding-fast",
    "review-independent",
    "vision-design",
    "design-code",
    "low-cost-general",
    "router-model",
}


def _load(name: str) -> dict:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def test_divisions_are_well_formed():
    data = _load("divisions.json")
    assert data["divisions"], "at least one division is required"
    ids = [d["id"] for d in data["divisions"]]
    assert len(ids) == len(set(ids)), "division ids must be unique"
    for division in data["divisions"]:
        assert division["name"]
        assert division["purpose"]
        assert division["modelAlias"] in ALIASES, division["modelAlias"]
        assert (ROOT / "agents" / f"{division['lead']}.md").is_file(), division["lead"]


def test_model_aliases_cover_every_alias():
    data = _load("model-aliases.json")
    aliases = data["aliases"]
    assert set(aliases) == ALIASES
    for alias, entry in aliases.items():
        assert entry["preferred"]["provider"]
        assert entry["preferred"]["model"]
        assert entry["fallbacks"], f"{alias} needs at least one fallback"
        assert len(entry["fallbacks"]) <= 4


def test_role_prompts_have_required_sections():
    required = ("## Mission", "## Definition of done")
    files = list((ROOT / "agents").glob("*.md"))
    assert files, "role prompts are required"
    for path in files:
        text = path.read_text(encoding="utf-8")
        for heading in required:
            assert heading in text, f"{path.name} is missing {heading!r}"


def test_design_system_tokens_are_valid_json():
    tokens = ROOT.parents[1] / "apps" / "command-ui" / "design-system" / "tokens.json"
    if tokens.is_file():
        data = json.loads(tokens.read_text(encoding="utf-8"))
        assert data["version"]
        assert "color" in data and "typography" in data
