import type {
  AgentSummary,
  ApprovalSummary,
  Artifact,
  DivisionSummary,
  EventItem,
  HubHealth,
  JobSummary,
  ModelSummary,
  ReviewSummary,
  SystemSummary,
  TaskDetail,
  TaskSummary,
  TestEvidence,
  UsageReport,
  UsageRow,
  WorkerDetail,
  WorkerSummary,
} from "./types";

export type JsonRecord = Record<string, unknown>;

export function asRecord(value: unknown): JsonRecord {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    return value as JsonRecord;
  }
  return {};
}

export function firstRecord(...values: unknown[]): JsonRecord {
  for (const value of values) {
    const record = asRecord(value);
    if (Object.keys(record).length > 0) return record;
  }
  return {};
}

export function text(record: JsonRecord, keys: string[]): string | null {
  for (const key of keys) {
    const value = record[key];
    if (typeof value === "string" && value.trim() !== "") return value;
  }
  return null;
}

export function numeric(record: JsonRecord, keys: string[]): number | null {
  for (const key of keys) {
    const value = record[key];
    if (typeof value === "number" && Number.isFinite(value)) return value;
    if (typeof value === "string" && value.trim() !== "") {
      const parsed = Number(value);
      if (Number.isFinite(parsed)) return parsed;
    }
  }
  return null;
}

export function booleanValue(record: JsonRecord, keys: string[]): boolean | null {
  for (const key of keys) {
    const value = record[key];
    if (typeof value === "boolean") return value;
    if (value === "true" || value === "yes" || value === 1) return true;
    if (value === "false" || value === "no" || value === 0) return false;
  }
  return null;
}

export function stringList(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value
    .map((entry) => {
      if (typeof entry === "string") return entry.trim();
      const record = asRecord(entry);
      return text(record, ["name", "title", "id", "path", "label"]);
    })
    .filter((entry): entry is string => Boolean(entry));
}

export function unwrapList(value: unknown, keys = ["items", "data", "results"]): unknown[] {
  if (Array.isArray(value)) return value;
  const record = asRecord(value);
  for (const key of keys) {
    if (Array.isArray(record[key])) return record[key] as unknown[];
  }
  const data = asRecord(record.data);
  for (const key of keys) {
    if (Array.isArray(data[key])) return data[key] as unknown[];
  }
  return [];
}

function clampPercent(value: number | null): number | null {
  if (value === null) return null;
  return Math.max(0, Math.min(100, Math.round(value)));
}

function parseEvent(raw: unknown): EventItem {
  const record = asRecord(raw);
  return {
    id: text(record, ["id", "event_id", "eventId"]),
    at: text(record, ["at", "created_at", "createdAt", "timestamp", "occurred_at"]),
    severity: text(record, ["severity", "level"]),
    type: text(record, ["type", "event_type", "kind"]),
    message: text(record, ["message", "description", "summary", "detail"]),
    taskId: text(record, ["task_id", "taskId"]),
    workerId: text(record, ["worker_id", "workerId"]),
    actor: text(record, ["actor", "actor_id", "requested_by"]),
  };
}

export function parseEvents(value: unknown): EventItem[] {
  return unwrapList(value, ["items", "events", "data"]).map(parseEvent);
}

function countFrom(records: JsonRecord[], keys: string[]): number | null {
  for (const record of records) {
    const value = numeric(record, keys);
    if (value !== null) return value;
  }
  return null;
}

