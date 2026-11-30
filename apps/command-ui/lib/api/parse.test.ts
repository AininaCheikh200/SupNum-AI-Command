import { describe, expect, it } from "vitest";

import {
  parseApprovalList,
  parseJobList,
  parseModelList,
  parseSystem,
  parseTaskDetail,
  parseTaskList,
  parseUsage,
  parseWorkerDetail,
  parseWorkerList,
} from "@/lib/api/parse";

describe("parseSystem", () => {
  it("reads the documented snapshot shape", () => {
    const summary = parseSystem({
      project: { name: "SUPNUM", status: "active", phase: "build", objective: "Ship" },
      tasks: { active: 4, completed: 9, blocked: 1, total: 14, pending_approval: 2 },
      workers: { online: 3, offline: 1, execution_ready: 2, total: 4 },
      agents: { active: 5, total: 8 },
      models: { healthy: 6, degraded: 1, total: 7 },
      usage: { estimated_cost_usd: 1.23, tokens_total: 4567 },
      budgets: { remaining_usd: 20 },
      hub: {
        status: "ok",
        hostname: "hub",
        version: "1.0.0",
        cpu_percent: 12,
        memory_used_percent: 44,
        disk_used_percent: 61,
        uptime_seconds: 7200,
      },
      critical_events: [
        { id: "evt_1", at: "2026-11-30T00:00:00Z", severity: "critical", message: "disk" },
      ],
      updated_at: "2026-11-30T00:00:01Z",
    });

    expect(summary.project.name).toBe("SUPNUM");
    expect(summary.tasks.pendingApproval).toBe(2);
    expect(summary.workers.executionReady).toBe(2);
    expect(summary.models.degraded).toBe(1);
    expect(summary.usage.budgetRemainingUsd).toBe(20);
    expect(summary.hub.uptimeSeconds).toBe(7200);
    expect(summary.criticalEvents).toHaveLength(1);
    expect(summary.updatedAt).toBe("2026-11-30T00:00:01Z");
  });

  it("keeps missing values null instead of inventing zero", () => {
    const summary = parseSystem({});
    expect(summary.tasks.active).toBeNull();
    expect(summary.tasks.completed).toBeNull();
    expect(summary.workers.online).toBeNull();
    expect(summary.models.total).toBeNull();
    expect(summary.usage.estimatedCostUsd).toBeNull();
    expect(summary.hub.cpuPercent).toBeNull();
    expect(summary.updatedAt).toBeNull();
  });

  it("derives worker counts when the bridge returns an array", () => {
    const summary = parseSystem({
      workers: [
        { id: "w1", status: "ONLINE", capabilities: { execution_ready: true } },
        { id: "w2", status: "ONLINE_NOT_EXECUTION_READY", capabilities: { execution_ready: false } },
        { id: "w3", status: "OFFLINE" },
      ],
    });
    expect(summary.workers.total).toBe(3);
    expect(summary.workers.online).toBe(2);
    expect(summary.workers.offline).toBe(1);
    expect(summary.workers.executionReady).toBe(1);
  });
});

describe("task parsing", () => {
  it("normalises snake_case and camelCase fields", () => {
    const [task] = parseTaskList({
      items: [
        {
          task_id: "task-1",
          title: "Build login",
          state: "RUNNING",
          progress_percent: 140,
          agent_role: "frontend-implementer",
          requires_approval: "true",
          depends_on: ["task-0"],
        },
      ],
    });
    expect(task.id).toBe("task-1");
    expect(task.status).toBe("RUNNING");
    expect(task.progressPercent).toBe(100);
    expect(task.agentRole).toBe("frontend-implementer");
    expect(task.requiresApproval).toBe(true);
    expect(task.dependencies).toEqual(["task-0"]);
  });

  it("drops tasks without any id", () => {
    expect(parseTaskList({ items: [{ title: "no id" }] })).toEqual([]);
  });

  it("parses detail evidence without assuming success", () => {
    const detail = parseTaskDetail(
      {
        id: "task-1",
        title: "Build login",
        acceptance_criteria: ["Logs in", "Shows errors"],
        test_results: [{ command: "pytest", exit_code: 1, passed: false, output_tail: "1 failed" }],
        artifacts: [{ name: "dist.zip", size: 2048, sha256: "abc" }],
        jobs: [{ job_id: "job-1", status: "FAILED" }],
        changed_files: ["src/a.ts"],
        review: { status: "changes_requested", reviewer: "reviewer" },
      },
      "task-1",
    );
    expect(detail.acceptanceCriteria).toEqual(["Logs in", "Shows errors"]);
    expect(detail.testResults[0].passed).toBe(false);
    expect(detail.artifacts[0].size).toBe(2048);
    expect(detail.jobs[0].id).toBe("job-1");
    expect(detail.changedFiles).toEqual(["src/a.ts"]);
    expect(detail.review.status).toBe("changes_requested");
    expect(detail.testResults[0].exitCode).toBe(1);
  });
});

