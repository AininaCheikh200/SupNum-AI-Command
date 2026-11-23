# SUPNUM AI COMMAND
## Complete Project Specification, Architecture, Five-Day Implementation Plan & Acceptance Criteria

**Document type:** Final engineering handoff and implementation blueprint  
**Project owner:** SUPNUM student team, Nouakchott, Mauritania  
**Target event:** Nuit de l’Info 2026  
**Target event dates:** 3–4 December 2026 (confirm local event schedule with the organizer)  
**Human team:** 22 participants  
**Potential worker fleet:** Approximately 30 Windows, Linux and macOS computers  
**Central hub:** Windows laptop, Intel Core i9 14th generation / Ultra-class, 32 GB RAM, running Linux containers under WSL2  
**Repository status:** Empty — initialize the project from scratch  
**Interface decision:** Hybrid — custom SUPNUM Command UI + Paperclip operational console  
**Worker OS decision:** Windows, Linux and macOS  
**Delivery target:** Five-day functional MVP  
**Primary objective:** Build a reliable, secure, real-time, multi-agent command center that coordinates human participants, AI agents and distributed worker computers.

---

# 0. INSTRUCTIONS TO THE IMPLEMENTATION ASSISTANT

You are the lead systems architect, senior full-stack engineer, DevOps engineer, AI orchestration engineer and security engineer responsible for implementing SUPNUM AI COMMAND.

Your job is to build a working, tested and deployable system. Do not merely generate an architecture document, mock UI, static dashboard or disconnected scripts.

The repository is empty. Initialize it cleanly.

## 0.1 Mandatory engineering rules

1. Build incrementally. Implement one complete vertical slice at a time.
2. Prove every milestone with real tests and recorded evidence.
3. Never claim that a feature works unless it has been implemented and tested.
4. Use mature open-source software and official SDKs wherever possible.
5. Do not recreate functionality already provided by Paperclip, OpenHands, LiteLLM, Docker or Tailscale.
6. Do not invent model-provider settings. Verify exact API URLs, model IDs, protocols, authentication and limits.
7. Keep the central laptop lightweight. It is a control plane, not a machine intended to run 30 coding agents.
8. Workers must initiate outbound connections. Never expose worker machines to inbound public connections.
9. The hub must never be exposed directly to the public internet.
10. Human approval is mandatory for merges, production deployment, destructive operations, privilege changes, expanded secret access and security testing outside an explicitly authorized target.
11. Prioritize one complete working worker before onboarding the other 29 machines.
12. Keep documentation, environment variables, API contracts and runbooks updated.
13. Treat the hub laptop as production infrastructure.
14. Do not use personal files or credentials from worker machines.
15. Do not silently lose task state or falsely report successful execution.
16. Do not build fake dashboard metrics or simulated agent activity.
17. Never sacrifice a working end-to-end execution path for unfinished complexity.

## 0.2 Repository and delivery rules

The initial repository is empty.

Before implementation:
- Initialize Git.
- Create the monorepo.
- Create the deployment structure.
- Pin dependencies.
- Configure environment templates.
- Create the initial architecture documentation.
- Create a working health endpoint.
- Establish automated tests and CI.

Every feature must have:
- An implementation.
- A documented contract.
- A test.
- A clear owner.
- A known failure behavior.

## 0.3 Five-day strategy

This is an integration project, not a greenfield attempt to recreate an entire AI operating system.

Reuse existing systems:

- Paperclip: agent organization, tasks, assignments, approvals, budgets and activity.
- OpenHands: coding-agent execution and isolated workspaces.
- LiteLLM: model gateway and provider routing.
- Tailscale: private networking.
- Docker: execution isolation.
- PostgreSQL: durable state.
- Next.js: SUPNUM-branded human interface.
- FastAPI: custom integration and worker bridge.

Build only the SUPNUM-specific integration, worker protocol, user interface and agent configurations.

A five-day delivery target is a functional MVP with a small, tested fleet. It is not a promise of production-grade operation for 30 simultaneous workers on every operating system.

---

# 1. MISSION AND DESIRED OUTCOME

SUPNUM AI COMMAND is a shared command center for a 22-person student team participating in Nuit de l’Info.

It combines:

- A central web dashboard.
- A human command and approval interface.
- An executive AI coordinator.
- Specialized AI teams.
- AI team ambassadors.
- A distributed pool of remote computers.
- A unified model/API gateway.
- Durable task orchestration.
- Independent review.
- Audit history.
- Real-time visibility into tasks, workers, results, tests, errors and costs.

The system must allow a human captain to submit an objective such as:

> Build the authentication and account-management module for the competition application. Follow the approved design system, add tests, document the API and report blockers.

The executive coordinator must:
1. Understand the objective.
2. Produce a structured plan.
3. Create atomic subtasks.
4. Assign work to suitable teams.
5. Respect dependencies.
6. Dispatch tasks to available workers.
7. Monitor execution.
8. Collect evidence and artifacts.
9. Request independent review.
10. Escalate important decisions to humans.
11. Produce a clear final report.

Humans must always be able to:
- See what every team and agent is doing.
- Pause or cancel work.
- Reprioritize tasks.
- Approve or reject actions.
- Inspect code and artifacts.
- Inspect logs and test evidence.
- Reassign work.
- Take over manually.
- Stop all agent activity in an emergency.

## 1.1 Definition of success

The minimum successful system is not 30 agents chatting.

It is this complete cycle:

1. A human creates an objective in SUPNUM Command.
2. The executive agent creates a structured plan.
3. Paperclip records and coordinates the tasks.
4. A remote worker receives a leased job.
5. The worker starts an isolated execution environment.
6. OpenHands executes the task using approved tools.
7. The worker returns code, artifacts, logs and test evidence.
8. An independent reviewer evaluates the result.
9. Human approval is requested when required.
10. The dashboard displays the result and complete audit history.

This must work reliably with one worker before scaling.

---

# 2. OPERATING CONSTRAINTS

The competition is a time-constrained overnight web-development event. The final theme is not known in advance.

The platform must therefore be reusable and theme-independent.

## 2.1 Team and infrastructure assumptions

- 22 human participants.
- Approximately 30 possible worker computers.
- Mixed Windows, Linux and macOS systems.
- Powerful CPUs may be available, but dedicated GPUs cannot be assumed.
- Internet connectivity may be imperfect.
- Electricity may be interrupted.
- Model-provider quotas and availability may change.
- The central hub is a Windows laptop with an Intel Core i9 14th generation / Ultra-class CPU and 32 GB RAM.
- The exact CPU, Windows version, GPU status and free disk space must be checked before deployment.

## 2.2 Design principle

**Centralize coordination; distribute computation.**

The hub:
- Stores state.
- Serves the dashboard.
- Routes model calls.
- Coordinates agents.
- Manages approvals.
- Tracks workers.
- Stores audit history.

Worker machines:
- Execute coding tasks.
- Run tests.
- Perform approved browser automation.
- Generate artifacts.
- Return results.

