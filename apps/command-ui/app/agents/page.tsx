"use client";

import Link from "next/link";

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
import { parseAgentList, parseDivisionList } from "@/lib/api/parse";
import type { AgentSummary } from "@/lib/api/types";
import { formatNumber } from "@/lib/format";
import { agentTone } from "@/lib/status";
import { useLiveData } from "@/lib/useLiveData";

function AgentCard({ agent }: { agent: AgentSummary }) {
  return (
    <article className="card">
      <div className="card__head">
        <div>
          <p className="card__title">{agent.name}</p>
          <p className="card__meta">
            <span>{agent.role ?? "Role unknown"}</span>
            <span>{agent.division ?? "Division unknown"}</span>
            <span>Model {agent.modelAlias ?? "Unknown"}</span>
          </p>
        </div>
        <StatusBadge value={agent.status} tone={agentTone(agent.status)} compact />
      </div>
      <div className="card__body stack stack--tight">
        {agent.currentTaskId ? (
          <p className="small">
            Working on{" "}
            <Link href={`/tasks/${encodeURIComponent(agent.currentTaskId)}`}>
              {agent.currentTaskId}
            </Link>
          </p>
        ) : (
          <p className="faint small">No current task reported.</p>
        )}
        {agent.permissions.length === 0 ? (
          <p className="faint small">No permissions reported.</p>
        ) : (
          <div className="chips">
            {agent.permissions.map((permission) => (
              <span className="chip" key={permission}>
                {permission}
              </span>
            ))}
          </div>
        )}
        <p className="faint small">
          Last active <TimeAgo value={agent.lastActiveAt} />
        </p>
      </div>
    </article>
  );
}

export default function AgentsPage() {
  const divisions = useLiveData(endpoints.divisions, parseDivisionList, { intervalMs: 30_000 });
  const agents = useLiveData(endpoints.agents, parseAgentList, { intervalMs: 30_000 });

  const divisionList = divisions.data ?? [];
  const agentList = agents.data ?? [];
  const groupedIds = new Set(
    divisionList.flatMap((division) => division.agents.map((agent) => agent.id)),
  );
  const ungrouped = agentList.filter((agent) => !groupedIds.has(agent.id));

  const loading = (divisions.loading && !divisions.data) || (agents.loading && !agents.data);
  const failed = (divisions.error && !divisions.data) && (agents.error && !agents.data);

  return (
    <div className="page">
      <PageHeader
        title="Teams and agents"
        description="Divisions, roles, models and permissions reported by the control plane. Permissions are shown exactly as supplied; the UI does not infer authority."
        updatedAt={divisions.lastUpdated ?? agents.lastUpdated}
        refreshing={divisions.refreshing || agents.refreshing}
        actions={
          <button
            type="button"
            className="button"
            onClick={() => {
              divisions.refresh();
              agents.refresh();
            }}
            disabled={loading}
          >
            Refresh
          </button>
        }
      />

      {divisions.isStale || agents.isStale ? (
        <StaleNotice
          onRetry={() => {
            divisions.refresh();
            agents.refresh();
          }}
        />
      ) : null}

      {failed ? (
        <ErrorState
          error={divisions.error ?? agents.error}
          title="Could not load teams and agents"
          onRetry={() => {
            divisions.refresh();
            agents.refresh();
          }}
        />
      ) : loading ? (
        <LoadingPanel label="Loading teams and agents" />
      ) : (
        <>
          <div className="grid grid--metrics">
            <div className="metric">
              <span className="metric__label">Divisions</span>
              <span className="metric__value">
                {divisions.data ? formatNumber(divisionList.length) : <Unknown />}
              </span>
              <span className="metric__hint">Reported by the bridge</span>
            </div>
            <div className="metric">
              <span className="metric__label">Agents</span>
              <span className="metric__value">
                {agents.data ? formatNumber(agentList.length) : <Unknown />}
              </span>
              <span className="metric__hint">Configured roles</span>
            </div>
            <div className="metric metric--success">
              <span className="metric__label">Active</span>
              <span className="metric__value">
                {agents.data
                  ? formatNumber(
                      agentList.filter((agent) => (agent.status ?? "").toUpperCase() === "ACTIVE")
                        .length,
                    )
                  : <Unknown />}
              </span>
              <span className="metric__hint">Status ACTIVE</span>
            </div>
          </div>

          {divisionList.length === 0 ? (
            <EmptyState
              title="No divisions reported"
              description="The bridge does not expose divisions yet. Agents are listed below when available."
            />
          ) : (
            divisionList.map((division) => (
              <Panel
                key={division.id}
                title={division.name}
                description={division.purpose ?? "No purpose reported."}
                actions={<span className="faint small mono">{division.id}</span>}
              >
                {division.agents.length === 0 ? (
                  <p className="faint">No agents in this division.</p>
                ) : (
                  <div className="grid grid--three">
                    {division.agents.map((agent) => (
                      <AgentCard key={agent.id} agent={agent} />
                    ))}
                  </div>
                )}
              </Panel>
            ))
          )}

          {ungrouped.length > 0 ? (
            <Panel
              title="Agents without a division"
              description="These agents were not present in any division payload."
            >
              <div className="grid grid--three">
                {ungrouped.map((agent) => (
                  <AgentCard key={agent.id} agent={agent} />
                ))}
              </div>
            </Panel>
          ) : null}

          {divisionList.length === 0 && agentList.length === 0 ? (
            <EmptyState
              title="No agent data"
              description="Neither /v1/divisions nor /v1/agents returned data. Check the bridge routes."
            />
          ) : null}
        </>
      )}
    </div>
  );
}
