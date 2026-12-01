"use client";

import Link from "next/link";

import { CommandHero } from "@/components/CommandHero";
import { EventList } from "@/components/EventList";
import { MetricCard, ResourceMeter } from "@/components/Panels";
import { ObjectiveForm } from "@/components/ObjectiveForm";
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
import { parseSystem } from "@/lib/api/parse";
import { endpoints } from "@/lib/api/endpoints";
import { formatCurrency, formatDuration, formatNumber } from "@/lib/format";
import { modelTone, taskTone, workerTone } from "@/lib/status";
import { useLiveData } from "@/lib/useLiveData";

export default function OverviewPage() {
  const system = useLiveData(endpoints.system, parseSystem, { intervalMs: 15_000 });
  const data = system.data;

  return (
    <div className="page">
      <PageHeader
        title="Command overview"
        description={
          data?.project.objective ??
          "Mission status, live counts and control-plane health. Unknown values stay unknown."
        }
        updatedAt={system.lastUpdated}
        refreshing={system.refreshing}
        actions={
          <>
            <Link className="button" href="/operations">
              Live operations
            </Link>
            <button
              type="button"
              className="button button--ghost"
              onClick={system.refresh}
              disabled={system.loading}
            >
              Refresh
            </button>
          </>
        }
      />

      <CommandHero data={data} />

      {system.isStale ? <StaleNotice onRetry={system.refresh} /> : null}

      {system.error && !data ? (
        <ErrorState error={system.error} onRetry={system.refresh} />
      ) : system.loading && !data ? (
        <LoadingPanel label="Loading command overview" />
      ) : !data ? (
        <EmptyState
          title="No overview data"
          description="The bridge returned an empty overview. Check that GET /v1/system is implemented."
          action={
            <button type="button" className="button" onClick={system.refresh}>
              Try again
            </button>
          }
        />
      ) : (
        <>
          <div className="grid grid--metrics">
            <MetricCard
              label="Project"
              value={
                data.project.name ? (
                  <span>{data.project.name}</span>
                ) : (
                  <Unknown label="Unnamed project" />
                )
              }
              hint={
                data.project.phase || data.project.status ? (
                  <StatusBadge
                    value={data.project.status ?? data.project.phase}
                    tone={taskTone(data.project.status)}
                    label={data.project.status ?? data.project.phase ?? undefined}
                    compact
                  />
                ) : (
                  "No phase reported"
                )
              }
            />
            <MetricCard
              label="Active tasks"
              value={formatNumber(data.tasks.active)}
              hint={`${formatNumber(data.tasks.total)} total`}
              tone="info"
            />
            <MetricCard
              label="Completed"
              value={formatNumber(data.tasks.completed)}
              hint="Reported by the control plane"
              tone="success"
            />
            <MetricCard
              label="Blocked"
              value={formatNumber(data.tasks.blocked)}
              hint="Needs attention"
              tone={data.tasks.blocked && data.tasks.blocked > 0 ? "danger" : "neutral"}
            />
            <MetricCard
              label="Pending approvals"
              value={formatNumber(data.tasks.pendingApproval)}
              hint={
                data.tasks.pendingApproval && data.tasks.pendingApproval > 0 ? (
                  <Link href="/approvals">Review queue</Link>
                ) : (
                  "Nothing waiting"
                )
              }
              tone={data.tasks.pendingApproval && data.tasks.pendingApproval > 0 ? "warning" : "neutral"}
            />
            <MetricCard
              label="Workers online"
              value={formatNumber(data.workers.online)}
              hint={`${formatNumber(data.workers.executionReady)} execution-ready · ${formatNumber(data.workers.total)} enrolled`}
              tone="success"
            />
            <MetricCard
              label="Active agents"
              value={formatNumber(data.agents.active)}
              hint={`${formatNumber(data.agents.total)} configured`}
              tone="info"
            />
            <MetricCard
              label="Models healthy"
              value={formatNumber(data.models.healthy)}
              hint={`${formatNumber(data.models.degraded)} degraded · ${formatNumber(data.models.total)} total`}
              tone={data.models.degraded && data.models.degraded > 0 ? "warning" : "success"}
            />
            <MetricCard
              label="Budget remaining"
              value={formatCurrency(data.usage.budgetRemainingUsd)}
              hint="Estimated by the gateway"
              tone="neutral"
            />
            <MetricCard
              label="Estimated usage"
              value={formatCurrency(data.usage.estimatedCostUsd)}
              hint={`${formatNumber(data.usage.tokensTotal)} tokens`}
              tone="neutral"
            />
          </div>

          <div className="grid grid--two">
            <Panel
              title="Hub health"
              description="The control-plane host. Unavailable measurements are unknown."
              actions={
                <StatusBadge
                  value={data.hub.status}
                  tone={data.hub.status?.toLowerCase() === "ok" ? "success" : "warning"}
                  compact
                />
              }
            >
              <div className="stack">
                <dl className="key-value">
                  <div className="key-value__row">
                    <dt>Hostname</dt>
                    <dd>{data.hub.hostname ?? <Unknown />}</dd>
                  </div>
                  <div className="key-value__row">
                    <dt>Bridge version</dt>
                    <dd>{data.hub.version ?? <Unknown />}</dd>
                  </div>
                  <div className="key-value__row">
                    <dt>Uptime</dt>
                    <dd>{formatDuration(data.hub.uptimeSeconds)}</dd>
                  </div>
                  <div className="key-value__row">
                    <dt>Last update</dt>
                    <dd>
                      <TimeAgo value={data.updatedAt} />
                    </dd>
                  </div>
                </dl>
                <ResourceMeter label="CPU" percent={data.hub.cpuPercent} />
                <ResourceMeter label="Memory used" percent={data.hub.memoryUsedPercent} />
                <ResourceMeter label="Disk used" percent={data.hub.diskUsedPercent} />
                <Link className="small" href="/hub">
                  Open hub health detail →
                </Link>
              </div>
            </Panel>

            <Panel
              title="Recent critical events"
              description="Only events reported by the bridge are shown."
              actions={
                <Link className="button button--small" href="/operations">
                  All operations
                </Link>
              }
            >
              <EventList
                events={data.criticalEvents}
                limit={8}
                emptyTitle="No critical events"
                emptyDescription="The bridge has not reported recent events."
              />
            </Panel>
          </div>

          <div className="grid grid--two">
            <Panel
              title="Submit an objective"
              description="The executive coordinator plans and decomposes the objective. This posts to the provisional /v1/objectives endpoint."
            >
              <ObjectiveForm />
            </Panel>

            <Panel title="Fleet and division snapshot">
              <div className="stack">
                <div className="kpi-strip">
                  <span>
                    Workers: <strong>{formatNumber(data.workers.online)}</strong> online /{" "}
                    {formatNumber(data.workers.total)}
                  </span>
                  <span>
                    Execution-ready: <strong>{formatNumber(data.workers.executionReady)}</strong>
                  </span>
                  <span>
                    Offline: <strong>{formatNumber(data.workers.offline)}</strong>
                  </span>
                </div>
                <div className="divider" />
                <ul className="link-list">
                  <li>
                    <Link href="/workers">Worker fleet and runtimes →</Link>
                  </li>
                  <li>
                    <Link href="/agents">Divisions, roles and permissions →</Link>
                  </li>
                  <li>
                    <Link href="/approvals">Pending human approvals →</Link>
                  </li>
                  <li>
                    <Link href="/models">Model providers and budget →</Link>
                  </li>
                </ul>
                <div className="hero-note">
                  A worker with no healthy Docker runtime stays{" "}
                  <StatusBadge
                    value="ONLINE_NOT_EXECUTION_READY"
                    tone={workerTone("ONLINE_NOT_EXECUTION_READY")}
                    compact
                  />{" "}
                  and must not receive execution jobs.
                </div>
              </div>
            </Panel>
          </div>
        </>
      )}
    </div>
  );
}
