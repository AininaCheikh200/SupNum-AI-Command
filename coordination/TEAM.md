# coordination/ — shared engineering state

This directory is the shared communication channel for both agents (TEAM.md §5:
prefer Git, then issues, then these files, then contracts). It is owned by neither
agent exclusively: each agent reports and updates its own state here, and shared
files are reconciled at integration time (TEAM.md §8.4), never overwritten
silently.

The canonical team charter is `TEAM.md` at the repository root; this folder holds
the live artifacts:

| File | Purpose |
|---|---|
| `STATUS.md` | Current state of each agent and the shared milestone/integration status. |
| `TASKS.md` | Task IDs, owners, priorities, dependencies, acceptance criteria, branch/commit references. |
| `DECISIONS.md` | Accepted technical decisions and where they are recorded in Git. |
| `BLOCKERS.md` | Open blockers, ownership, workarounds, whether human help is needed. |
| `API_CONTRACT_STATUS.md` | Contract version, endpoint implementation status, open questions. |
| `HANDOFFS/` | Directional handoffs (`A-to-B-*`, `B-to-A-*`) with the §5.1 fields. |

If anything here conflicts with `TEAM.md`, `TEAM.md` wins for coordination and
`PROJECT_SPEC.md` wins for product requirements (`TEAM.md` preamble).