export function parseSystem(raw: unknown): SystemSummary {
  const root = asRecord(raw);
  const counts = asRecord(root.counts);
  const projectRecord = firstRecord(root.project, root.mission);
  const taskRecord = asRecord(root.tasks);
  const workerRecord = asRecord(root.workers);
  const agentRecord = asRecord(root.agents);
  const modelRecord = asRecord(root.models);
  const usageRecord = firstRecord(root.usage, root.costs);
  const budgetRecord = firstRecord(root.budgets, root.budget);
  const hubRecord = firstRecord(root.hub, root.hub_health, root.hubHealth);

  const workerItems = Array.isArray(root.workers) ? (root.workers as unknown[]) : null;
  const agentItems = Array.isArray(root.agents) ? (root.agents as unknown[]) : null;
  const modelItems = Array.isArray(root.models) ? (root.models as unknown[]) : null;

  const derivedWorkerCounts = workerItems
    ? {
        online: workerItems.filter((item) => {
          const status = text(asRecord(item), ["status"]);
          return Boolean(status && status.toUpperCase().startsWith("ONLINE"));
        }).length,
        offline: workerItems.filter(
          (item) => text(asRecord(item), ["status"])?.toUpperCase() === "OFFLINE",
        ).length,
        executionReady: workerItems.filter(
          (item) => booleanValue(asRecord(asRecord(item).capabilities ?? item), [
            "execution_ready",
            "executionReady",
          ]) === true,
        ).length,
        total: workerItems.length,
      }
    : null;

  const countsSources = [counts, taskRecord, root];

  return {
    project: {
      name: text(projectRecord, ["name", "project_name", "title"]) ?? text(root, ["project_name"]),
      status: text(projectRecord, ["status", "state"]),
      phase: text(projectRecord, ["phase", "milestone"]),
      objective: text(projectRecord, ["objective", "description"]),
    },
    tasks: {
      active:
        countFrom(countsSources, ["tasks_active", "active_tasks", "active"]) ??
        (taskRecord.active_tasks !== undefined ? numeric(taskRecord, ["active_tasks"]) : null),
      completed: countFrom(countsSources, ["tasks_completed", "completed_tasks", "completed"]),
      blocked: countFrom(countsSources, ["tasks_blocked", "blocked_tasks", "blocked"]),
      total: countFrom(countsSources, ["tasks_total", "total_tasks", "total"]),
      pendingApproval: countFrom(countsSources, [
        "pending_approvals",
        "pending_approval",
        "pendingApproval",
        "tasks_pending_approval",
      ]),
    },
    workers: {
      online: countFrom([workerRecord], ["online", "online_count"]) ?? derivedWorkerCounts?.online ?? null,
      offline:
        countFrom([workerRecord], ["offline", "offline_count"]) ?? derivedWorkerCounts?.offline ?? null,
      executionReady:
        countFrom([workerRecord], ["execution_ready", "executionReady", "ready"]) ??
        derivedWorkerCounts?.executionReady ??
        null,
      total: countFrom([workerRecord], ["total", "count"]) ?? derivedWorkerCounts?.total ?? null,
    },
    agents: {
      active: countFrom([agentRecord], ["active", "active_count"]),
      total:
        countFrom([agentRecord], ["total", "count"]) ??
        (agentItems ? agentItems.length : null),
    },
    models: {
      healthy: countFrom([modelRecord], ["healthy", "healthy_count"]),
      degraded: countFrom([modelRecord], ["degraded", "degraded_count"]),
      total:
        countFrom([modelRecord], ["total", "count"]) ??
        (modelItems ? modelItems.length : null),
    },
    usage: {
      estimatedCostUsd: numeric(usageRecord, [
        "estimated_cost_usd",
        "estimatedCostUsd",
        "cost_usd",
        "total_cost_usd",
      ]),
      budgetRemainingUsd:
        numeric(budgetRecord, ["remaining_usd", "budget_remaining_usd", "remaining"]) ??
        numeric(usageRecord, ["budget_remaining_usd", "budgetRemainingUsd"]),
      tokensTotal: numeric(usageRecord, [
        "tokens_total",
        "total_tokens",
        "tokens",
        "tokensTotal",
      ]),
    },
    hub: parseHub(hubRecord),
    criticalEvents: parseEvents(
      root.critical_events ?? root.recent_events ?? root.events ?? null,
    ),
    updatedAt: text(root, ["updated_at", "generated_at", "server_time", "timestamp"]),
  };
}