Do not run 30 coding agents on the hub.

An optional hub worker may be considered later, with a strict one-job concurrency limit, only after the control plane is stable.

## 2.3 Hub laptop risks

| Constraint | Required mitigation |
|---|---|
| No public IP / NAT | Tailscale or event LAN; no port forwarding |
| Power interruption | AC power, UPS or surge protection where available |
| Sleep and hibernation | Disable sleep and hibernation during operation |
| Lid close | Configure lid-close action to Do Nothing |
| Windows Update | Install updates before event; pause forced updates during event |
| Thermal throttling | Ventilation, cooling, measured concurrency |
| WSL2 memory use | Configure `.wslconfig` |
| Network failure | Ethernet preferred, backup uplink tested |
| Single point of failure | Encrypted backups and spare hub |
| Physical theft | Full-disk encryption, screen lock, supervised location |
| Reboot | Automatic startup and tested recovery |
| Windows/Linux differences | Run services in Linux containers inside WSL2 |

The hub must not be used for personal work during the competition.

---

# 3. FINAL ARCHITECTURE

```text
                         HUMAN TEAM (22)
                                |
                                |
                     SUPNUM COMMAND UI
                       Next.js + TypeScript
                                |
                       PRIVATE API ACCESS
                                |
                 +--------------+--------------+
                 |                             |
             PAPERCLIP                    SUPNUM BRIDGE
         Operational Control Plane        FastAPI Service
         - Agent organization             - HTTP adapter
         - Tasks and assignments          - Worker enrollment
         - Approvals                      - Heartbeats
         - Budgets                        - Job leasing
         - Activity history               - OpenHands adapter
         - Agent runs                     - Results and artifacts
                 |                             |
                 +--------------+--------------+
                                |
                         OPENHANDS
                     Coding Agent Runtime
                                |
                         LITELLM PROXY
                     Unified Model Gateway
                                |
                        MODEL PROVIDERS
                                |
                         TAILSCALE VPN
                                |
              +----------------+----------------+
              |                |                |
           WINDOWS            LINUX            macOS
           Worker             Worker           Worker
           Daemon             Daemon           Daemon
              |                |                |
          Docker/WSL2       Docker Engine    Docker Desktop
              |                |                |
          Git worktree      Git worktree     Git worktree
          Tests             Tests            Tests
          Artifacts         Artifacts        Artifacts
```

All control-plane services run on the Windows hub as Linux containers inside WSL2.

Workers connect outbound over Tailscale or the private event LAN.

The hub must never be exposed to the public internet.

## 3.1 Control plane

Paperclip:
- Agent organization.
- Task management.
- Assignments.
- Agent execution records.
- Approvals.
- Budgets.
- Activity history.
- Human administration.

SUPNUM Bridge:
- Paperclip HTTP adapter.
- Worker enrollment.
- Worker credentials.
- Heartbeats.
- Job leasing.
- OpenHands integration.
- Result collection.
- Event translation.
- Cancellation and recovery.

LiteLLM:
- Provider routing.
- Model aliases.
- Virtual keys.
- Usage visibility.
- Rate limits.
- Budgets and fallback policies.

PostgreSQL:
- Durable storage.
- Bridge state.
- LiteLLM database-backed features.
- Audit and job records where required.

Next.js:
- SUPNUM-branded command interface.

## 3.2 Hybrid interface

The project has two complementary interfaces.

### Interface A: SUPNUM Command

This is the primary human-facing interface.

It must contain:
- Mission overview.
- Human objective submission.
- Team and division overview.
- Worker fleet.
- Live operations.
- Task details.
- Approval queue.
- Model usage.
- Hub health.
- Emergency stop.
- Event progress.

### Interface B: Paperclip

Paperclip remains the operational console for:
- Agent configuration.
- Task records.
- Assignments.
- Agent activity.
- Run history.
- Detailed approvals.
- Budget administration.

Do not rebuild Paperclip's task-management system.

The custom UI must use supported APIs and bridge endpoints. Paperclip remains the source of truth for its task and agent records.

If authenticated API integration cannot be completed safely in five days, link to the authenticated Paperclip console rather than bypassing its authentication.

## 3.3 Why Paperclip replaces custom orchestration initially

Paperclip already provides the core operational concepts needed for this MVP:
- Agent organization.
- Task records.
- Assignments.
- Agent runs.
- Approvals.
- Budgets.
- Activity history.
- Human administration.

Therefore, do not introduce LangGraph as a second competing orchestrator during the five-day MVP.

**LangGraph is deferred.**

It may be introduced later if SUPNUM requires complex durable branching workflows, advanced checkpointing, custom dependency execution or workflow semantics that Paperclip cannot provide.

Do not operate two orchestration systems unless there is a concrete requirement.

## 3.4 Important integration boundary

Paperclip's HTTP adapter is not automatically an OpenHands adapter.

The SUPNUM Bridge must translate the Paperclip invocation into an OpenHands execution request and return the structured result.

Implement and test this integration explicitly.

Do not assume that simply placing an OpenHands URL inside Paperclip makes the two systems compatible.

---

# 4. FINAL TECHNOLOGY STACK

Use stable versions and pin all production dependencies.

| Layer | Technology | Responsibility |
|---|---|---|
| Human dashboard | Next.js + TypeScript | SUPNUM Command |
| UI styling | Tailwind CSS + accessible component library | UI |
| Control integration | FastAPI + Pydantic | SUPNUM Bridge |
| Agent management | Paperclip | Tasks, teams, agents, approvals |
| Coding runtime | OpenHands SDK / Agent Server | Coding execution |
| Model gateway | LiteLLM Proxy | Provider routing |
| Database | PostgreSQL | Durable state |
| Worker isolation | Docker | Per-task sandbox |
| Worker daemon | Python | Cross-platform execution client |
| Private network | Tailscale | Secure connectivity |
| Reverse proxy | Caddy if needed | Private HTTPS |
| Tests | Pytest, Playwright | Verification |
| Monorepo | pnpm + Python environments | Project organization |

## 4.1 Services to defer or exclude

| Technology | Decision | Reason |
|---|---|---|
| LangGraph | Defer | Avoid duplicate orchestration in MVP |
| Redis | Defer | PostgreSQL leases/outbox are sufficient initially |
| Appwrite | Exclude | Duplicates backend/persistence |
| Supabase | Exclude | Adds unnecessary services and deployment work |
| Plane | Exclude | Duplicates task management |
| n8n | Optional later | Not required for core execution |
| Dify / Langflow | Defer | No need for another workflow layer |
| Custom coding runtime | Exclude | OpenHands already supplies this capability |
| Custom model gateway | Exclude | LiteLLM already supplies this capability |

Redis may be introduced if measured event or dispatch throughput requires it.

## 4.2 Deployment principles

