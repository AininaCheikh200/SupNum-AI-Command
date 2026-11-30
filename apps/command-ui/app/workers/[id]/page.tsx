"use client";

import Link from "next/link";
import { useParams } from "next/navigation";

import { EventList } from "@/components/EventList";
import { PageHeader } from "@/components/PageHeader";
import { Panel } from "@/components/Panel";
import { KeyValue, ResourceMeter } from "@/components/Panels";
import { StatusBadge } from "@/components/StatusBadge";
import {
  EmptyState,
  ErrorState,
  LoadingPanel,
  StaleNotice,
  Unknown,
} from "@/components/StateViews";
import { Timestamp, TimeAgo } from "@/components/Time";
import { WorkerActions } from "@/components/WorkerActions";
import { endpoints } from "@/lib/api/endpoints";
import { parseWorkerDetail } from "@/lib/api/parse";
import { formatMb, formatNumber, formatPercent } from "@/lib/format";
import { isOnlineWorker, taskTone, workerTone } from "@/lib/status";
import { useLiveData } from "@/lib/useLiveData";

export default function WorkerDetailPage() {
  const params = useParams<{ id: string }>();
  const workerId = typeof params.id === "string" ? params.id : "";
  const worker = useLiveData(
    endpoints.worker(workerId),
    (raw) => parseWorkerDetail(raw, workerId),
    { intervalMs: 10_000 },
  );
  const data = worker.data;
  const paused = (data?.status ?? "").toUpperCase() === "PAUSED";

  return (
    <div className="page">
      <p className="breadcrumb">
        <Link href="/workers">Workers</Link> / <span className="mono">{workerId}</span>
      </p>

      <PageHeader
        title={data?.name || "Worker detail"}
        description={
          data
            ? `${data.os ?? "Unknown OS"} ${data.osVersion ?? ""} ${data.architecture ?? ""}`.trim()
            : "Capabilities, load and recent jobs for this worker."
        }
        updatedAt={worker.lastUpdated}
        refreshing={worker.refreshing}
        actions={
          <>
            {data ? (
              <StatusBadge value={data.status} tone={workerTone(data.status)} label={data.status ?? "Status unknown"} />
            ) : null}
            <button
              type="button"
              className="button"
              onClick={worker.refresh}
              disabled={worker.loading}
            >
              Refresh
            </button>
          </>
        }
      />

      {worker.isStale ? <StaleNotice onRetry={worker.refresh} /> : null}

      {worker.error && !data ? (
        <ErrorState error={worker.error} title="Could not load this worker" onRetry={worker.refresh} />
      ) : worker.loading && !data ? (
        <LoadingPanel label="Loading worker detail" />
      ) : !data ? (
        <EmptyState
          title="Worker not found"
          description="The bridge returned no detail for this worker id."
          action={
            <Link className="button" href="/workers">
              Back to workers
            </Link>
          }
        />
      ) : (
        <>
          <div className="grid grid--metrics">
            <div className="metric">
              <span className="metric__label">Execution readiness</span>
              <span className="metric__value">
                {data.executionReady === true ? (
                  <StatusBadge value="READY" tone="success" label="Ready" />
                ) : data.executionReady === false ? (
                  <StatusBadge value="NOT_READY" tone="warning" label="Not ready" />
                ) : (
                  <Unknown />
                )}
              </span>
              <span className="metric__hint">
                {data.executionReady === false
                  ? "Will not receive execution jobs"
                  : "Docker health gate"}
              </span>
            </div>
            <div className="metric">
              <span className="metric__label">CPU cores</span>
              <span className="metric__value">{data.cpuCores === null ? <Unknown /> : formatNumber(data.cpuCores)}</span>
              <span className="metric__hint">{data.cpuModel ?? "Model unknown"}</span>
            </div>
            <div className="metric">
              <span className="metric__label">Memory</span>
              <span className="metric__value">{formatMb(data.memoryTotalMb)}</span>
              <span className="metric__hint">
                {data.memoryAvailableMb === null
                  ? "Available: unknown"
                  : `${formatMb(data.memoryAvailableMb)} available`}
              </span>
            </div>
            <div className="metric">
              <span className="metric__label">Last heartbeat</span>
              <span className="metric__value">
                <TimeAgo value={data.lastHeartbeatAt} />
              </span>
              <span className="metric__hint">
                {isOnlineWorker(data.status) ? "Worker is reachable" : "Worker is not online"}
              </span>
            </div>
          </div>

          <div className="grid grid--two">
            <Panel title="System" >
              <div className="stack">
                <KeyValue
                  items={[
                    { label: "Worker id", value: <span className="mono">{data.id}</span> },
                    { label: "Status", value: <StatusBadge value={data.status} tone={workerTone(data.status)} compact /> },
                    { label: "OS", value: data.os ?? <Unknown /> },
                    { label: "OS version", value: data.osVersion ?? <Unknown /> },
                    { label: "Architecture", value: data.architecture ?? <Unknown /> },
                    { label: "Daemon version", value: data.daemonVersion ?? <Unknown /> },
                    { label: "Health", value: data.health ?? <Unknown /> },
                    { label: "Enrolled", value: <Timestamp value={data.enrolledAt} /> },
                    { label: "Disk available", value: formatMb(data.diskAvailableMb) },
                    { label: "Current job", value: <span className="mono small">{data.currentJobId ?? <Unknown />}</span> },
                  ]}
                />
                <ResourceMeter label="CPU utilisation" percent={data.cpuPercent} />
                <ResourceMeter
                  label="Memory in use"
                  percent={
                    data.memoryTotalMb && data.memoryUsedMb !== null
                      ? (data.memoryUsedMb / data.memoryTotalMb) * 100
                      : null
                  }
                  detail={
                    data.memoryUsedMb === null
                      ? "Reported usage unknown"
                      : `${formatMb(data.memoryUsedMb)} of ${formatMb(data.memoryTotalMb)}`
                  }
                />
              </div>
            </Panel>

            <Panel title="Docker runtime">
              <div className="stack">
                <KeyValue
                  columns={1}
                  items={[
                    {
                      label: "Available",
                      value:
                        data.dockerAvailable === null ? (
                          <Unknown />
                        ) : data.dockerAvailable ? (
                          <StatusBadge value="AVAILABLE" tone="success" label="Available" compact />
                        ) : (
                          <StatusBadge value="UNAVAILABLE" tone="danger" label="Unavailable" compact />
                        ),
                    },
                    { label: "Version", value: data.dockerVersion ?? <Unknown /> },
                    { label: "Last error", value: data.dockerError ?? "None reported" },
                  ]}
                />
                <div>
                  <span className="field__label">Supported task types</span>
                  {data.supportedTaskTypes.length === 0 ? (
                    <p className="faint">None reported.</p>
                  ) : (
                    <div className="chips">
                      {data.supportedTaskTypes.map((type) => (
                        <span className="chip" key={type}>
                          {type}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                <div>
                  <span className="field__label">Labels</span>
                  {Object.keys(data.labels).length === 0 ? (
                    <p className="faint">No labels.</p>
                  ) : (
                    <div className="chips">
                      {Object.entries(data.labels).map(([key, value]) => (
                        <span className="chip" key={key}>
                          {key}={value}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </Panel>
          </div>

          <Panel
            title="Worker controls"
            description="Operational actions are forwarded to the bridge and audited there. Rejected actions change nothing."
          >
            <WorkerActions workerId={data.id} paused={paused} />
          </Panel>

          <Panel title="Recent jobs">
            {data.recentJobs.length === 0 ? (
              <EmptyState
                title="No recent jobs"
                description="This worker has not reported job history."
              />
            ) : (
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th scope="col">Job</th>
                      <th scope="col">Task</th>
                      <th scope="col">Status</th>
                      <th scope="col">Progress</th>
                      <th scope="col">Updated</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.recentJobs.map((job) => (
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
                        <td>
                          <StatusBadge
                            value={job.status}
                            tone={taskTone(job.status)}
                            compact
                          />
                        </td>
                        <td>{formatPercent(job.progressPercent)}</td>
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

          <Panel title="Worker events">
            <EventList
              events={data.events}
              emptyTitle="No worker events"
              emptyDescription="The bridge has not reported events for this worker."
            />
          </Panel>
        </>
      )}
    </div>
  );
}