export function parseHub(raw: unknown): HubHealth {
  const record = asRecord(raw);
  return {
    status: text(record, ["status", "health"]),
    hostname: text(record, ["hostname", "host", "name"]),
    version: text(record, ["version", "bridge_version"]),
    cpuPercent: numeric(record, ["cpu_percent", "cpuPercent", "cpu"]),
    memoryUsedPercent: numeric(record, [
      "memory_used_percent",
      "memoryUsedPercent",
      "memory_percent",
    ]),
    diskUsedPercent: numeric(record, ["disk_used_percent", "diskUsedPercent", "disk_percent"]),
    uptimeSeconds: numeric(record, ["uptime_seconds", "uptimeSeconds", "uptime"]),
  };
}

export function parseTask(raw: unknown, fallbackId = ""): TaskSummary {
  const record = asRecord(raw);
  const objective = text(record, ["objective", "description", "goal"]);
  return {
    id: text(record, ["id", "task_id", "taskId"]) ?? fallbackId,
    title:
      text(record, ["title", "name", "summary"]) ??
      (objective ? objective.slice(0, 80) : null) ??
      fallbackId,
    objective,
    status: text(record, ["status", "state"]),
    priority: text(record, ["priority", "urgency"]),
    division: text(record, ["division", "owner_division", "division_name", "team"]),
    agentRole: text(record, ["agent_role", "agentRole", "assigned_agent_role", "role"]),
    agentId: text(record, ["agent_id", "agentId", "assigned_agent_id"]),
    workerId: text(record, ["worker_id", "workerId", "assigned_worker_id"]),
    jobId: text(record, ["job_id", "jobId", "current_job_id"]),
    progressPercent: clampPercent(
      numeric(record, ["progress_percent", "progressPercent", "progress"]),
    ),
    createdAt: text(record, ["created_at", "createdAt"]),
    updatedAt: text(record, ["updated_at", "updatedAt"]),
    startedAt: text(record, ["started_at", "startedAt"]),
    finishedAt: text(record, ["finished_at", "finishedAt", "completed_at"]),
    blockedReason: text(record, ["blocked_reason", "blockedReason", "blocker"]),
    dependencies: stringList(record.dependencies ?? record.depends_on ?? record.dependsOn),
    requiresApproval: booleanValue(record, [
      "requires_approval",
      "requiresApproval",
      "approval_required",
      "human_approval_required",
    ]),
    deadline: text(record, ["deadline", "due_at", "dueAt"]),
    modelAlias: text(record, ["model_alias", "modelAlias"]),
  };
}

export function parseTaskList(raw: unknown): TaskSummary[] {
  return unwrapList(raw, ["items", "tasks", "data", "results"])
    .map((item) => parseTask(item))
    .filter((task) => task.id !== "");
}

function parseTestEvidence(raw: unknown): TestEvidence {
  const record = asRecord(raw);
  return {
    command: text(record, ["command", "name"]),
    exitCode: numeric(record, ["exit_code", "exitCode", "code"]),
    passed: booleanValue(record, ["passed", "success", "ok"]),
    outputTail: text(record, ["output_tail", "outputTail", "output", "log"]),
  };
}

function parseArtifact(raw: unknown): Artifact {
  const record = asRecord(raw);
  return {
    name: text(record, ["name", "path", "filename"]),
    size: numeric(record, ["size", "size_bytes", "bytes"]),
    sha256: text(record, ["sha256", "hash", "digest"]),
    url: text(record, ["url", "download_url", "href"]),
    createdAt: text(record, ["created_at", "createdAt"]),
  };
}

function parseReview(raw: unknown): ReviewSummary {
  const record = asRecord(raw);
  return {
    status: text(record, ["status", "result", "decision"]),
    reviewer: text(record, ["reviewer", "reviewer_agent", "reviewed_by"]),
    summary: text(record, ["summary", "notes", "comment"]),
    at: text(record, ["at", "reviewed_at", "created_at"]),
  };
}

