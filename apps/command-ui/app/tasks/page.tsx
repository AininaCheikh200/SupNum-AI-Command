"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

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
import { parseTaskList } from "@/lib/api/parse";
import { formatNumber, titleCaseStatus } from "@/lib/format";
import { taskTone } from "@/lib/status";
import { useLiveData } from "@/lib/useLiveData";

const FILTERS = [
  { value: "active", label: "Active" },
  { value: "all", label: "All" },
  { value: "blocked", label: "Blocked" },
  { value: "done", label: "Finished" },
] as const;

type Filter = (typeof FILTERS)[number]["value"];

const DONE = new Set(["SUCCEEDED", "FAILED", "CANCELLED"]);

export default function TasksPage() {
  const tasks = useLiveData(endpoints.tasks, parseTaskList, { intervalMs: 15_000 });
  const [filter, setFilter] = useState<Filter>("active");
  const [query, setQuery] = useState("");

  const rows = useMemo(() => {
    const all = tasks.data ?? [];
    const needle = query.trim().toLowerCase();
    return all.filter((task) => {
      const status = (task.status ?? "").toUpperCase();
      if (filter === "active" && DONE.has(status)) return false;
      if (filter === "blocked" && status !== "BLOCKED") return false;
      if (filter === "done" && !DONE.has(status)) return false;
      if (!needle) return true;
      return [task.id, task.title, task.division, task.agentRole, task.status]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(needle));
    });
  }, [tasks.data, filter, query]);

  return (
    <div className="page">
      <PageHeader
        title="Tasks"
        description="Objectives decomposed by the executive coordinator. Status and progress come from the control plane; missing values stay unknown."
        updatedAt={tasks.lastUpdated}
        refreshing={tasks.refreshing}
        actions={
          <button
            type="button"
            className="button"
            onClick={tasks.refresh}
            disabled={tasks.loading}
          >
            Refresh
          </button>
        }
      />

      {tasks.isStale ? <StaleNotice onRetry={tasks.refresh} /> : null}

      <Panel
        title="All tasks"
        description={
          tasks.data
            ? `${formatNumber(tasks.data.length)} task${tasks.data.length === 1 ? "" : "s"} reported by the bridge`
            : "Waiting for the bridge"
        }
        actions={
          <input
            className="input search"
            type="search"
            placeholder="Filter by id, title, division or role"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            aria-label="Filter tasks"
          />
        }
      >
        <div className="tabs" role="group" aria-label="Task filter">
          {FILTERS.map((option) => (
            <button
              key={option.value}
              type="button"
              className="tab"
              aria-pressed={filter === option.value}
              onClick={() => setFilter(option.value)}
            >
              {option.label}
            </button>
          ))}
        </div>

        <div className="stack" style={{ marginTop: 14 }}>
          {tasks.error && !tasks.data ? (
            <ErrorState error={tasks.error} onRetry={tasks.refresh} />
          ) : tasks.loading && !tasks.data ? (
            <LoadingPanel label="Loading tasks" />
          ) : rows.length === 0 ? (
            <EmptyState
              title={query ? "No tasks match the filter" : "No tasks"}
              description={
                query
                  ? "Clear the search or choose a different filter."
                  : "The bridge has not reported any tasks yet. Submit an objective from the overview."
              }
            />
          ) : (
            <div className="table-wrap">
              <table className="table">
                <caption>
                  Showing {formatNumber(rows.length)} task{rows.length === 1 ? "" : "s"}
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Task</th>
                    <th scope="col">Status</th>
                    <th scope="col">Division</th>
                    <th scope="col">Agent</th>
                    <th scope="col">Progress</th>
                    <th scope="col">Priority</th>
                    <th scope="col">Updated</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((task) => (
                    <tr key={task.id}>
                      <td>
                        <Link href={`/tasks/${encodeURIComponent(task.id)}`}>
                          {task.title}
                        </Link>
                        <div className="faint small mono">{task.id}</div>
                      </td>
                      <td>
                        <StatusBadge
                          value={task.status}
                          tone={taskTone(task.status)}
                          label={task.status ? titleCaseStatus(task.status) : undefined}
                          compact
                        />
                        {task.requiresApproval ? (
                          <div className="faint small">Needs approval</div>
                        ) : null}
                      </td>
                      <td>{task.division ?? <Unknown />}</td>
                      <td>{task.agentRole ?? task.agentId ?? <Unknown />}</td>
                      <td style={{ minWidth: 120 }}>
                        <ProgressBar
                          percent={task.progressPercent}
                          label={`Progress for ${task.title}`}
                        />
                        <span className="faint small">
                          {task.progressPercent === null ? "Unknown" : `${task.progressPercent}%`}
                        </span>
                      </td>
                      <td>{task.priority ?? <Unknown />}</td>
                      <td>
                        <TimeAgo value={task.updatedAt ?? task.createdAt} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </Panel>
    </div>
  );
}
