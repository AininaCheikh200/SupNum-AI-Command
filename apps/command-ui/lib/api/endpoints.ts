/**
 * Provisional bridge paths used by the dashboard.
 *
 * These mirror PROJECT_SPEC.md §10 and the provisional read API in
 * `coordination/HANDOFFS/B-to-A-001.md`; they were compared against the canonical draft
 * `packages/contracts/openapi.yaml` (0.1.0-draft, 2026-11-24) on 2026-11-30 — reserved paths
 * align, and the Paperclip-backed reads and emergency stop are not yet reserved in the draft
 * (see the handoff addendum). When Agent A implements the planned endpoints, only this module
 * (and `parse.ts`) should need to change.
 */

function segment(value: string): string {
  return encodeURIComponent(value);
}

export const endpoints = {
  system: "/v1/system",
  hub: "/v1/system/hub",
  events: "/v1/system/events",
  tasks: "/v1/tasks",
  task: (taskId: string) => `/v1/tasks/${segment(taskId)}`,
  jobs: "/v1/jobs",
  job: (jobId: string) => `/v1/jobs/${segment(jobId)}`,
  cancelJob: (jobId: string) => `/v1/jobs/${segment(jobId)}/cancel`,
  retryJob: (jobId: string) => `/v1/jobs/${segment(jobId)}/retry`,
  workers: "/v1/admin/workers",
  worker: (workerId: string) => `/v1/admin/workers/${segment(workerId)}`,
  pauseWorker: (workerId: string) => `/v1/admin/workers/${segment(workerId)}/pause`,
  revokeWorker: (workerId: string) => `/v1/admin/workers/${segment(workerId)}/revoke`,
  agents: "/v1/agents",
  divisions: "/v1/divisions",
  approvals: "/v1/approvals",
  approvalDecision: (approvalId: string) =>
    `/v1/approvals/${segment(approvalId)}/decision`,
  models: "/v1/models",
  usage: "/v1/usage",
  objectives: "/v1/objectives",
  emergencyStop: "/v1/system/emergency-stop",
} as const;