export function parseApproval(raw: unknown, fallbackId = ""): ApprovalSummary {
  const record = asRecord(raw);
  return {
    id: text(record, ["id", "approval_id", "approvalId"]) ?? fallbackId,
    taskId: text(record, ["task_id", "taskId"]),
    taskTitle: text(record, ["task_title", "taskTitle", "task_name"]),
    kind: text(record, ["kind", "type", "action"]),
    riskLevel: text(record, ["risk_level", "riskLevel", "risk"]),
    status: text(record, ["status", "state"]),
    requestedBy: text(record, ["requested_by", "requestedBy", "requester"]),
    reason: text(record, ["reason", "justification"]),
    summary: text(record, ["summary", "title", "description"]),
    createdAt: text(record, ["created_at", "createdAt", "requested_at"]),
    expiresAt: text(record, ["expires_at", "expiresAt"]),
    decidedAt: text(record, ["decided_at", "decidedAt", "resolved_at"]),
    decisionNote: text(record, ["decision_note", "decisionNote", "note"]),
    scope: text(record, ["scope", "details"]),
  };
}

export function parseApprovalList(raw: unknown): ApprovalSummary[] {
  return unwrapList(raw, ["items", "approvals", "data", "results"])
    .map((item) => parseApproval(item))
    .filter((approval) => approval.id !== "");
}

export function parseJob(raw: unknown, fallbackId = ""): JobSummary {
  const record = asRecord(raw);
  return {
    id: text(record, ["id", "job_id", "jobId"]) ?? fallbackId,
    taskId: text(record, ["task_id", "taskId"]),
    taskTitle: text(record, ["task_title", "taskTitle"]),
    workerId: text(record, ["worker_id", "workerId"]),
    workerName: text(record, ["worker_name", "workerName"]),
    agentRole: text(record, ["agent_role", "agentRole", "role"]),
    division: text(record, ["division", "division_name"]),
    status: text(record, ["status", "state"]),
    attempt: numeric(record, ["attempt", "attempt_number"]),
    progressPercent: clampPercent(
      numeric(record, ["progress_percent", "progressPercent", "progress"]),
    ),
    startedAt: text(record, ["started_at", "startedAt", "leased_at"]),
    updatedAt: text(record, ["updated_at", "updatedAt", "last_update_at"]),
    runtimeSeconds: numeric(record, ["runtime_seconds", "runtimeSeconds", "duration_seconds"]),
    logsTail: text(record, ["logs_tail", "logsTail", "logs", "output_tail"]),
    failureReason: text(record, ["failure_reason", "failureReason", "error"]),
  };
}

export function parseJobList(raw: unknown): JobSummary[] {
  return unwrapList(raw, ["items", "jobs", "data", "results"])
    .map((item) => parseJob(item))
    .filter((job) => job.id !== "");
}

export function parseTaskDetail(raw: unknown, fallbackId = ""): TaskDetail {
  const record = asRecord(raw);
  const summary = parseTask(record, fallbackId);
  const detailRecord = firstRecord(record.task, record);
  const merged = { ...detailRecord, ...record };
  const base = parseTask(merged, summary.id || fallbackId);

  return {
    ...base,
    context: text(merged, ["context", "background", "notes"]),
    acceptanceCriteria: stringList(
      merged.acceptance_criteria ?? merged.acceptanceCriteria ?? merged.criteria,
    ),
    events: parseEvents(merged.events ?? merged.timeline ?? merged.activity),
    jobs: parseJobList(merged.jobs ?? merged.job_attempts ?? merged.attempts),
    changedFiles: stringList(
      merged.changed_files ?? merged.changedFiles ?? merged.files_changed,
    ),
    artifacts: unwrapList(merged.artifacts, ["items", "artifacts", "data"]).map(parseArtifact),
    testResults: unwrapList(merged.test_results ?? merged.testResults, [
      "items",
      "test_results",
      "data",
    ]).map(parseTestEvidence),
    review: parseReview(merged.review ?? merged.latest_review),
    approvals: unwrapList(merged.approvals, ["items", "approvals", "data"]).map((item) =>
      parseApproval(item),
    ),
    logsTail: text(merged, ["logs_tail", "logsTail", "logs", "output_tail"]),
    failureReason: text(merged, ["failure_reason", "failureReason", "error"]),
  };
}

