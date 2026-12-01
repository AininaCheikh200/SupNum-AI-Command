# Agent Definitions

Machine-readable division/role definitions plus role prompts for the SUPNUM
command plane.

## Contents
- `divisions.json` — division map, purpose, lead and model alias.
- `model-aliases.json` — alias → preferred model + ranked fallbacks (free first).
- `agents/*.md` — role prompts for design, frontend, backend and docs workers.
- `schema/` — JSON Schema for structural validation.
- `tests/test_definitions.py` — validates every file and cross-reference.

## Validation
```bash
cd packages/agent-definitions
python -m pytest -q
```

## Adding an agent
1. Add the role to `divisions.json` (or reuse a division).
2. Create `agents/<role>.md` with Mission, Inputs, Outputs, Rules, DoD.
3. Reference an existing alias from `model-aliases.json`.
4. Run the tests.

## Model policy (competition)
Free tiers first, cheapest capable paid model second. See
`scripts/research/free_ai_report.md` for the crawled provider evidence.
