"use client";

import Link from "next/link";
import { useParams } from "next/navigation";

import { EventList } from "@/components/EventList";
import { JobCancelButton } from "@/components/JobCancelButton";
import { PageHeader } from "@/components/PageHeader";
import { Panel } from "@/components/Panel";
import { KeyValue, ProgressBar } from "@/components/Panels";
import { StatusBadge } from "@/components/StatusBadge";
import {
  EmptyState,
  ErrorState,
  InlineAlert,
  LoadingPanel,
  StaleNotice,
  Unknown,
} from "@/components/StateViews";
import { Timestamp, TimeAgo } from "@/components/Time";
import { endpoints } from "@/lib/api/endpoints";
import { parseTaskDetail } from "@/lib/api/parse";
import type { TestEvidence } from "@/lib/api/types";
import {
  formatBytes,
  formatDuration,
  formatNumber,
  truncate,
} from "@/lib/format";
import { approvalTone, taskTone } from "@/lib/status";
import { useLiveData } from "@/lib/useLiveData";

function statusTone(value: string | null | undefined) {
  const key = (value ?? "").toUpperCase();
  if (key === "PASSED" || key === "SUCCEEDED" || key === "APPROVED" || key === "CHANGES_REQUESTED") {
    return key === "APPROVED" ? "success" : "info";
  }
  if (key === "FAILED" || key === "REJECTED") return "danger";
  return "neutral";
}

function Evidence({ evidence }: { evidence: TestEvidence[] }) {
  if (evidence.length === 0) {
    return (
      <EmptyState
        title="No test evidence"
        description="The worker has not reported test commands for this task. The UI does not infer success."
      />
    );
  }
  return (
    <div className="stack stack--tight">
      {evidence.map((item, index) => {
        const passed =
          item.passed === true
            ? "PASSED"
            : item.passed === false
              ? "FAILED"
              : item.exitCode === 0
                ? "PASSED"
                : item.exitCode === null
                  ? null
                  : "FAILED";
        return (
          <div className="card" key={`${item.command ?? "test"}-${index}`}>
            <div className="card__head">
              <span className="mono small">{item.command ?? <Unknown label="Command unknown" />}</span>
              <StatusBadge value={passed} tone={passed === "FAILED" ? "danger" : passed === "PASSED" ? "success" : "neutral"} compact />
            </div>
            <p className="card__meta">
              <span>
                Exit code {item.exitCode === null ? <Unknown /> : item.exitCode}
              </span>
            </p>
            {item.outputTail ? <pre className="log">{item.outputTail}</pre> : null}
          </div>
        );
      })}
    </div>
  );
}