- PostgreSQL is the source of truth.
- Use separate databases or credentials for Paperclip, LiteLLM and the bridge.
- Keep secrets out of Git.
- Use Docker Compose.
- Pin images and dependencies.
- Use health checks.
- Keep repository and volumes inside the WSL2 Linux filesystem.
- Enforce LF line endings.
- Do not use Windows containers.
- Do not expose internal database or gateway administration ports.

---

# 5. AGENT ORGANIZATION

Create the following organization in Paperclip.

The Executive Lead coordinates the work. Human participants retain final authority.

## 5.1 Executive Division

### Executive Lead

Responsibilities:
- Interpret human objectives.
- Decompose objectives into atomic tasks.
- Identify dependencies.
- Assign divisions.
- Track deadlines and blockers.
- Request independent reviews.
- Detect conflicting changes.
- Escalate important decisions.
- Produce situation reports.

Restrictions:
- Cannot approve its own high-risk actions.
- Cannot merge or deploy without human approval.
- Cannot silently change product requirements.
- Cannot invent completed work.

## 5.2 Design Division

Roles:
- Design Director.
- UX/UI Designer.
- Design System Specialist.
- Accessibility and Visual QA Designer.

Responsibilities:
- Analyze competition theme.
- Identify target users.
- Define user journeys.
- Create information architecture.
- Define visual direction.
- Define design tokens.
- Produce component specifications.
- Define responsive behavior.
- Review screenshots and frontend implementation.

Deliverables:
- User journeys.
- Page inventory.
- Design tokens.
- Component inventory.
- Responsive rules.
- Accessibility requirements.
- Approved screen specifications.

## 5.3 Frontend Division

Roles:
- Frontend Lead.
- Frontend Implementer.
- Frontend QA Specialist.

Responsibilities:
- Next.js implementation.
- Component architecture.
- Responsive design.
- Accessibility.
- API integration.
- Loading and error states.
- Frontend testing.
- Visual regression checks.

## 5.4 Backend Division

Roles:
- Backend Lead.
- API Engineer.
- Database Engineer.
- Integration Engineer.

Responsibilities:
- FastAPI.
- PostgreSQL.
- Data models.
- API contracts.
- Authentication integration.
- Worker bridge.
- Task and event integration.
- Database migrations.
- API tests.

## 5.5 Security Division

Roles:
- Security Lead.
- Security Reviewer.

Responsibilities:
- Threat modeling.
- Authentication and authorization review.
- Secret handling.
- Container isolation.
- Network restrictions.
- Dependency review.
- Authorized security testing.

Restrictions:
- Security testing is limited to project-owned local systems or explicitly authorized staging environments.
- No uncontrolled public-internet testing.
- No unauthorized exploitation.

## 5.6 QA Division

Roles:
- QA Lead.
- Test Engineer.

Responsibilities:
- Acceptance criteria.
- Unit and integration testing.
- Browser tests.
- Cross-platform worker tests.
- Regression.
- Failure simulation.
- Independent verification.

The QA reviewer must not be the sole author of the implementation being reviewed.

## 5.7 Integration Division

Roles:
- Integration Lead.
- Release Engineer.

Responsibilities:
- Branch coordination.
- Git integration.
- Merge conflict management.
- Release candidate.
- Deployment checklist.
- Backup verification.
- Final delivery.

## 5.8 Ambassadors

Each division has an ambassador.

Responsibilities:
- Report status.
- Report blockers.
- Summarize progress.
- Communicate with the Executive Lead.
- Escalate risks to the human captain.

## 5.9 Human roles

Suggested human permissions:

| Role | Permissions |
|---|---|
| Captain | Full project control and approval |
| Administrator | Infrastructure, accounts, workers and configuration |
| Division Lead | Division tasks and assignments |
| Reviewer | Review and approve permitted tasks |
| Member | Submit work, inspect assigned tasks |
| Observer | Read-only access |

The exact distribution across 22 participants is decided by the team.

---

# 6. WORKER SYSTEM

The platform targets approximately 30 worker computers.

Supported operating systems:
- Windows 11.
- Ubuntu/Linux.
- macOS.

## 6.1 Worker lifecycle

1. Administrator creates a one-time enrollment token.
2. Worker owner installs the daemon.
3. Worker enrolls over HTTPS.
4. Server validates the token.
5. Server issues a unique revocable worker credential.
6. Worker stores the credential securely.
7. Worker sends heartbeat approximately every 20 seconds.
8. Worker polls approximately every 5 seconds with jitter/backoff.
9. Server leases a job.
10. Worker creates an isolated workspace.
11. Worker executes the assigned task.
12. Worker reports progress.
13. Worker returns results and artifacts.
14. Server verifies lease ownership and result integrity.
15. Worker cleans temporary execution resources.

## 6.2 Worker daemon

Implement one Python codebase for all operating systems.

Responsibilities:
- Enrollment.
- Authentication.
- Heartbeat.
- Capability reporting.
- Job polling.
- Lease renewal.
- Execution management.
- Progress reporting.
- Result upload.
- Cancellation.
- Reconnection.
- Local result buffering.
- Cleanup.

## 6.3 Installers

Provide:

- `install-worker.ps1` for Windows.
- `install-worker.sh` for Linux.
- `install-worker.sh` for macOS, with OS-specific checks.
- Uninstall scripts.
- Update instructions.

Each installer must check:
- OS and version.
- CPU architecture.
- Python.
- Docker availability.
- Docker version.
- Memory.
- Disk.
- Tailscale connectivity.
- Runtime health.

A worker may enroll even when Docker is unavailable, but it must be marked:

`ONLINE_NOT_EXECUTION_READY`

It must not receive untrusted execution jobs until its required isolation runtime is healthy.

## 6.4 Execution targets

| OS | Initial execution environment |
|---|---|
| Windows | Docker Desktop with WSL2 backend |
| Linux | Docker Engine |
| macOS | Docker Desktop |

Test each operating system on a real machine.

Do not claim full support merely because an installer script exists.

## 6.5 Worker capability report

Every worker reports:
- Worker ID.
- Name.
- OS and version.
- Architecture.
- CPU cores.
- Available RAM.
- Available disk.
- Docker availability.
- Docker version.
- Runtime version.
- Supported task types.
- Current load.
- Last heartbeat.
- Health status.
- Current job.

Do not collect unrelated personal files or browsing history.

## 6.6 Recommended initial settings

| Setting | Initial value |
|---|---|
| Heartbeat | 20 seconds |
| Poll interval | 5 seconds |
| Poll jitter | Enabled |
| Initial lease | 90 seconds |
| Lease renewal | During execution |
| Hub outage grace | 10 minutes |
| Retry attempts | 3 |
| Initial global concurrency | 2–4 jobs |
| Later concurrency | 8–12 if measured stable |

Do not assume that 30 enrolled workers means 30 simultaneous model calls.

## 6.7 Worker job contract