describe("worker parsing", () => {
  it("flattens capabilities and load", () => {
    const [worker] = parseWorkerList({
      workers: [
        {
          id: "wrk-1",
          hostname: "box",
          status: "ONLINE_NOT_EXECUTION_READY",
          capabilities: {
            os: "linux",
            architecture: "x86_64",
            cpu_cores: 8,
            memory_total_mb: 16384,
            docker_available: false,
            docker_error: "daemon not running",
            execution_ready: false,
            labels: { zone: "lab" },
            supported_task_types: ["code"],
          },
          load: { cpu_percent: 12, memory_available_mb: 4096 },
        },
      ],
    });
    expect(worker.name).toBe("box");
    expect(worker.os).toBe("linux");
    expect(worker.cpuCores).toBe(8);
    expect(worker.dockerAvailable).toBe(false);
    expect(worker.executionReady).toBe(false);
    expect(worker.labels).toEqual({ zone: "lab" });
    expect(worker.supportedTaskTypes).toEqual(["code"]);
    expect(worker.memoryAvailableMb).toBe(4096);
  });

  it("parses detail jobs and events", () => {
    const detail = parseWorkerDetail({
      worker: { id: "wrk-1", name: "box" },
      recent_jobs: [{ id: "job-1", status: "SUCCEEDED" }],
      events: [{ id: "evt-1", message: "enrolled" }],
    });
    expect(detail.id).toBe("wrk-1");
    expect(detail.recentJobs[0].id).toBe("job-1");
    expect(detail.events[0].message).toBe("enrolled");
  });
});

describe("approvals, jobs, models and usage", () => {
  it("parses the approval queue and risk", () => {
    const [approval] = parseApprovalList({
      approvals: [
        {
          approval_id: "ap-1",
          task_id: "t-1",
          kind: "merge",
          risk_level: "high",
          status: "PENDING",
          requested_by: "agent-a",
        },
      ],
    });
    expect(approval.id).toBe("ap-1");
    expect(approval.riskLevel).toBe("high");
    expect(approval.taskId).toBe("t-1");
  });

  it("parses jobs", () => {
    const [job] = parseJobList({ jobs: [{ job_id: "j-1", progress: 55, runtime_seconds: 60 }] });
    expect(job.id).toBe("j-1");
    expect(job.progressPercent).toBe(55);
    expect(job.runtimeSeconds).toBe(60);
  });

  it("parses models", () => {
    const [model] = parseModelList({
      models: [{ model_id: "m-1", provider: "exaone", alias: "k-exaone", status: "DEGRADED" }],
    });
    expect(model.alias).toBe("k-exaone");
    expect(model.status).toBe("DEGRADED");
  });

  it("parses usage rows and budget", () => {
    const report = parseUsage({
      rows: [{ model_alias: "k-exaone", requests: 10, tokens_in: 100, tokens_out: 50 }],
      budget: { total_usd: 100, remaining: 90 },
      total_cost_usd: 10,
    });
    expect(report.rows).toHaveLength(1);
    expect(report.budgetTotalUsd).toBe(100);
    expect(report.budgetRemainingUsd).toBe(90);
    expect(report.estimatedCostUsd).toBe(10);
  });
});
