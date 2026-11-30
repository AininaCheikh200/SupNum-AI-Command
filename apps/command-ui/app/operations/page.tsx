"use client";

import Link from "next/link";

import { JobCancelButton } from "@/components/JobCancelButton";
import { PageHeader } from "@/components/PageHeader";
import { Panel } from "@/components/Panel";
import { ProgressBar } from "@/components/Panels";
import { StatusBadge } from "@/components/StatusBadge";
import {
  EmptyState,
  ErrorState,
  LoadingPanel,
  StaleNotice,
  Unknown,
} from "@/components/StateViews";
import { TimeAgo } from "@/components/Time";
import { endpoints } from "@/lib/api/endpoints";
import { parseJobList, parseTaskList } from "@/lib/api/parse";
import type { JobSummary, TaskSummary } from "@/lib/api/types";
import { formatDuration, formatNumber, truncate } from "@/lib/format";
import { isActiveTaskStatus, taskTone } from "@/lib/status";
import { useLiveData } from "@/lib/useLiveData";

const TERMINAL = new Set(["SUCCEEDED", "FAILED", "CANCELLED"]);

function active(status: string | null): boolean {
  return !status || !TERMINAL.has(status.toUpperCase());
}

function jobTone(status: string | null): "success" | "warning" | "danger" | "info" | "muted" | "neutral" {
  const key = (status ?? "").toUpperCase();
  if (key === "SUCCEEDED") return "success";
  if (key === "FAILED") return "danger";
  if (key === "CANCELLED") return "muted";
  if (key === "RUNNING" || key === "LEASED") return "info";
  return "warning";
}

const BOARD_COLUMNS: Array<{ title: string; match: (task: TaskSummary) => boolean }> = [
  {
    title: "Queued / leased",
    match: (task) => ["QUEUED", "LEASED", "READY"].includes((task.status ?? "").toUpperCase()),
  },
  {
    title: "Running",
    match: (task) => (task.status ?? "").toUpperCase() === "RUNNING",
  },
  {
    title: "Review / human",
    match: (task) =>
      ["REVIEW", "NEEDS_HUMAN", "PENDING_APPROVAL"].includes((task.status ?? "").toUpperCase()),
  },
  {
    title: "Blocked",
    match: (task) => (task.status ?? "").toUpperCase() === "BLOCKED",
  },
];

function JobCard({ job }: { job: JobSummary }) {
  const running = ["RUNNING", "LEASED", "QUEUED"].includes((job.status ?? "").toUpperCase());
  return (
    <article className="card">
      <div className="card__head">
        <div>
          <p className="card__title">
            {job.taskTitle ?? <Unknown label={`Job ${job.id}`} />}
          </p>
          <p className="card__meta">
            <span>
              Job <span className="mono">{job.id}</span>
            </span>
            <span>Attempt {job.attempt ?? <Unknown />}</span>
            <span>Worker {job.workerName ?? job.workerId ?? <Unknown />}</span>
            <span>{job.agentRole ?? "Unassigned role"}</span>
          </p>
        </div>
        <StatusBadge value={job.status} tone={jobTone(job.status)} />
      </div>
      <div className="card__body stack stack--tight">
        <ProgressBar
          percent={job.progressPercent}
          label={job.progressPercent === null ? "Progress unknown" : `${job.progressPercent}%`}
        />
        <p className="card__meta">
          <span>
            Runtime {formatDuration(job.runtimeSeconds)}
          </span>
          <span>
            Started <TimeAgo value={job.startedAt} />
          </span>
          <span>
            Updated <TimeAgo value={job.updatedAt} />
          </span>
        </p>
        {job.failureReason ? (
          <p className="alert alert--danger">{truncate(job.failureReason, 500)}</p>
        ) : null}
        {job.logsTail ? (
          <details>
            <summary className="small muted">Log tail</summary>
            <pre className="log">{job.logsTail}</pre>
          </details>
        ) : null}
        <div className="row">
          {job.taskId ? (
            <Link className="button button--small" href={`/tasks/${encodeURIComponent(job.taskId)}`}>
              Task detail
            </Link>
          ) : null}
          {running ? <JobCancelButton jobId={job.id} /> : null}
        </div>
      </div>
    </article>
  );
}