Every job contains:
- Job ID.
- Task ID.
- Attempt number.
- Idempotency key.
- Agent role.
- Objective.
- Acceptance criteria.
- Repository.
- Branch/worktree instructions.
- Allowed tools.
- Allowed network destinations.
- Time limit.
- Model alias.
- Resource limits.
- Required result schema.
- Cancellation behavior.

Every result contains:
- Job ID.
- Worker ID.
- Status.
- Summary.
- Failure reason if applicable.
- Changed files.
- Branch or commit reference.
- Test commands.
- Test results.
- Exit codes.
- Logs.
- Artifact references.
- Usage metadata where available.
- Start and finish timestamps.
- Human decision requested, if any.

## 6.8 Isolation

- Use a dedicated workspace per task.
- Use Git worktrees.
- Use Docker containers.
- Never mount the host Docker socket into untrusted agent containers.
- Never run untrusted agents as privileged host users.
- Apply CPU, memory, disk and time limits.
- Avoid mounting the worker's home directory.
- Use task-scoped credentials.
- Restrict network access where practical.
- Cancellation must stop the task process and container.
- Preserve evidence before cleanup.

---

# 7. TASK ORCHESTRATION AND EXECUTION

Paperclip is the primary operational orchestrator for the MVP.

The bridge manages execution integration and worker scheduling.

## 7.1 Task states

Use explicit task states:

- `DRAFT`
- `PENDING_APPROVAL`
- `READY`
- `QUEUED`
- `LEASED`
- `RUNNING`
- `REVIEW`
- `NEEDS_HUMAN`
- `BLOCKED`
- `SUCCEEDED`
- `FAILED`
- `CANCELLED`

Enforce legal state transitions server-side.

## 7.2 Task planning

Every task must contain:
- Objective.
- Context.
- Owner division.
- Assigned agent.
- Dependencies.
- Priority.
- Acceptance criteria.
- Deadline or time budget.
- Risk level.
- Required tools.
- Required reviewer.
- Human approval requirement.

Tasks should be small enough to execute and verify independently.

## 7.3 Complete task lifecycle

1. Human submits objective in SUPNUM Command.
2. Executive Lead interprets and decomposes the objective.
3. Paperclip records tasks and dependencies.
4. Tasks are assigned to agents.
5. Paperclip invokes the SUPNUM HTTP adapter.
6. Bridge validates the invocation.
7. Bridge persists the job.
8. Worker polls and claims the job.
9. Worker creates an isolated workspace.
10. OpenHands executes the task.
11. Worker runs tests.
12. Worker returns structured results.
13. Bridge verifies the lease and result.
14. Independent reviewer evaluates the work.
15. Failed review creates a corrective task.
16. High-risk work waits for human approval.
17. Approved work is integrated.
18. Final status and evidence are recorded.

## 7.4 Paperclip/OpenHands adapter

This is a critical custom component.

Implement an authenticated Paperclip-compatible HTTP adapter endpoint.

The bridge must:
- Accept a Paperclip invocation.
- Validate its identity and payload.
- Retrieve task context.
- Validate required fields.
- Create an execution job.
- Dispatch to a capable worker.
- Track execution.
- Collect results.
- Return the result in the expected adapter format.

Do not assume the Paperclip HTTP adapter automatically speaks the OpenHands API.

Test the adapter with a real coding task.

For the MVP, bound task duration and verify the HTTP adapter's timeout behavior. If long-running asynchronous runs require a different adapter lifecycle, document and implement that as a separate hardening milestone.

## 7.5 Independent review

Every implementation task should have a review stage.

1. Worker returns result.
2. System validates required evidence.
3. Independent reviewer inspects the output.
4. Reviewer returns approve, reject or needs-human.
5. Failed review creates corrective work.
6. Human approves sensitive changes.
7. Approved work moves to integration.

The authoring agent cannot be the sole reviewer.

## 7.6 Parallel execution

Only parallelize tasks with clear boundaries.

Examples:
- Design and backend API contract may proceed in parallel after shared requirements are agreed.
- Frontend work can begin after its interface contract is approved.
- Independent test suites may run in parallel.

Do not allow agents to edit overlapping files without coordination.

---

# 8. MODEL GATEWAY AND PROVIDERS

LiteLLM is the single model gateway.

All agent model calls should go through it.

Provider API keys remain on the hub and are never copied to worker machines.

## 8.1 Potential providers

Provider slots may include:
- DeepSeek.
- Qwen.
- GLM.
- NVIDIA-hosted models.
- Google AI services where terms and quotas permit.
- JEV, pending exact provider details.

Do not assume that a model name corresponds to an available API model ID.

Verify the actual account catalog, endpoint and protocol.

## 8.2 Model aliases

Create these logical aliases:

| Alias | Purpose |
|---|---|
| `reasoning-strong` | Executive planning and architecture |
| `coding-fast` | Routine implementation |
| `review-independent` | Code review and test analysis |
| `vision-design` | Screenshot and design critique |
| `low-cost-general` | Summaries and routine reports |

The actual provider/model behind each alias must be configurable.

## 8.3 Routing policy

- Use the strongest suitable model for complex planning.
- Use cost-effective models for routine implementation.
- Prefer a different model/provider for independent review when feasible.
- Use vision-capable models for screenshot analysis.
- Use compatible fallbacks.
- Configure cooldowns.
- Use bounded retries.
- Record provider, model ID, alias, latency, usage and estimated cost.

## 8.4 Cost controls

Implement:
- Per-agent virtual keys.
- Team budgets.
- Global daily budget.
- Event-wide budget.
- Rate limits.
- Concurrency limits.
- Alerts.
- Hard budget pause.
- Human approval for budget increases.

Use LiteLLM's database-backed configuration for features requiring persistent virtual keys and budget enforcement.

Test actual enforcement under concurrent requests.

Do not claim exact cost accounting when a provider does not provide reliable usage or pricing data. Label estimates as estimates.

## 8.5 Provider configuration

For each provider, document:
- Provider name.
- Base URL.
- Exact model ID.
- API protocol.
- Authentication variable name.
- Rate limits.
- Context window.
- Input/output pricing.
- Tool/function calling support.
- Vision capability.
- Known restrictions.

Never commit real API keys.

---

# 9. DATABASE AND PERSISTENCE

Use PostgreSQL as the durable source of truth.

Paperclip maintains its own operational data.

The SUPNUM Bridge should use a separate database/schema for its own worker and dispatch state.

Minimum bridge entities:

- `workers`
- `worker_credentials`
- `worker_capabilities`
- `worker_heartbeats`
- `jobs`
- `job_attempts`
- `job_leases`
- `job_events`
- `artifacts`
- `approvals` where bridge-specific
- `model_usage` where bridge-specific
- `audit_logs`
- `outbox_events`
- `system_settings`

Use UUIDs or another consistent non-guessable identifier strategy.

Requirements:
- Password hashes use a modern password-hashing algorithm.
- Store credential hashes, not reusable raw enrollment tokens.
- Encrypt sensitive stored values.
- Add timestamps.
- Record actor IDs for sensitive actions.
- Use foreign keys and transactions.
- Index worker availability and lease expiration.
- Define log and artifact retention.