export function parseWorker(raw: unknown, fallbackId = ""): WorkerSummary {
  const record = asRecord(raw);
  const capabilities = asRecord(record.capabilities);
  const load = asRecord(record.load);
  const merged = { ...capabilities, ...load, ...record };
  const labelsRecord = asRecord(record.labels ?? capabilities.labels);
  const labels: Record<string, string> = {};
  for (const [key, value] of Object.entries(labelsRecord)) {
    if (typeof value === "string" || typeof value === "number") labels[key] = String(value);
  }
  const memoryTotal = numeric(merged, ["memory_total_mb", "memoryTotalMb", "total_memory_mb"]);
  const memoryUsed = numeric(merged, ["memory_used_mb", "memoryUsedMb", "used_memory_mb"]);

  return {
    id: text(record, ["id", "worker_id", "workerId"]) ?? fallbackId,
    name:
      text(record, ["name", "display_name", "worker_name"]) ??
      text(record, ["hostname"]) ??
      fallbackId,
    status: text(record, ["status", "state"]),
    os: text(merged, ["os", "operating_system"]),
    osVersion: text(merged, ["os_version", "osVersion"]),
    architecture: text(merged, ["architecture", "arch", "cpu_arch"]),
    cpuCores: numeric(merged, ["cpu_cores", "cpuCores", "cores"]),
    cpuModel: text(merged, ["cpu_model", "cpuModel"]),
    memoryTotalMb: memoryTotal,
    memoryAvailableMb: numeric(merged, ["memory_available_mb", "memoryAvailableMb"]),
    diskAvailableMb: numeric(merged, ["disk_available_mb", "diskAvailableMb", "disk_free_mb"]),
    cpuPercent: numeric(merged, ["cpu_percent", "cpuPercent"]),
    memoryUsedMb: memoryUsed,
    dockerAvailable: booleanValue(merged, ["docker_available", "dockerAvailable"]),
    dockerVersion: text(merged, ["docker_version", "dockerVersion"]),
    dockerError: text(merged, ["docker_error", "dockerError"]),
    executionReady: booleanValue(merged, ["execution_ready", "executionReady"]),
    daemonVersion: text(merged, ["daemon_version", "daemonVersion", "version"]),
    lastHeartbeatAt: text(record, [
      "last_heartbeat_at",
      "lastHeartbeatAt",
      "last_seen_at",
      "heartbeat_at",
    ]),
    currentJobId: text(record, ["current_job_id", "currentJobId"]),
    health: text(record, ["health", "health_status"]),
    labels,
    enrolledAt: text(record, ["enrolled_at", "enrolledAt", "created_at"]),
    supportedTaskTypes: stringList(
      record.supported_task_types ?? capabilities.supported_task_types,
    ),
  };
}

export function parseWorkerList(raw: unknown): WorkerSummary[] {
  return unwrapList(raw, ["items", "workers", "data", "results"])
    .map((item) => parseWorker(item))
    .filter((worker) => worker.id !== "");
}

export function parseWorkerDetail(raw: unknown, fallbackId = ""): WorkerDetail {
  const record = asRecord(raw);
  const base = parseWorker(firstRecord(record.worker, record), fallbackId);
  return {
    ...base,
    recentJobs: parseJobList(record.recent_jobs ?? record.jobs ?? record.recentJobs),
    events: parseEvents(record.events ?? record.recent_events),
  };
}

export function parseAgent(raw: unknown, fallbackId = ""): AgentSummary {
  const record = asRecord(raw);
  return {
    id: text(record, ["id", "agent_id", "agentId"]) ?? fallbackId,
    name: text(record, ["name", "display_name", "title"]) ?? fallbackId,
    role: text(record, ["role", "agent_role", "position"]),
    division: text(record, ["division", "division_name", "team"]),
    status: text(record, ["status", "state"]),
    modelAlias: text(record, ["model_alias", "modelAlias", "model"]),
    permissions: stringList(record.permissions ?? record.allowed_tools ?? record.tools),
    currentTaskId: text(record, ["current_task_id", "currentTaskId", "task_id"]),
    lastActiveAt: text(record, ["last_active_at", "lastActiveAt", "updated_at"]),
  };
}

export function parseAgentList(raw: unknown): AgentSummary[] {
  return unwrapList(raw, ["items", "agents", "data", "results"])
    .map((item) => parseAgent(item))
    .filter((agent) => agent.id !== "");
}

