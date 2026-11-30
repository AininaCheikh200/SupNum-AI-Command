export type Tone = "neutral" | "info" | "success" | "warning" | "danger" | "muted";

const TASK_TONES: Record<string, Tone> = {
  DRAFT: "neutral",
  PENDING_APPROVAL: "warning",
  READY: "info",
  QUEUED: "info",
  LEASED: "info",
  RUNNING: "info",
  REVIEW: "warning",
  NEEDS_HUMAN: "warning",
  BLOCKED: "danger",
  SUCCEEDED: "success",
  FAILED: "danger",
  CANCELLED: "muted",
  CANCELLING: "warning",
};

const WORKER_TONES: Record<string, Tone> = {
  ONLINE: "success",
  ONLINE_NOT_EXECUTION_READY: "warning",
  IDLE: "success",
  RUNNING: "info",
  DEGRADED: "warning",
  DRAINING: "warning",
  PAUSED: "warning",
  OFFLINE: "muted",
  REVOKED: "danger",
  UNKNOWN: "neutral",
};

const APPROVAL_TONES: Record<string, Tone> = {
  PENDING: "warning",
  PENDING_APPROVAL: "warning",
  APPROVED: "success",
  REJECTED: "danger",
  EXPIRED: "muted",
  CANCELLED: "muted",
};

const MODEL_TONES: Record<string, Tone> = {
  HEALTHY: "success",
  OK: "success",
  DEGRADED: "warning",
  COOLDOWN: "warning",
  RATE_LIMITED: "warning",
  DOWN: "danger",
  ERROR: "danger",
};

const EVENT_TONES: Record<string, Tone> = {
  INFO: "info",
  NOTICE: "info",
  WARNING: "warning",
  WARN: "warning",
  ERROR: "danger",
  CRITICAL: "danger",
  FATAL: "danger",
};

const AGENT_TONES: Record<string, Tone> = {
  ACTIVE: "success",
  IDLE: "neutral",
  BUSY: "info",
  BLOCKED: "danger",
  OFFLINE: "muted",
  PAUSED: "warning",
};

export function normalizeKey(value: string | null | undefined): string {
  return value ? value.trim().toUpperCase().replace(/[\s-]+/g, "_") : "";
}

function tone(map: Record<string, Tone>, value: string | null | undefined): Tone {
  return map[normalizeKey(value)] ?? "neutral";
}

export const taskTone = (value: string | null | undefined) => tone(TASK_TONES, value);
export const workerTone = (value: string | null | undefined) => tone(WORKER_TONES, value);
export const approvalTone = (value: string | null | undefined) => tone(APPROVAL_TONES, value);
export const modelTone = (value: string | null | undefined) => tone(MODEL_TONES, value);
export const eventTone = (value: string | null | undefined) => tone(EVENT_TONES, value);
export const agentTone = (value: string | null | undefined) => tone(AGENT_TONES, value);

export function riskTone(value: string | null | undefined): Tone {
  const key = normalizeKey(value);
  if (key === "CRITICAL" || key === "HIGH" || key === "SEVERE") return "danger";
  if (key === "MEDIUM" || key === "MODERATE") return "warning";
  if (key === "LOW" || key === "MINOR") return "info";
  return "neutral";
}

export function isActiveTaskStatus(value: string | null | undefined): boolean {
  return ["READY", "QUEUED", "LEASED", "RUNNING", "REVIEW"].includes(normalizeKey(value));
}

export function isOpenApproval(value: string | null | undefined): boolean {
  const key = normalizeKey(value);
  return key === "" || key === "PENDING" || key === "PENDING_APPROVAL" || key === "OPEN";
}

export function isOnlineWorker(value: string | null | undefined): boolean {
  const key = normalizeKey(value);
  return key.startsWith("ONLINE") || key === "IDLE" || key === "RUNNING";
}