Do not store provider API secrets in task records or agent prompts.

## 9.1 Queue strategy

For the five-day MVP:
- Use PostgreSQL-backed job records.
- Use leases.
- Use idempotency keys.
- Use a transactional outbox for events that must not be lost.
- Add Redis only if measured throughput justifies it.

Redis is not required for the initial worker lifecycle.

---

# 10. SUPNUM BRIDGE API

Use FastAPI, Pydantic and OpenAPI.

The bridge is responsible for worker-specific operations and the Paperclip/OpenHands integration.

Suggested endpoint groups:

## 10.1 Health

- `GET /health`
- `GET /ready`
- `GET /v1/system`
- `GET /v1/system/events`
- `GET /v1/system/hub`

## 10.2 Worker enrollment

- `POST /v1/workers/enroll`
- `GET /v1/workers/me`
- `POST /v1/workers/heartbeat`
- `POST /v1/workers/revoke`

## 10.3 Worker jobs

- `GET /v1/workers/jobs/next`
- `POST /v1/workers/jobs/{job_id}/renew`
- `POST /v1/workers/jobs/{job_id}/progress`
- `POST /v1/workers/jobs/{job_id}/complete`
- `POST /v1/workers/jobs/{job_id}/fail`
- `POST /v1/workers/jobs/{job_id}/cancel-ack`

## 10.4 Worker administration

- `GET /v1/admin/workers`
- `GET /v1/admin/workers/{worker_id}`
- `POST /v1/admin/workers/{worker_id}/revoke`
- `POST /v1/admin/workers/{worker_id}/pause`

## 10.5 Job administration

- `GET /v1/jobs`
- `GET /v1/jobs/{job_id}`
- `POST /v1/jobs/{job_id}/cancel`
- `POST /v1/jobs/{job_id}/retry`

## 10.6 Model usage

- `GET /v1/models`
- `GET /v1/usage`
- `GET /v1/budgets`

Every endpoint must enforce authentication and permissions.

Worker endpoints must validate:
- Worker credentials.
- Job ownership.
- Lease validity.
- Idempotency.
- Result schema.

Do not duplicate Paperclip endpoints unnecessarily.

---

# 11. HYBRID COMMAND DASHBOARD

Build a professional, fast and clear interface.

It must work on laptop screens and remain usable on mobile.

## 11.1 Command overview

Show:
- Overall project status.
- Active tasks.
- Completed tasks.
- Blocked tasks.
- Pending approvals.
- Online/offline workers.
- Active agents.
- Model-provider health.
- Estimated usage.
- Budget remaining.
- Hub laptop health.
- Recent critical events.

## 11.2 Live operations

Show:
- Task board.
- Active jobs.
- Worker assignment.
- Agent division.
- Runtime and progress.
- Logs.
- Last update.
- Pause/cancel controls.

## 11.3 Teams and agents

Show:
- Executive Lead.
- Design.
- Frontend.
- Backend.
- Security.
- QA.
- Integration.
- Ambassadors.

Show agent role, status, model alias and permissions.

## 11.4 Worker fleet

Show:
- Worker name and ID.
- Operating system.
- CPU.
- RAM.
- Docker/runtime status.
- Last heartbeat.
- Current job.
- Health.
- Revocation controls.

## 11.5 Task details

Show:
- Objective.
- Acceptance criteria.
- Dependencies.
- Assigned agent.
- Assigned worker.
- Timeline.
- Events.
- Changed files.
- Artifacts.
- Test evidence.
- Review result.
- Approval history.
- Logs.
- Failure reasons.

## 11.6 Approvals

Show a queue for:
- High-risk plans.
- Sensitive tool access.
- Merge/release.
- Production deployment.
- Destructive migrations.
- Security scope.
- Budget increases.

## 11.7 Model usage

Show:
- Provider/model.
- Requests.
- Token usage where available.
- Latency.
- Errors.
- Estimated cost.
- Budget remaining.
- Rate-limit/cooldown state.

## 11.8 UI quality

- No fake metrics.
- Unknown values must appear as unknown.
- Display timestamps in the selected timezone.
- Distinguish live and stale data.
- Accessible contrast.
- Keyboard navigation.
- Empty/loading/error/offline states.
- Confirmation for dangerous actions.
- Emergency stop must be easy to find.
- Appropriate permissions must still be enforced.

---

# 12. SECURITY ARCHITECTURE

Security is a core requirement.

## 12.1 Network

- Hub is private-only.
- No router port forwarding.
- No UPnP.
- No public DNS record pointing to the hub.
- Only the intended reverse-proxy port is reachable.
- PostgreSQL is internal only.
- LiteLLM administration is internal only.
- Workers connect outbound.
- Tailscale Grants/ACLs enforce least privilege.
- Windows Defender Firewall remains enabled.
- Remote Desktop and SSH are not exposed on the public internet.

## 12.2 Hub laptop

- Full-disk encryption.
- Dedicated local account.
- Automatic screen lock.
- Supervised location.
- No personal work during event.
- AC power.
- Wired Ethernet preferred.
- Backup uplink tested.
- Encrypted external backups.
- Spare hub prepared.
- Automatic service recovery tested.

## 12.3 Identity and permissions

- Separate administrator, captain, division lead, reviewer and read-only roles.
- Secure authentication.
- Short-lived access tokens where applicable.
- Secure refresh handling.
- Unique worker credentials.
- One-time enrollment tokens.
- Immediate worker revocation.
- Rate limiting.
- Brute-force protection.
- Audit sensitive operations.

## 12.4 Secrets

- Never commit `.env`.
- Use strong random secrets.
- Use Docker secrets or protected files.
- Redact secrets from logs.
- Never expose provider keys to workers.
- Use task-scoped repository credentials.
- Do not send secrets in prompts.

## 12.5 Agent permissions

- Explicit tool allowlists.
- Network allowlists where practical.
- No unrestricted shell on the hub.
- No Docker socket inside untrusted agent containers.
- No unrestricted filesystem access.
- No automatic production deployment.
- Human approval for irreversible actions.

## 12.6 Audit

Record:
- Who initiated an action.
- Task and agent involved.
- Worker involved.
- Tools used.
- Approval granted.
- Changes made.
- Timestamp.
- Success or failure.

## 12.7 Mandatory human approvals

Require human approval for:
- Merge.
- Release.
- Production deployment.
- Destructive operations.
- Privilege changes.
- Expanded secret access.
- Security testing outside approved scope.
- Budget increases.

---

# 13. HUB LAPTOP DEPLOYMENT

The hub is a Windows laptop running Linux containers under WSL2.

## 13.1 Initial environment

Default:
- Windows 11.
- WSL2.
- Ubuntu 24.04.
- Docker Engine and Compose plugin inside WSL2.
- Tailscale.
- Private Git repository.

Docker Desktop is an acceptable alternative if tested.