export function parseDivision(raw: unknown, fallbackId = ""): DivisionSummary {
  const record = asRecord(raw);
  const id = text(record, ["id", "division_id", "divisionId"]) ?? fallbackId;
  return {
    id,
    name: text(record, ["name", "title"]) ?? fallbackId,
    purpose: text(record, ["purpose", "description", "mission"]),
    agents: parseAgentList(record.agents),
  };
}

export function parseDivisionList(raw: unknown): DivisionSummary[] {
  return unwrapList(raw, ["items", "divisions", "data", "results"])
    .map((item) => parseDivision(item))
    .filter((division) => division.id !== "");
}

export function parseModel(raw: unknown, fallbackId = ""): ModelSummary {
  const record = asRecord(raw);
  return {
    id: text(record, ["id", "model_id", "modelId"]) ?? fallbackId,
    provider: text(record, ["provider", "provider_name"]),
    model: text(record, ["model", "model_name", "name"]),
    alias: text(record, ["alias", "model_alias", "modelAlias"]),
    status: text(record, ["status", "health", "state"]),
    requests: numeric(record, ["requests", "request_count"]),
    tokensIn: numeric(record, ["tokens_in", "input_tokens", "prompt_tokens"]),
    tokensOut: numeric(record, ["tokens_out", "output_tokens", "completion_tokens"]),
    latencyMs: numeric(record, ["latency_ms", "latencyMs", "p50_latency_ms"]),
    errors: numeric(record, ["errors", "error_count"]),
    estimatedCostUsd: numeric(record, ["estimated_cost_usd", "estimatedCostUsd", "cost_usd"]),
    rateLimitState: text(record, ["rate_limit_state", "rateLimitState", "cooldown_state"]),
    cooldownUntil: text(record, ["cooldown_until", "cooldownUntil"]),
    budgetRemainingUsd: numeric(record, ["budget_remaining_usd", "budgetRemainingUsd"]),
  };
}

export function parseModelList(raw: unknown): ModelSummary[] {
  return unwrapList(raw, ["items", "models", "data", "results"])
    .map((item) => parseModel(item))
    .filter((model) => model.id !== "");
}

function parseUsageRow(raw: unknown): UsageRow {
  const record = asRecord(raw);
  return {
    modelAlias: text(record, ["model_alias", "modelAlias", "alias"]),
    provider: text(record, ["provider", "provider_name"]),
    requests: numeric(record, ["requests", "request_count"]),
    tokensIn: numeric(record, ["tokens_in", "input_tokens"]),
    tokensOut: numeric(record, ["tokens_out", "output_tokens"]),
    estimatedCostUsd: numeric(record, ["estimated_cost_usd", "cost_usd", "cost"]),
    latencyMs: numeric(record, ["latency_ms", "latency"]),
    errors: numeric(record, ["errors", "error_count"]),
  };
}

export function parseUsage(raw: unknown): UsageReport {
  const root = asRecord(raw);
  const budget = firstRecord(root.budgets, root.budget);
  return {
    rows: unwrapList(root, ["items", "usage", "rows", "data", "results"]).map(parseUsageRow),
    estimatedCostUsd: numeric(root, [
      "estimated_cost_usd",
      "estimatedCostUsd",
      "cost_usd",
      "total_cost_usd",
    ]),
    budgetRemainingUsd: numeric(budget, ["remaining_usd", "remaining"]) ?? numeric(root, ["budget_remaining_usd"]),
    budgetTotalUsd: numeric(budget, ["total_usd", "budget_usd", "total"]) ?? numeric(root, ["budget_total_usd"]),
    tokensTotal: numeric(root, ["tokens_total", "total_tokens", "tokens"]),
    updatedAt: text(root, ["updated_at", "generated_at"]),
  };
}

export function parseHealth(raw: unknown): { ok: boolean; status: string | null } {
  const record = asRecord(raw);
  const status = text(record, ["status", "health"]);
  const ok =
    status?.toLowerCase() === "ok" ||
    status?.toLowerCase() === "healthy" ||
    record.ok === true;
  return { ok, status };
}
