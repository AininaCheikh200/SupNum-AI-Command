"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

import { PageHeader } from "@/components/PageHeader";
import { Panel } from "@/components/Panel";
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
import { parseWorkerList } from "@/lib/api/parse";
import { formatMb, formatNumber } from "@/lib/format";
import { isOnlineWorker, workerTone } from "@/lib/status";
import { useLiveData } from "@/lib/useLiveData";

type Filter = "all" | "online" | "ready" | "offline";

export default function WorkersPage() {
  const workers = useLiveData(endpoints.workers, parseWorkerList, { intervalMs: 10_000 });
  const [filter, setFilter] = useState<Filter>("all");
  const [query, setQuery] = useState("");

  const rows = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return (workers.data ?? []).filter((worker) => {
      const online = isOnlineWorker(worker.status);
      if (filter === "online" && !online) return false;
      if (filter === "ready" && worker.executionReady !== true) return false;
      if (filter === "offline" && online) return false;
      if (!needle) return true;
      return [worker.id, worker.name, worker.os, worker.architecture, worker.status, worker.dockerVersion]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(needle));
    });
  }, [workers.data, filter, query]);

  const list = workers.data ?? [];
  const online = list.filter((worker) => isOnlineWorker(worker.status)).length;
  const ready = list.filter((worker) => worker.executionReady === true).length;

  return (
    <div className="page">
      <PageHeader
        title="Worker fleet"
        description="Machines enrolled with the control plane. A worker without a healthy Docker runtime is online but not execution-ready."
        updatedAt={workers.lastUpdated}
        refreshing={workers.refreshing}
        actions={
          <button
            type="button"
            className="button"
            onClick={workers.refresh}
            disabled={workers.loading}
          >
            Refresh
          </button>
        }
      />

      {workers.isStale ? <StaleNotice onRetry={workers.refresh} /> : null}

      <div className="grid grid--metrics">
        <div className="metric">
          <span className="metric__label">Enrolled</span>
          <span className="metric__value">{workers.data ? formatNumber(list.length) : <Unknown />}</span>
          <span className="metric__hint">All registered workers</span>
        </div>
        <div className="metric metric--success">
          <span className="metric__label">Online</span>
          <span className="metric__value">{workers.data ? formatNumber(online) : <Unknown />}</span>
          <span className="metric__hint">Heartbeat within tolerance</span>
        </div>
        <div className="metric metric--info">
          <span className="metric__label">Execution-ready</span>
          <span className="metric__value">{workers.data ? formatNumber(ready) : <Unknown />}</span>
          <span className="metric__hint">Docker runtime healthy</span>
        </div>
        <div className="metric metric--warning">
          <span className="metric__label">Online, not ready</span>
          <span className="metric__value">
            {workers.data ? formatNumber(Math.max(0, online - ready)) : <Unknown />}
          </span>
          <span className="metric__hint">Reachable but cannot run jobs</span>
        </div>
      </div>

      <Panel
        title="Workers"
        actions={
          <input
            className="input search"
            type="search"
            placeholder="Filter by name, id, OS or status"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            aria-label="Filter workers"
          />
        }
      >
        <div className="tabs" role="group" aria-label="Worker filter">
          {(
            [
              { value: "all", label: "All" },
              { value: "online", label: "Online" },
              { value: "ready", label: "Execution-ready" },
              { value: "offline", label: "Offline" },
            ] as const
          ).map((option) => (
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
          {workers.error && !workers.data ? (
            <ErrorState error={workers.error} onRetry={workers.refresh} />
          ) : workers.loading && !workers.data ? (
            <LoadingPanel label="Loading worker fleet" />
          ) : rows.length === 0 ? (
            <EmptyState
              title={query ? "No workers match the filter" : "No workers enrolled"}
              description={
                query
                  ? "Clear the search or choose a different filter."
                  : "Enroll a worker with `supnum-worker enroll` using a one-time token from the hub."
              }
            />
          ) : (
            <div className="table-wrap">
              <table className="table">
                <caption>
                  {formatNumber(rows.length)} worker{rows.length === 1 ? "" : "s"} shown
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Worker</th>
                    <th scope="col">Status</th>
                    <th scope="col">Execution</th>
                    <th scope="col">Platform</th>
                    <th scope="col">CPU / memory</th>
                    <th scope="col">Current job</th>
                    <th scope="col">Heartbeat</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((worker) => (
                    <tr key={worker.id}>
                      <td>
                        <Link href={`/workers/${encodeURIComponent(worker.id)}`}>
                          {worker.name}
                        </Link>
                        <div className="faint small mono">{worker.id}</div>
                      </td>
                      <td>
                        <StatusBadge
                          value={worker.status}
                          tone={workerTone(worker.status)}
                          compact
                        />
                      </td>
                      <td>
                        {worker.executionReady === true ? (
                          <StatusBadge value="READY" tone="success" label="Ready" compact />
                        ) : worker.executionReady === false ? (
                          <StatusBadge value="NOT_READY" tone="warning" label="Not ready" compact />
                        ) : (
                          <Unknown />
                        )}
                        {worker.dockerAvailable === false ? (
                          <div className="faint small">
                            {worker.dockerError ? `Docker: ${worker.dockerError}` : "Docker unavailable"}
                          </div>
                        ) : null}
                      </td>
                      <td>
                        {[worker.os, worker.osVersion, worker.architecture]
                          .filter(Boolean)
                          .join(" ") || <Unknown />}
                      </td>
                      <td>
                        {worker.cpuCores === null ? "?" : `${worker.cpuCores} cores`}
                        {" · "}
                        {formatMb(worker.memoryTotalMb)}
                      </td>
                      <td className="mono small">{worker.currentJobId ?? <Unknown />}</td>
                      <td>
                        <TimeAgo value={worker.lastHeartbeatAt} />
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