## 13.2 WSL2 resource settings

Suggested starting point:

```ini
[wsl2]
memory=16GB
swap=8GB
```

Adjust processor limits after checking the CPU's core layout.

The hub must leave enough resources for Windows and the dashboard browser.

Repository and Docker volumes must live inside the WSL2 Linux filesystem, not `/mnt/c`.

## 13.3 Resource discipline

Measure actual memory and CPU usage.

Suggested starting estimates:
- PostgreSQL: 1–2 GB.
- LiteLLM: 0.7–1 GB.
- Bridge: 0.5–1 GB.
- Paperclip: measure after installation.
- Next.js: 0.5–1 GB.
- Caddy: approximately 100–150 MB if used.

These are planning estimates, not guarantees.

Suggested minimum free disk: 100 GB, adjusted to artifact volume and measured needs.

## 13.4 Startup and recovery

The system must start after reboot without requiring an interactive login.

Preferred approach:
- WSL2 with systemd.
- Docker Compose services.
- Windows Scheduled Task at startup.
- Tested health and readiness checks.

Test:
- Reboot.
- Windows forced restart.
- WSL2 restart.
- Docker restart.
- Network interruption.
- Sleep/wake.
- AC power loss.
- Hub disk pressure.
- Sustained thermal load.

## 13.5 TLS and network

Default:
- Tailscale on hub, workers and administrators.
- Workers use hub MagicDNS name.
- Caddy with a certificate for the Tailscale name, or another tested private TLS method.

LAN-only fallback:
- DHCP reservation or static IP.
- Caddy internal CA.
- Install the trusted root certificate on every worker/browser.

Public access is not part of the default architecture.

---

# 14. BACKUP AND FAILOVER

The hub laptop is a single point of failure.

Required:
- Database backup at least hourly during rehearsal and event.
- Encrypted backup to external drive.
- Copy backup to a second machine over Tailscale.
- Back up configuration separately.
- Push competition repository to Git remote frequently.
- Prepare a spare laptop.
- Document restore.
- Time the restore.
- Test worker reconnection after failover.

The hub name used by workers must be repointable.

The captain decides when to fail over.

---

# 15. REPOSITORY STRUCTURE

Initialize the following monorepo:

```text
supnum-ai-command/
├── README.md
├── PROJECT_SPEC.md
├── .env.example
├── .gitignore
├── .gitattributes
├── pnpm-workspace.yaml
├── package.json
├── compose.yaml
│
├── apps/
│   └── command-ui/
│       ├── app/
│       ├── components/
│       ├── hooks/
│       ├── lib/
│       ├── public/
│       └── package.json
│
├── services/
│   └── bridge/
│       ├── app/
│       │   ├── main.py
│       │   ├── api/
│       │   ├── adapters/
│       │   ├── auth/
│       │   ├── core/
│       │   ├── db/
│       │   ├── models/
│       │   ├── schemas/
│       │   ├── services/
│       │   └── tests/
│       └── requirements.txt
│
├── workers/
│   └── daemon/
│       ├── supnum_worker/
│       ├── adapters/
│       ├── installers/
│       ├── tests/
│       └── requirements.txt
│
├── packages/
│   ├── contracts/
│   └── agent-definitions/
│
├── infra/
│   ├── compose/
│   ├── paperclip/
│   ├── litellm/
│   ├── caddy/
│   ├── backup/
│   ├── scripts/
│   └── windows/
│       ├── setup-hub.ps1
│       └── .wslconfig
│
├── scripts/
│   ├── bootstrap/
│   ├── smoke/
│   └── backup/
│
├── tests/
│   ├── integration/
│   ├── end-to-end/
│   ├── security/
│   └── load/
│
└── docs/
    ├── architecture.md
    ├── api.md
    ├── worker-installation.md
    ├── hub-setup-windows.md
    ├── security.md
    ├── operations-runbook.md
    ├── troubleshooting.md
    ├── competition-playbook.md
    └── acceptance-report.md
```

Do not create placeholder modules merely to fill the directory tree.

Every module must have a clear purpose.

---

# 16. FIVE-DAY IMPLEMENTATION PLAN

The repository is empty. Start from a clean scaffold.

The goal is a working vertical slice, not a collection of incomplete features.

## DAY 1 — FOUNDATION AND CONTROL PLANE

### Objective

A private, persistent control plane with a working administrator interface.

### Tasks

1. Initialize private Git repository.
2. Create the monorepo.
3. Configure WSL2 Ubuntu 24.04.
4. Configure Docker.
5. Verify hub virtualization and resource limits.
6. Deploy PostgreSQL.
7. Install Paperclip.
8. Configure Paperclip authentication.
9. Disable Paperclip telemetry.
10. Create SUPNUM organization.
11. Create human roles and divisions.
12. Deploy LiteLLM.
13. Configure Tailscale.
14. Configure private networking.
15. Create `.env.example`.
16. Create encrypted backup procedure.
17. Test database backup and restore.
18. Create service health checks.

### Day 1 deliverables

- Working Git repository.
- Working Docker Compose deployment.
- Paperclip authenticated.
- PostgreSQL persistent.
- SUPNUM organization configured.
- Tailscale connectivity.
- LiteLLM reachable internally.
- Backup and restore tested.
- Setup documentation.

### Day 1 exit criteria

After restarting the hub:
- Paperclip recovers.
- PostgreSQL recovers.
- Administrator can log in.
- Existing records remain.
- No internal service is publicly exposed.

---

## DAY 2 — WORKER BRIDGE AND ONE REAL EXECUTION

### Objective

One remote worker can execute a real coding task.

### Tasks

1. Create FastAPI bridge.
2. Implement health/readiness.
3. Implement one-time worker enrollment.
4. Implement credential issuance.
5. Implement credential revocation.
6. Implement heartbeat.
7. Implement capability reporting.
8. Implement job polling.
9. Implement leasing.
10. Implement lease renewal.
11. Implement progress updates.
12. Implement completion.
13. Implement failure reporting.
14. Implement cancellation.
15. Implement idempotency.
16. Implement Paperclip HTTP adapter.
17. Install OpenHands on one Linux worker.
18. Configure OpenHands through LiteLLM.
19. Implement task-specific workspace.
20. Implement Git worktree.
21. Execute a real coding task.
22. Run tests.
23. Return artifacts and evidence.

### Day 2 deliverables

- Working bridge.
- Worker protocol.
- Linux worker.
- OpenHands integration.
- Paperclip adapter.
- Real task result.
- Test evidence.
- Worker documentation.

### Day 2 exit criteria

A human objective reaches a real remote worker.

The worker executes code in isolation, runs tests and returns a structured result.

No simulated completion is accepted.

---

## DAY 3 — HYBRID INTERFACE AND CROSS-PLATFORM WORKERS

### Objective

Humans can operate the platform and all three OS families can enroll.

### Tasks