export default function TaskDetailPage() {
  const params = useParams<{ id: string }>();
  const taskId = typeof params.id === "string" ? params.id : "";
  const task = useLiveData(
    endpoints.task(taskId),
    (raw) => parseTaskDetail(raw, taskId),
    { intervalMs: 12_000 },
  );
  const data = task.data;

  return (
    <div className="page">
      <p className="breadcrumb">
        <Link href="/tasks">Tasks</Link> / <span className="mono">{taskId}</span>
      </p>

      <PageHeader
        title={data?.title || "Task detail"}
        description={data?.objective ?? "The bridge has not reported an objective for this task."}
        updatedAt={task.lastUpdated}
        refreshing={task.refreshing}
        actions={
          <>
            {data ? (
              <StatusBadge
                value={data.status}
                tone={taskTone(data.status)}
                label={data.status ?? "Status unknown"}
              />
            ) : null}
            <button
              type="button"
              className="button"
              onClick={task.refresh}
              disabled={task.loading}
            >
              Refresh
            </button>
          </>
        }
      />

      {task.isStale ? <StaleNotice onRetry={task.refresh} /> : null}

      {task.error && !data ? (
        <ErrorState
          error={task.error}
          title="Could not load this task"
          onRetry={task.refresh}
        />
      ) : task.loading && !data ? (
        <LoadingPanel label="Loading task detail" />
      ) : !data ? (
        <EmptyState
          title="Task not found"
          description="The bridge returned no detail for this task id. It may have been deleted or the bridge may not support the endpoint."
          action={
            <Link className="button" href="/tasks">
              Back to tasks
            </Link>
          }
        />
      ) : (
        <>
          {data.failureReason ? (
            <InlineAlert tone="danger">
              <strong>Failure:</strong> {data.failureReason}
            </InlineAlert>
          ) : null}
          {data.blockedReason ? (
            <InlineAlert tone="warning">
              <strong>Blocked:</strong> {data.blockedReason}
            </InlineAlert>
          ) : null}

          <div className="grid grid--two">
            <Panel title="Summary">
              <div className="stack">
                <KeyValue
                  items={[
                    { label: "Task id", value: <span className="mono">{data.id}</span> },
                    { label: "Status", value: <StatusBadge value={data.status} tone={taskTone(data.status)} compact /> },
                    { label: "Priority", value: data.priority ?? <Unknown /> },
                    { label: "Division", value: data.division ?? <Unknown /> },
                    { label: "Agent role", value: data.agentRole ?? <Unknown /> },
                    { label: "Agent id", value: data.agentId ?? <Unknown /> },
                    { label: "Model alias", value: data.modelAlias ?? <Unknown /> },
                    { label: "Job id", value: data.jobId ?? <Unknown /> },
                    { label: "Deadline", value: <Timestamp value={data.deadline} /> },
                    { label: "Created", value: <Timestamp value={data.createdAt} /> },
                    { label: "Started", value: <Timestamp value={data.startedAt} /> },
                    { label: "Finished", value: <Timestamp value={data.finishedAt} /> },
                  ]}
                />
                <div>
                  <span className="field__label">Progress</span>
                  <ProgressBar percent={data.progressPercent} label="Task progress" />
                  <span className="faint small">
                    {data.progressPercent === null ? "Unknown" : `${data.progressPercent}%`}
                  </span>
                </div>
              </div>
            </Panel>

            <Panel title="Objective and context">
              <div className="stack">
                <div>
                  <span className="field__label">Objective</span>
                  <p>{data.objective ?? <Unknown />}</p>
                </div>
                <div>
                  <span className="field__label">Context</span>
                  <p className="muted" style={{ whiteSpace: "pre-wrap" }}>
                    {data.context ?? <Unknown />}
                  </p>
                </div>
                <div>
                  <span className="field__label">Acceptance criteria</span>
                  {data.acceptanceCriteria.length === 0 ? (
                    <p className="faint">No criteria reported.</p>
                  ) : (
                    <ul className="criteria">
                      {data.acceptanceCriteria.map((criterion, index) => (
                        <li key={`${index}-${criterion}`}>{criterion}</li>
                      ))}
                    </ul>
                  )}
                </div>
                <div>
                  <span className="field__label">Dependencies</span>
                  {data.dependencies.length === 0 ? (
                    <p className="faint">No dependencies reported.</p>
                  ) : (
                    <div className="chips">
                      {data.dependencies.map((dependency) => (
                        <Link
                          className="chip"
                          key={dependency}
                          href={`/tasks/${encodeURIComponent(dependency)}`}
                        >
                          {dependency}
                        </Link>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </Panel>
          </div>

          <Panel
            title="Attempts and jobs"
            description="Every execution attempt reported by the worker, newest first."
          >
            {data.jobs.length === 0 ? (
              <EmptyState
                title="No jobs reported"
                description="The task has not been leased to a worker yet, or the bridge does not expose job history."
              />
            ) : (
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th scope="col">Job</th>
                      <th scope="col">Worker</th>
                      <th scope="col">Status</th>
                      <th scope="col">Attempt</th>
                      <th scope="col">Runtime</th>
                      <th scope="col">Updated</th>
                      <th scope="col">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[...data.jobs]
                      .sort((a, b) => (b.updatedAt ?? "").localeCompare(a.updatedAt ?? ""))
                      .map((job) => {
                        const active = !["SUCCEEDED", "FAILED", "CANCELLED"].includes(
                          (job.status ?? "").toUpperCase(),
                        );
                        return (
                          <tr key={job.id}>
                            <td className="mono">{job.id}</td>
                            <td>{job.workerName ?? job.workerId ?? <Unknown />}</td>
                            <td>
                              <StatusBadge value={job.status} tone={taskTone(job.status)} compact />
                            </td>
                            <td className="num">{job.attempt ?? <Unknown />}</td>
                            <td>{formatDuration(job.runtimeSeconds)}</td>
                            <td>
                              <TimeAgo value={job.updatedAt} />
                            </td>
                            <td>
                              {active ? <JobCancelButton jobId={job.id} /> : <span className="faint small">—</span>}
                            </td>
                          </tr>
                        );
                      })}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>

          <div className="grid grid--two">
            <Panel title="Test evidence" description="Reported by the worker. Absence is not success.">
              <Evidence evidence={data.testResults} />
            </Panel>

            <Panel title="Review">
              <div className="stack">
                <KeyValue
                  columns={1}
                  items={[
                    {
                      label: "Status",
                      value: data.review.status ? (
                        <StatusBadge value={data.review.status} tone={statusTone(data.review.status)} compact />
                      ) : (
                        <Unknown />
                      ),
                    },
                    { label: "Reviewer", value: data.review.reviewer ?? <Unknown /> },
                    { label: "Reviewed at", value: <Timestamp value={data.review.at} /> },
                  ]}
                />
                <div>
                  <span className="field__label">Summary</span>
                  <p className="muted" style={{ whiteSpace: "pre-wrap" }}>
                    {data.review.summary ?? <Unknown />}
                  </p>
                </div>
              </div>
            </Panel>
          </div>

          <div className="grid grid--two">
            <Panel title="Changed files">
              {data.changedFiles.length === 0 ? (
                <p className="faint">No changed files reported.</p>
              ) : (
                <ul className="criteria mono">
                  {data.changedFiles.map((file) => (
                    <li key={file}>{file}</li>
                  ))}
                </ul>
              )}
            </Panel>

            <Panel title="Artifacts">
              {data.artifacts.length === 0 ? (
                <p className="faint">No artifacts reported.</p>
              ) : (
                <div className="table-wrap">
                  <table className="table">
                    <thead>
                      <tr>
                        <th scope="col">Name</th>
                        <th scope="col">Size</th>
                        <th scope="col">SHA-256</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.artifacts.map((artifact, index) => (
                        <tr key={`${artifact.name ?? "artifact"}-${index}`}>
                          <td>
                            {artifact.url ? (
                              <a href={artifact.url}>{artifact.name ?? artifact.url}</a>
                            ) : (
                              artifact.name ?? <Unknown />
                            )}
                          </td>
                          <td>{formatBytes(artifact.size)}</td>
                          <td className="mono small">{artifact.sha256 ? truncate(artifact.sha256, 32) : <Unknown />}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Panel>
          </div>

          <div className="grid grid--two">
            <Panel title="Approvals">
              {data.approvals.length === 0 ? (
                <p className="faint">No approvals requested for this task.</p>
              ) : (
                <div className="stack stack--tight">
                  {data.approvals.map((approval) => (
                    <div className="card" key={approval.id}>
                      <div className="card__head">
                        <span className="card__title">
                          {approval.summary ?? approval.kind ?? approval.id}
                        </span>
                        <StatusBadge
                          value={approval.status}
                          tone={approvalTone(approval.status)}
                          compact
                        />
                      </div>
                      <p className="card__meta">
                        <span>Risk {approval.riskLevel ?? "Unknown"}</span>
                        <span>Requested by {approval.requestedBy ?? "Unknown"}</span>
                        <span>
                          <TimeAgo value={approval.createdAt} />
                        </span>
                      </p>
                      <p className="small">
                        <Link href="/approvals">Open approval queue</Link>
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </Panel>

            <Panel title="Events">
              <EventList
                events={data.events}
                emptyTitle="No task events"
                emptyDescription="The bridge has not reported events for this task."
              />
            </Panel>
          </div>

          <Panel title="Log tail" description="Last output reported by the worker.">
            {data.logsTail ? (
              <pre className="log">{data.logsTail}</pre>
            ) : (
              <p className="faint">No log output reported.</p>
            )}
          </Panel>
        </>
      )}
    </div>
  );
}
