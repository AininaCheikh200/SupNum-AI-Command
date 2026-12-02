/**
 * Provisional read models for the SUPNUM bridge.
 *
 * Agent A has not published `packages/contracts/` yet (see
 * `coordination/HANDOFFS/B-to-A-001.md`). The UI therefore consumes the
 * provisional shapes documented there through the normalizers in `parse.ts`.
 * Every field that the bridge does not supply stays `null`, which the UI
 * renders as "Unknown" rather than inventing a value.
 */

export type JsonRecord = Record<string, unknown>;

export type ConnectionState = "connecting" | "live" | "polling" | "offline";

export interface ProjectSummary {
  name: string | null;
  status: string | null;
  phase: string | null;
  objective: string | null;
}

export interface TaskCounts {
  active: number | null;
  completed: number | null;
  blocked: number | null;
  total: number | null;
  pendingApproval: number | null;
}

export interface WorkerCounts {
  online: number | null;
  offline: number | null;
  executionReady: number | null;
  total: number | null;
}

export interface AgentCounts {
  active: number | null;
  total: number | null;
}

export interface ModelCounts {
  healthy: number | null;
  degraded: number | null;
  total: number | null;
}

export interface UsageSummary {
  estimatedCostUsd: number | null;
  budgetRemainingUsd: number | null;
  tokensTotal: number | null;
}

export interface HubHealth {
  status: string | null;
  hostname: string | null;
  version: string | null;
  cpuPercent: number | null;
  memoryUsedPercent: number | null;
  diskUsedPercent: number | null;
  uptimeSeconds: number | null;
}

export interface SystemSummary {
  project: ProjectSummary;
  tasks: TaskCounts;
  workers: WorkerCounts;
  agents: AgentCounts;
  models: ModelCounts;
  usage: UsageSummary;
  hub: HubHealth;
  criticalEvents: EventItem[];
  updatedAt: string | null;
}

export interface EventItem {
  id: string | null;
  at: string | null;
  severity: string | null;
  type: string | null;
  message: string | null;
  taskId: string | null;
  workerId: string | null;
  actor: string | null;
}

export interface TaskSummary {
  id: string;
  title: string;
  objective: string | null;
  status: string | null;
  priority: string | null;
  division: string | null;
  agentRole: string | null;
  agentId: string | null;
  workerId: string | null;
  jobId: string | null;
  progressPercent: number | null;
  createdAt: string | null;
  updatedAt: string | null;
  startedAt: string | null;
  finishedAt: string | null;
  blockedReason: string | null;
  dependencies: string[];
  requiresApproval: boolean | null;
  deadline: string | null;
  modelAlias: string | null;
}

export interface TestEvidence {
  command: string | null;
  exitCode: number | null;
  passed: boolean | null;
  outputTail: string | null;
}

export interface Artifact {
  name: string | null;
  size: number | null;
  sha256: string | null;
  url: string | null;
  createdAt: string | null;
}

export interface ReviewSummary {
  status: string | null;
  reviewer: string | null;
  summary: string | null;
  at: string | null;
}

export interface ApprovalSummary {
  id: string;
  taskId: string | null;
  taskTitle: string | null;
  kind: string | null;
  riskLevel: string | null;
  status: string | null;
  requestedBy: string | null;
  reason: string | null;
  summary: string | null;
  createdAt: string | null;
  expiresAt: string | null;
  decidedAt: string | null;
  decisionNote: string | null;
  scope: string | null;
}

export interface JobSummary {
  id: string;
  taskId: string | null;
  taskTitle: string | null;
  workerId: string | null;
  workerName: string | null;
  agentRole: string | null;
  division: string | null;
  status: string | null;
  attempt: number | null;
  progressPercent: number | null;
  startedAt: string | null;
  updatedAt: string | null;
  runtimeSeconds: number | null;
  logsTail: string | null;
  failureReason: string | null;
}

export interface TaskDetail extends TaskSummary {
  context: string | null;
  acceptanceCriteria: string[];
  events: EventItem[];
  jobs: JobSummary[];
  changedFiles: string[];
  artifacts: Artifact[];
  testResults: TestEvidence[];
  review: ReviewSummary;
  approvals: ApprovalSummary[];
  logsTail: string | null;
  failureReason: string | null;
}

export interface WorkerSummary {
  id: string;
  name: string;
  status: string | null;
  os: string | null;
  osVersion: string | null;
  architecture: string | null;
  cpuCores: number | null;
  cpuModel: string | null;
  memoryTotalMb: number | null;
  memoryAvailableMb: number | null;
  diskAvailableMb: number | null;
  cpuPercent: number | null;
  memoryUsedMb: number | null;
  dockerAvailable: boolean | null;
  dockerVersion: string | null;
  dockerError: string | null;
  executionReady: boolean | null;
  daemonVersion: string | null;
  lastHeartbeatAt: string | null;
  currentJobId: string | null;
  health: string | null;
  labels: Record<string, string>;
  enrolledAt: string | null;
  supportedTaskTypes: string[];
}

export interface WorkerDetail extends WorkerSummary {
  recentJobs: JobSummary[];
  events: EventItem[];
}

export interface AgentSummary {
  id: string;
  name: string;
  role: string | null;
  division: string | null;
  status: string | null;
  modelAlias: string | null;
  permissions: string[];
  currentTaskId: string | null;
  lastActiveAt: string | null;
}

export interface DivisionSummary {
  id: string;
  name: string;
  purpose: string | null;
  agents: AgentSummary[];
}

export interface ModelSummary {
  id: string;
  provider: string | null;
  model: string | null;
  alias: string | null;
  status: string | null;
  requests: number | null;
  tokensIn: number | null;
  tokensOut: number | null;
  latencyMs: number | null;
  errors: number | null;
  estimatedCostUsd: number | null;
  rateLimitState: string | null;
  cooldownUntil: string | null;
  budgetRemainingUsd: number | null;
}

export interface UsageReport {
  rows: UsageRow[];
  estimatedCostUsd: number | null;
  budgetRemainingUsd: number | null;
  budgetTotalUsd: number | null;
  tokensTotal: number | null;
  updatedAt: string | null;
}

export interface UsageRow {
  modelAlias: string | null;
  provider: string | null;
  requests: number | null;
  tokensIn: number | null;
  tokensOut: number | null;
  estimatedCostUsd: number | null;
  latencyMs: number | null;
  errors: number | null;
}