1. Build SUPNUM Command UI.
2. Build command overview.
3. Build objective submission.
4. Build task detail view.
5. Build worker fleet view.
6. Build live operations.
7. Build approval queue.
8. Build emergency stop/revoke controls.
9. Connect UI to real Paperclip/bridge data.
10. Build Windows installer.
11. Build Linux installer.
12. Build macOS installer.
13. Test Windows enrollment.
14. Test Windows execution.
15. Test Linux execution.
16. Test macOS enrollment and runtime readiness.
17. Execute a macOS task if a physical Mac is available.
18. Test 2–4 concurrent jobs.
19. Implement stale/offline indicators.

### Day 3 deliverables

- SUPNUM Command interface.
- Windows worker.
- Linux worker.
- macOS worker.
- Cross-platform test report.
- Live worker fleet.
- Real task data in dashboard.

### Day 3 exit criteria

The interface uses real data.

Windows and Linux execution works.

macOS test status is honestly recorded.

No fabricated metrics are displayed.

---

## DAY 4 — AGENT TEAMS, REVIEW AND SECURITY

### Objective

The platform coordinates specialized agents and enforces human control.

### Tasks

1. Configure Executive Lead.
2. Configure Design division.
3. Configure Frontend division.
4. Configure Backend division.
5. Configure Security division.
6. Configure QA division.
7. Configure Integration division.
8. Configure ambassadors.
9. Define role-specific prompts.
10. Define tool permissions.
11. Define model aliases.
12. Define budget policies.
13. Implement task decomposition.
14. Implement dependency rules.
15. Implement independent review.
16. Implement corrective task flow.
17. Implement human approvals.
18. Test budget enforcement.
19. Test provider outage.
20. Test rate limits.
21. Test worker disconnect.
22. Test lease recovery.
23. Test duplicate result delivery.
24. Test emergency stop.
25. Test worker revocation.
26. Audit secrets and network exposure.
27. Verify container isolation.

### Day 4 deliverables

- Agent organization.
- Agent role definitions.
- Review workflow.
- Approval workflow.
- Security report.
- Failure handling.
- Budget tests.

### Day 4 exit criteria

- High-risk actions cannot bypass approval.
- Independent review is enforced.
- Disconnected jobs are recoverable.
- Workers cannot access unrelated credentials.
- Budget limits are tested.

---

## DAY 5 — REHEARSAL, RECOVERY AND RELEASE

### Objective

A repeatable demonstration and operationally recoverable release.

### Tasks

1. Run full human-to-worker workflow.
2. Reboot hub.
3. Verify automatic service recovery.
4. Restore from encrypted backup.
5. Test provider outage.
6. Test provider rate limit.
7. Test network loss.
8. Test worker reconnection.
9. Test emergency stop.
10. Test worker revocation.
11. Test budget exhaustion.
12. Test approval rejection.
13. Test cancellation.
14. Test clean worker installation.
15. Run API tests.
16. Run worker tests.
17. Run integration tests.
18. Run Playwright end-to-end tests.
19. Run security checks.
20. Freeze dependency versions.
21. Freeze release candidate.
22. Complete runbooks.
23. Complete troubleshooting documentation.
24. Prepare demonstration.

### Day 5 deliverables

- Tested MVP.
- Release candidate.
- Deployment instructions.
- Worker installers.
- Backup/restore procedure.
- Security report.
- Test report.
- Demo script.
- Known limitations report.

### Day 5 exit criteria

A second person can:
1. Start the system.
2. Log in.
3. Enroll a worker.
4. Submit a task.
5. Observe execution.
6. Inspect artifacts.
7. Review the result.
8. Approve or reject.
9. Recover from a documented failure.

---

# 17. ACCEPTANCE TEST CHECKLIST

A feature is complete only after a test passes.

## 17.1 Control plane

- [ ] Paperclip authenticated.
- [ ] SUPNUM organization configured.
- [ ] Human roles configured.
- [ ] Task creation works.
- [ ] Task assignment works.
- [ ] Activity history persists.
- [ ] Database survives restart.
- [ ] Backup restore succeeds.

## 17.2 Workers

- [ ] One-time enrollment works.
- [ ] Reused enrollment token is rejected.
- [ ] Worker credentials are unique.
- [ ] Worker revocation works.
- [ ] Heartbeat works.
- [ ] Offline detection works.
- [ ] Job leasing works.
- [ ] Lease renewal works.
- [ ] Duplicate completion is idempotent.
- [ ] Cancellation stops execution.
- [ ] Worker cannot access another worker's jobs.

## 17.3 Execution

- [ ] OpenHands executes a real task.
- [ ] Workspace is isolated.
- [ ] Git worktree is created.
- [ ] Tests execute.
- [ ] Artifacts are returned.
- [ ] Logs are returned.
- [ ] Failure is reported honestly.
- [ ] Timeout works.
- [ ] Cancellation works.

## 17.4 Cross-platform

- [ ] Windows enrollment tested.
- [ ] Windows execution tested.
- [ ] Linux enrollment tested.
- [ ] Linux execution tested.
- [ ] macOS enrollment tested.
- [ ] macOS execution tested or clearly marked pending.

## 17.5 Orchestration and review

- [ ] Executive Lead creates structured subtasks.
- [ ] Dependencies are respected.
- [ ] Parallel tasks work.
- [ ] Reviewer is independent from author.
- [ ] Review rejection creates corrective work.
- [ ] Human approval pauses sensitive actions.
- [ ] Human approval resumes permitted work.
- [ ] Task state survives process restart.

## 17.6 Models and budgets

- [ ] Provider connectivity tested.
- [ ] Exact model IDs verified.
- [ ] Invalid model IDs fail clearly.
- [ ] Rate limits handled.
- [ ] Fallbacks tested.
- [ ] Usage recorded where available.
- [ ] Budget thresholds tested.
- [ ] Hard budget pause tested.
- [ ] Secrets never appear in logs.

## 17.7 Security

- [ ] Database not public.
- [ ] LiteLLM administration not public.
- [ ] Only intended reverse-proxy port is exposed.
- [ ] No public router port forwarding.
- [ ] Hub disk encrypted.
- [ ] Worker credentials revocable.
- [ ] RBAC enforced server-side.
- [ ] Sensitive actions require approval.
- [ ] Security tests remain within authorized scope.
- [ ] Backup restoration tested.

## 17.8 Hub laptop

- [ ] Services recover after reboot.
- [ ] No interactive login is required for startup.
- [ ] Sleep and hibernation controlled.
- [ ] AC/battery status visible where available.
- [ ] Network interruption tested.
- [ ] Worker reconnect tested.
- [ ] WSL2 limits measured.
- [ ] Thermal behavior measured.
- [ ] Spare hub restore tested.

## 17.9 Dashboard

- [ ] Live task status.
- [ ] Live worker status.
- [ ] Stale/offline distinction.
- [ ] Approval queue.
- [ ] Logs.
- [ ] Artifacts.
- [ ] Dangerous-action confirmation.
- [ ] Loading states.
- [ ] Empty states.
- [ ] Error states.
- [ ] Mobile usability.

