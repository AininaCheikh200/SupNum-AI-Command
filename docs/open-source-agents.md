# Open-source agents & MCP servers — GitHub sweep

Stars and licenses checked via the GitHub API on 2026-12-01. Stars move; the
verdict is what matters.

## Agent runtimes / frameworks

| Project | Stars | License | What it is | Verdict for SUPNUM |
|---|---|---|---|---|
| **OpenHands** (`OpenHands/OpenHands`) | 94.7k | MIT | Coding-agent runtime with a sandbox | **Adopt** — our execution engine |
| **Aider** (`Aider-AI/aider`) | 50.3k | Apache-2.0 | Git-native CLI pair programmer | Optional for human devs |
| **Cline** (`cline/cline`) | 72.0k | Apache-2.0 | VS Code agent, plan/act modes | Optional for human devs |
| **Continue** (`continuedev/continue`) | 36.6k | Apache-2.0 | IDE agent, local-model friendly | Optional fallback |
| **Goose** (`aaif-goose/goose`) | 57.2k | Apache-2.0 | Extensible local agent, MCP-native | Optional |
| **OpenCode** (`anomalyco/opencode`) | 230k | MIT | Agent harness (this environment) | **In use** |
| **CrewAI** (`crewAIInc/crewAI`) | 61.4k | MIT | Role-based multi-agent crews | Could orchestrate divisions; adds a second orchestrator — defer |
| **LangGraph** (`langchain-ai/langgraph`) | 45.7k | MIT | Stateful graph orchestration | Defer (spec says one orchestrator) |
| **AutoGen** (`microsoft/autogen`) | 62.0k | CC-BY-4.0 | Multi-agent conversations | Defer; license is docs-oriented |
| **PydanticAI** (`pydantic/pydantic-ai`) | 21.5k | MIT | Type-safe agent framework | Good if we rewrite the bridge agents in Python |
| **SWE-agent** (`SWE-agent/SWE-agent`) | 20.9k | MIT | SWE-bench-optimized bug fixer | Optional research baseline |
| **Open Interpreter** (`openinterpreter/open-interpreter`) | 69.0k | Apache-2.0 | Local code execution chat | **Avoid** on the hub (unrestricted shell) |

### Why we do not add a second orchestrator

The spec explicitly defers LangGraph/CrewAI. Our division prompts + Paperclip
tasks + the bridge router already cover planning, assignment, review and
execution. Adding CrewAI/LangGraph now would duplicate state and slow the demo.
Revisit only if you need durable branching workflows.

## MCP servers worth adopting

| MCP server | License | What it gives you | Verdict |
|---|---|---|---|
| **Canvas LMS MCP** (`vishalsachdev/canvas-mcp`) | MIT | 100+ tools for Canvas LMS (courses, assignments, grades, announcements); read-only by default | **Adopt if the event uses Canvas LMS** |
| **Figma MCP** (`https://mcp.figma.com/mcp`) | Free, plan-limited | Read/write design files, tokens, components | Adopt with Education plan (200 calls/day) |
| **Playwright MCP** | Apache-2.0 | Browser automation for agents | Optional |
| **GitHub MCP** | MIT | Issues/PRs/repos from an agent | Optional |
| **Postgres MCP** | MIT | Read-only DB inspection | Optional |

### Canvas LMS MCP setup (free, open source)

```bash
python -m venv .venv-canvas && . .venv-canvas/bin/activate   # Windows: .venv-canvas\Scripts\activate
pip install canvas-mcp-server
# in .env:
# CANVAS_URL=https://<your-school>.instructure.com
# CANVAS_API_TOKEN=<your personal access token>
canvas-mcp-server --test
```

`opencode.json` already declares the server (disabled by default):

```json
"canvas-lms": {
  "type": "local",
  "command": ["canvas-mcp-server"],
  "environment": { "CANVAS_URL": "{env:CANVAS_URL}", "CANVAS_API_TOKEN": "{env:CANVAS_API_TOKEN}" },
  "disabled": true
}
```

Set `disabled: false` after the token works. It is read-only unless you enable
specific write tools — good default for a competition.

## How this maps to our agents

| SUPNUM division | Best external reference | Our prompt |
|---|---|---|
| Design | Figma MCP + vision model | `agents/design-director.md` |
| Frontend | Cline/Continue patterns | `agents/frontend-implementer.md` |
| Backend | OpenHands, PydanticAI | `agents/backend-lead.md` |
| Security | SWE-agent review discipline | `agents/security-reviewer.md` |
| QA | Playwright | `agents/qa-engineer.md` |
| Integration | OpenCode harness | `agents/integration-lead.md` |
| Docs | Mermaid + WeasyPrint | `agents/docs-writer.md` |

## Anti-patterns from the sweep

- **Open Interpreter / unrestricted shell agents on the hub** — a single prompt
  can run host commands. Workers are already sandboxed; keep the hub clean.
- **Two orchestrators** — Paperclip + LangGraph/CrewAI creates split-brain state.
- **Agent frameworks that need a vector DB for the MVP** — not worth the ops time.
- **MCP servers that require org admin** — avoid; use a personal token.
