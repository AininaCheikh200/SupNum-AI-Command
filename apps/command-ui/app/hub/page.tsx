"use client";

import Link from "next/link";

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
import { endpoints } from "@/lib/api/endpoints";
import { parseSystem } from "@/lib/api/parse";
import { formatDuration } from "@/lib/format";
import { useBridge } from "@/lib/bridge";
import { useLiveData } from "@/lib/useLiveData";

export default function HubPage() {
  const system = useLiveData(endpoints.system, parseSystem, { intervalMs: 15_000 });
  const { connection, bridgeConfigured, detail, lastContactAt } = useBridge();
  const data = system.data;

  return (
    <div className="page">
      <PageHeader
        title="Hub and system health"
        description="The control-plane host that runs the bridge. Resource figures are supplied by the bridge; missing figures stay unknown."
        updatedAt={system.lastUpdated}
        refreshing={system.refreshing}
        actions={
          <button
            type="button"
            className="button"
            onClick={system.refresh}
            disabled={system.loading}
          >
            Refresh
          </button>
        }
      />

      {system.isStale ? <StaleNotice onRetry={system.refresh} /> : null}

      <div className="grid grid--metrics">
        <div className="metric">
          <span className="metric__label">UI to bridge</span>
          <span className="metric__value">
            <StatusBadge
              value={connection}
              tone={connection === "live" || connection === "polling" ? "success" : "danger"}
              label={connection === "live" ? "Connected" : connection === "polling" ? "Reachable" : "Not connected"}
            />
          </span>
          <span className="metric__hint">
            {bridgeConfigured === false
              ? "SUPNUM_BRIDGE_URL is unset"
              : detail ?? "Bridge URL configured on the UI server"}
          </span>
        </div>
        <div className="metric">
          <span className="metric__label">Last contact</span>
          <span className="metric__value">
            {lastContactAt ? <TimeAgo value={new Date(lastContactAt).toISOString()} /> : <Unknown />}
          </span>
          <span className="metric__hint">From the browser to the UI proxy</span>
        </div>
        <div className="metric">
          <span className="metric__label">Hub status</span>
          <span className="metric__value">
            {data ? (
              <StatusBadge
                value={data.hub.status}
                tone={data.hub.status?.toLowerCase() === "ok" ? "success" : "warning"}
                label={data.hub.status ?? "Unknown"}
              />
            ) : (
              <Unknown />
            )}
          </span>
          <span className="metric__hint">Reported by /v1/system</span>
        </div>
        <div className="metric">
          <span className="metric__label">Uptime</span>
          <span className="metric__value">{formatDuration(data?.hub.uptimeSeconds)}</span>
          <span className="metric__hint">Since the hub process started</span>
        </div>
      </div>

      {system.error && !data ? (
        <ErrorState error={system.error} title="Could not load system health" onRetry={system.refresh} />
      ) : system.loading && !data ? (
        <LoadingPanel label="Loading system health" />
      ) : !data ? (
        <EmptyState
          title="No system data"
          description="The bridge did not return GET /v1/system. Health cannot be confirmed."
          action={
            <button type="button" className="button" onClick={system.refresh}>
              Try again
            </button>
          }
        />
      ) : (
        <>
          <div className="grid grid--two">
            <Panel title="Host">
              <div className="stack">
                <KeyValue
                  items={[
                    { label: "Hostname", value: data.hub.hostname ?? <Unknown /> },
                    { label: "Bridge version", value: data.hub.version ?? <Unknown /> },
                    { label: "Status", value: data.hub.status ?? <Unknown /> },
                    { label: "Uptime", value: formatDuration(data.hub.uptimeSeconds) },
                    { label: "Snapshot time", value: <Timestamp value={data.updatedAt} /> },
                  ]}
                />
                <ResourceMeter label="CPU" percent={data.hub.cpuPercent} />
                <ResourceMeter label="Memory used" percent={data.hub.memoryUsedPercent} />
                <ResourceMeter label="Disk used" percent={data.hub.diskUsedPercent} />
              </div>
            </Panel>

            <Panel
              title="Configuration checklist"
              description="What must be true for the dashboard to show real data."
            >
              <ul className="criteria">
                <li>
                  The UI server has <code className="code">SUPNUM_BRIDGE_URL</code> set to the
                  hub bridge base URL.
                </li>
                <li>
                  The UI server has <code className="code">SUPNUM_BRIDGE_TOKEN</code> set. The
                  value stays server-side and is never sent to the browser.
                </li>
                <li>
                  The hub exposes <code className="code">/health</code> and{" "}
                  <code className="code">/v1/system</code> through the bridge.
                </li>
                <li>
                  Workers enroll with a one-time token and report{" "}
                  <code className="code">execution_ready</code> only when Docker is healthy.
                </li>
              </ul>
              <p className="faint small" style={{ marginTop: 10 }}>
                <Link href="/workers">Review the worker fleet</Link> or{" "}
                <Link href="/models">model gateway health</Link>.
              </p>
            </Panel>
          </div>

          <Panel
            title="System events"
            description="Events reported by the bridge. Only the latest are shown here; the operations view has the full feed."
            actions={
              <Link className="button button--small" href="/operations">
                Live operations
              </Link>
            }
          >
            <EventList
              events={data.criticalEvents}
              emptyTitle="No system events"
              emptyDescription="The bridge returned no recent events."
            />
          </Panel>
        </>
      )}
    </div>
  );
}