---

# 18. EXPLICITLY DEFERRED FEATURES

These features must not displace the end-to-end execution path during the five-day sprint:

- 30 simultaneous coding agents.
- Full custom replacement for Paperclip.
- LangGraph orchestration unless a concrete requirement proves it necessary.
- Redis before measured need.
- Appwrite.
- Supabase.
- Plane.
- n8n core integration.
- Complex observability stack.
- Multi-hub active-active failover.
- Local LLM inference as a required dependency.
- Automatic production deployment.
- Arbitrary public-internet security testing.
- Advanced analytics.
- Full enterprise RBAC beyond actual requirements.
- Full custom agent runtime.
- Large-scale load testing before one-worker reliability.

The initial target is 2–4 concurrent jobs, with expansion to 8–12 only after measured reliability and provider limits permit.

---

# 19. RISK REGISTER

| Risk | Mitigation |
|---|---|
| Paperclip/OpenHands incompatibility | Explicit tested bridge |
| Paperclip adapter timeout | Bounded MVP tasks; document async hardening |
| Hub laptop failure | Encrypted backup and spare hub |
| Hub overheating | Cooling and concurrency limits |
| Hub sleep | Power configuration |
| Windows forced restart | Updates controlled and reboot recovery tested |
| Network outage | Tailscale reconnect and backup uplink |
| Worker crash | Lease expiry and retry |
| Duplicate results | Idempotency keys |
| Provider outage | LiteLLM fallback and cooldown |
| Runaway costs | Database-backed budgets and hard pause |
| Docker unavailable | Worker not execution-ready |
| Malicious task code | Isolated container and restricted access |
| Overlapping code changes | Git worktrees and file ownership |
| False completion | Required test evidence and independent review |
| Security scope violation | Human approval and explicit target allowlist |
| Single point of failure | Backup and failover rehearsal |

---

# 20. COMPETITION NIGHT PLAYBOOK

## Before the theme is announced

- Confirm all 22 human participants.
- Confirm roles and division leads.
- Confirm available worker machines.
- Test Windows, Linux and macOS connectivity.
- Verify provider credentials and quotas.
- Verify backups.
- Verify emergency stop.
- Freeze dependencies.
- Run a full rehearsal.
- Prepare a clean project template.
- Confirm merge/release approvers.
- Confirm the spare hub.
- Confirm event power and network.
- Confirm the hub is on AC and wired Ethernet where possible.
- Confirm workers connect over Tailscale.
- Confirm the hub is not publicly exposed.

## When the theme is announced

1. Captain enters the theme and competition requirements.
2. Executive Lead summarizes requirements.
3. Executive Lead proposes an implementation plan.
4. Human captain approves scope and priorities.
5. Design division defines users, journeys and visual direction.
6. Backend and frontend agree on API contracts.
7. Executive Lead delegates bounded tasks.
8. Workers execute independent tasks in parallel.
9. QA validates completed features.
10. Security reviews high-risk areas.
11. Integration maintains a working release candidate.
12. Captain reviews the final product.
13. Human team submits according to official rules.

## Operational rules

- Maintain one known-good release candidate.
- Avoid broad refactors late in the event.
- Stop starting new features when integration risk becomes too high.
- Reserve human capacity for debugging and final submission.
- Maintain a manual fallback if model providers fail.
- Keep final submission under human control.
- Do not reboot or reconfigure the hub during the event except through the runbook.
- The captain decides when to fail over.

---

# 21. FINAL HANDOVER DELIVERABLES

At completion, provide:

1. Private Git repository.
2. Complete source code.
3. Docker Compose deployment.
4. Database migrations and backup scripts.
5. Windows/WSL2 hub setup instructions.
6. Worker installers for tested operating systems.
7. Worker daemon.
8. Paperclip configuration.
9. SUPNUM Bridge and HTTP adapter.
10. OpenHands execution integration.
11. LiteLLM configuration with verified provider slots.
12. SUPNUM Command UI with real data.
13. Authentication and permission configuration.
14. API documentation.
15. Agent role definitions and prompts.
16. Automated unit tests.
17. Integration tests.
18. End-to-end tests.
19. Security review report.
20. Backup, restore and hub failover instructions.
21. Operations runbook.
22. Troubleshooting guide.
23. Known limitations.
24. Reproducible demonstration.
25. Final acceptance report.

The final report must separate:

- Implemented and tested.
- Implemented but not fully tested.
- Not implemented.
- Blocked by missing credentials or infrastructure.
- Known risks.

Never present an untested feature as complete.

---

# 22. REQUIRED OWNER INPUTS

Use sensible defaults unless a missing input blocks implementation.

| Input | Required when | Notes |
|---|---|---|
| Exact hub CPU | Deployment | Verify actual model |
| Windows version | Deployment | Confirm Windows 11 edition/build |
| Free disk space | Deployment | Aim for at least 100 GB free |
| Virtualization | Deployment | Must be enabled |
| Tailscale access | Networking | Tailnet admin or LAN fallback |
| Venue network | Rehearsal | Ethernet, uplink, backup uplink |
| Power | Rehearsal | AC, UPS/surge protection if available |
| Backup device | Resilience | External drive |
| Spare machine | Failover | Second laptop/computer |
| Git repository | Collaboration | Private repository preferred |
| Admin email | Initial account | Team-controlled address |
| Provider credentials | Model execution | Store securely on hub |
| Exact model IDs | Model routing | Verify provider account |
| JEV details | Optional provider | Exact base URL, model ID and auth |
| Worker OS versions | Testing | Confirm actual devices |
| Competition rules | Final release | Follow official organizer instructions |

Never ask the owner to paste passwords, API keys or recovery keys into source files or prompts.

---

# 23. NON-GOALS

The initial project is not intended to:

- Train large language models.
- Depend on local LLM inference.
- Run 30 coding agents on the hub.
- Replace human judgment.
- Autonomously deploy to production.
- Attack arbitrary internet systems.
- Expose the hub to the public internet.
- Use the hub as a personal workstation during the event.
- Collect personal files from worker machines.
- Guarantee competition victory.
- Replace every existing AI coding platform.
- Fork the entire OpenHands codebase.
- Recreate Paperclip's entire task-management platform.
- Introduce complex infrastructure before the core workflow works.

---

# 24. FINAL ENGINEERING DIRECTIVE

Build a reliable AI command center, not a demo of many agents.

The most important milestone is:

**A human objective reaches a remote worker, produces verified code and test evidence, receives independent review, waits for human approval where required, and returns a complete auditable result to the command center.**

Once this works, expand the system carefully.

If time becomes limited, preserve this order:

1. Reliability.
2. Security.
3. End-to-end execution.
4. Human control and observability.
5. Interface quality.
6. Cross-platform compatibility.
7. Scale.
8. Optional features.

**Never sacrifice a working, testable competition submission path for impressive but unfinished agent complexity.**
