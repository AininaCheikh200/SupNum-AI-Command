"""The Canvas report contract: schema, example and renderer work together."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCHEMA = REPO / "scripts" / "canvas-report.schema.json"
EXAMPLE = REPO / "scripts" / "canvas-report.example.json"
GENERATOR = REPO / "scripts" / "canvas-docs-generator.py"


def test_example_matches_schema_keys():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    for key in schema["required"]:
        assert key in example, f"example is missing {key}"
    assert example["metadata"]["author"]
    assert 1 <= len(example["metrics"]) <= 8
    for section in example["sections"]:
        assert section["id"] and section["title"] and section["content"]


def test_canvas_agent_and_skill_are_wired():
    agent = REPO / ".opencode" / "agents" / "canvas-reporter.md"
    skill = REPO / ".opencode" / "skills" / "canvas-report" / "SKILL.md"
    assert agent.is_file(), "canvas-reporter agent is missing"
    assert skill.is_file(), "canvas-report skill is missing"
    agent_text = agent.read_text(encoding="utf-8")
    skill_text = skill.read_text(encoding="utf-8")
    assert "canvas-lms" in agent_text or "Canvas LMS" in agent_text
    assert "canvas-docs-generator.py" in skill_text
    assert "Unknown" in agent_text, "no-fabrication rule must be explicit"


def test_generator_renders_the_example(tmp_path):
    output = tmp_path / "canvas-report.html"
    result = subprocess.run(
        [
            sys.executable,
            str(GENERATOR),
            "--template",
            "sprint-report",
            "--data",
            str(EXAMPLE),
            "--output",
            str(output),
            "--format",
            "html",
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert output.is_file()
    html = output.read_text(encoding="utf-8")
    assert "Canvas Weekly Brief" in html
    assert "Database Systems" in html
    assert len(html) > 5000
