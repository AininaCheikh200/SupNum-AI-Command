# packages/contracts — canonical API contracts

This directory is the canonical contract home for both agents (TEAM.md §4.3).
Agent A owns it; Agent B consumes it and is the secondary reviewer. Consumers must
not invent incompatible request/response structures; until the first canonical
contract existed, Agent B worked against a documented provisional schema
(`coordination/HANDOFFS/B-to-A-001.md`), which is now reconciled here.

## Current artifact

| File | Purpose |
|---|---|
| `openapi.yaml` | First draft (v`0.1.0-draft`, OpenAPI 3.0.3) of the SUPNUM Bridge API, with per-operation `x-supnum-status: implemented \| draft \| planned` markers. |

- `implemented` = exists in the runtime (`services/bridge` `/health`, `/ready`).
- `planned` = reserved by the draft, not implemented.
- `draft` = placeholder/propagated proposal, not a decision.
- Structural validation: `python3 scripts/validate_contracts.py` (PyYAML pinned in
  `scripts/requirements.txt`). It validates structure/markers, not runtime
  conformance.
- Versioning: schema versions where appropriate; breaking changes must be
  communicated before merging (TEAM.md §7.3). This draft is explicitly not frozen.

## Change rule

Contract changes are Agent A changes, but Agent B reviews impacts on its client
(TEAM.md §4.3, §7.2, §11). Record accepted decisions in `coordination/DECISIONS.md`
and open items in `coordination/API_CONTRACT_STATUS.md` (OQ-1..OQ-8 today). Do not
extend a `planned` operation into existence without the implementation, tests and
marker update landing together.

## Consumers

- Agent B's worker daemon and UI API client map wire shapes behind adapter modules
  (`workers/daemon/.../protocol.py`, `.../api_client.py`, `apps/command-ui/lib/api`);
  keep that isolation so contract changes stay contained.
- UI must use supported APIs (or link to the authenticated Paperclip console where
  integration is not safely implementable) and must not present mocked data as real
  production activity (PROJECT_SPEC §3.2, §11.8; TEAM.md §4.3).