export default function OperationsPage() {
  const jobs = useLiveData(endpoints.jobs, parseJobList, { intervalMs: 10_000 });
  const tasks = useLiveData(endpoints.tasks, parseTaskList, { intervalMs: 15_000 });

  const jobList = jobs.data ?? [];
  const taskList = tasks.data ?? [];
  const running = jobList.filter((job) => active(job.status));
  const recent = jobList.filter((job) => !active(job.status)).slice(0, 20);

  return (
    <div className="page">
      <PageHeader
        title="Live operations"
        description="Active leases, runtime progress, the task board and cancel controls."
        updatedAt={jobs.lastUpdated ?? tasks.lastUpdated}
        refreshing={jobs.refreshing || tasks.refreshing}
        actions={
          <button
            type="button"
            className="button"
            onClick={() => {
              jobs.refresh();
              tasks.refresh();
            }}
            disabled={jobs.loading || tasks.loading}
          >
            Refresh now
          </button>
        }
      />

      {jobs.isStale || tasks.isStale ? (
        <StaleNotice
          onRetry={() => {
            jobs.refresh();
            tasks.refresh();
          }}
        />
      ) : null}

      <div className="grid grid--three">
        <div className="metric">
          <span className="metric__label">Active jobs</span>
          <span className="metric__value">{jobs.data ? running.length : <Unknown />}</span>
          <span className="metric__hint">Non-terminal leases</span>
        </div>
        <div className="metric">
          <span className="metric__label">Active tasks</span>
          <span className="metric__value">
            {tasks.data ? taskList.filter((task) => isActiveTaskStatus(task.status)).length : <Unknown />}
          </span>
          <span className="metric__hint">Ready through review</span>
        </div>
        <div className="metric">
          <span className="metric__label">Blocked tasks</span>
          <span className="metric__value">
            {tasks.data
              ? taskList.filter((task) => (task.status ?? "").toUpperCase() === "BLOCKED").length
              : <Unknown />}
          </span>
          <span className="metric__hint">Needs a human or dependency</span>
        </div>
      </div>

      <Panel
        title="Active jobs"
        description="Each worker executes one job at a time. Progress is reported by the worker."
      >
        {jobs.error && !jobs.data ? (
          <ErrorState error={jobs.error} onRetry={jobs.refresh} />
        ) : jobs.loading && !jobs.data ? (
          <LoadingPanel label="Loading jobs" />
        ) : running.length === 0 ? (
          <EmptyState
            title="No active jobs"
            description="The bridge reports no non-terminal jobs right now."
          />
        ) : (
          <div className="grid grid--two">
            {running.map((job) => (
              <JobCard key={job.id} job={job} />
            ))}
          </div>
        )}
      </Panel>

      <Panel
        title="Task board"
        description="Grouped by reported task state. Tasks without a state stay in the unassigned note below."
      >
        {tasks.error && !tasks.data ? (
          <ErrorState error={tasks.error} onRetry={tasks.refresh} />
        ) : tasks.loading && !tasks.data ? (
          <LoadingPanel label="Loading tasks" />
        ) : taskList.length === 0 ? (
          <EmptyState
            title="No tasks"
            description="Submit an objective or check that the bridge proxies Paperclip tasks."
          />
        ) : (
          <>
            <div className="board">
              {BOARD_COLUMNS.map((column) => {
                const items = taskList.filter(column.match);
                return (
                  <section className="board__column" key={column.title} aria-label={column.title}>
                    <h3 className="board__heading">
                      <span>{column.title}</span>
                      <span className="board__count">{items.length}</span>
                    </h3>
                    {items.length === 0 ? (
                      <p className="faint small">Empty</p>
                    ) : (
                      <ul className="list">
                        {items.map((task) => (
                          <li key={task.id}>
                            <article className="card">
                              <div className="card__head">
                                <Link
                                  className="card__title"
                                  href={`/tasks/${encodeURIComponent(task.id)}`}
                                >
                                  {task.title}
                                </Link>
                                <StatusBadge
                                  value={task.status}
                                  tone={taskTone(task.status)}
                                  compact
                                />
                              </div>
                              <p className="card__meta">
                                <span>{task.division ?? "Unassigned division"}</span>
                                <span>{task.agentRole ?? "Unassigned agent"}</span>
                                <span>
                                  <TimeAgo value={task.updatedAt ?? task.createdAt} />
                                </span>
                              </p>
                              <ProgressBar percent={task.progressPercent} label="Task progress" />
                            </article>
                          </li>
                        ))}
                      </ul>
                    )}
                  </section>
                );
              })}
            </div>
            {taskList.some(
              (task) =>
                !BOARD_COLUMNS.some((column) => column.match(task)) &&
                !TERMINAL.has((task.status ?? "").toUpperCase()),
            ) ? (
              <p className="faint small" style={{ marginTop: 10 }}>
                Some tasks are in states outside the board columns (draft or unknown). They remain
                visible on <Link href="/tasks">the task list</Link>.
              </p>
            ) : null}
          </>
        )}
      </Panel>

      <Panel
        title="Recently finished jobs"
        description="Latest terminal jobs reported by the bridge."
      >
        {jobs.error && !jobs.data ? (
          <ErrorState error={jobs.error} onRetry={jobs.refresh} />
        ) : recent.length === 0 ? (
          <EmptyState title="No finished jobs yet" description="Nothing terminal to display." />
        ) : (
          <div className="table-wrap">
            <table className="table">
              <caption>{formatNumber(recent.length)} recent terminal jobs</caption>
              <thead>
                <tr>
                  <th scope="col">Job</th>
                  <th scope="col">Task</th>
                  <th scope="col">Worker</th>
                  <th scope="col">Status</th>
                  <th scope="col">Runtime</th>
                  <th scope="col">Finished</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((job) => (
                  <tr key={job.id}>
                    <td className="mono">{job.id}</td>
                    <td>
                      {job.taskId ? (
                        <Link href={`/tasks/${encodeURIComponent(job.taskId)}`}>
                          {job.taskTitle ?? job.taskId}
                        </Link>
                      ) : (
                        <Unknown />
                      )}
                    </td>
                    <td>{job.workerName ?? job.workerId ?? <Unknown />}</td>
                    <td>
                      <StatusBadge value={job.status} tone={jobTone(job.status)} compact />
                    </td>
                    <td>{formatDuration(job.runtimeSeconds)}</td>
                    <td>
                      <TimeAgo value={job.updatedAt} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}
