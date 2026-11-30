"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

import { ApprovalDecision } from "@/components/ApprovalDecision";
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
import { Timestamp, TimeAgo } from "@/components/Time";
import { endpoints } from "@/lib/api/endpoints";
import { parseApprovalList } from "@/lib/api/parse";
import { formatNumber } from "@/lib/format";
import { approvalTone, isOpenApproval, riskTone } from "@/lib/status";
import { useLiveData } from "@/lib/useLiveData";

type Filter = "open" | "all" | "decided";

export default function ApprovalsPage() {
  const approvals = useLiveData(endpoints.approvals, parseApprovalList, { intervalMs: 10_000 });
  const [filter, setFilter] = useState<Filter>("open");

  const rows = useMemo(() => {
    const all = approvals.data ?? [];
    return all.filter((approval) => {
      const open = isOpenApproval(approval.status);
      if (filter === "open") return open;
      if (filter === "decided") return !open;
      return true;
    });
  }, [approvals.data, filter]);

  const openCount = (approvals.data ?? []).filter((approval) => isOpenApproval(approval.status)).length;

  return (
    <div className="page">
      <PageHeader
        title="Human approvals"
        description="Merges, releases, destructive operations and other gated actions wait here. An approval is only effective if the bridge records it."
        updatedAt={approvals.lastUpdated}
        refreshing={approvals.refreshing}
        actions={
          <button
            type="button"
            className="button"
            onClick={approvals.refresh}
            disabled={approvals.loading}
          >
            Refresh
          </button>
        }
      />

      {approvals.isStale ? <StaleNotice onRetry={approvals.refresh} /> : null}

      <div className="grid grid--metrics">
        <div className="metric metric--warning">
          <span className="metric__label">Open requests</span>
          <span className="metric__value">
            {approvals.data ? formatNumber(openCount) : <Unknown />}
          </span>
          <span className="metric__hint">Awaiting a human decision</span>
        </div>
        <div className="metric">
          <span className="metric__label">Total reported</span>
          <span className="metric__value">
            {approvals.data ? formatNumber(approvals.data.length) : <Unknown />}
          </span>
          <span className="metric__hint">Includes decided requests</span>
        </div>
      </div>

      <Panel title="Queue">
        <div className="tabs" role="group" aria-label="Approval filter">
          {(
            [
              { value: "open", label: "Open" },
              { value: "decided", label: "Decided" },
              { value: "all", label: "All" },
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
          {approvals.error && !approvals.data ? (
            <ErrorState error={approvals.error} onRetry={approvals.refresh} />
          ) : approvals.loading && !approvals.data ? (
            <LoadingPanel label="Loading approvals" />
          ) : rows.length === 0 ? (
            <EmptyState
              title={filter === "open" ? "Nothing waiting for approval" : "No approvals to show"}
              description={
                filter === "open"
                  ? "No open requests were reported by the bridge. This is not proof that none exist if the endpoint is unavailable."
                  : "Choose another filter to see other requests."
              }
            />
          ) : (
            <div className="stack">
              {rows.map((approval) => {
                const open = isOpenApproval(approval.status);
                return (
                  <article className="card" key={approval.id}>
                    <div className="card__head">
                      <div>
                        <p className="card__title">
                          {approval.summary ?? approval.kind ?? approval.id}
                        </p>
                        <p className="card__meta">
                          <span className="mono">{approval.id}</span>
                          {approval.taskId ? (
                            <Link href={`/tasks/${encodeURIComponent(approval.taskId)}`}>
                              Task {approval.taskTitle ?? approval.taskId}
                            </Link>
                          ) : null}
                          <span>Kind {approval.kind ?? "Unknown"}</span>
                        </p>
                      </div>
                      <div className="row">
                        <StatusBadge
                          value={approval.riskLevel ?? "RISK_UNKNOWN"}
                          tone={riskTone(approval.riskLevel)}
                          label={`Risk ${approval.riskLevel ?? "Unknown"}`}
                          compact
                        />
                        <StatusBadge
                          value={approval.status}
                          tone={approvalTone(approval.status)}
                          compact
                        />
                      </div>
                    </div>

                    <div className="card__body stack stack--tight">
                      {approval.reason ? (
                        <p className="small">
                          <span className="field__label">Reason: </span>
                          {approval.reason}
                        </p>
                      ) : null}
                      {approval.scope ? (
                        <p className="small muted">
                          <span className="field__label">Scope: </span>
                          {approval.scope}
                        </p>
                      ) : null}
                      <p className="card__meta">
                        <span>Requested by {approval.requestedBy ?? "Unknown"}</span>
                        <span>
                          Requested <TimeAgo value={approval.createdAt} />
                        </span>
                        <span>
                          Expires <Timestamp value={approval.expiresAt} />
                        </span>
                        {approval.decidedAt ? (
                          <span>
                            Decided <TimeAgo value={approval.decidedAt} />
                          </span>
                        ) : null}
                      </p>
                      {approval.decisionNote ? (
                        <p className="small">
                          <span className="field__label">Decision note: </span>
                          {approval.decisionNote}
                        </p>
                      ) : null}
                      {open ? (
                        <ApprovalDecision approvalId={approval.id} />
                      ) : (
                        <p className="faint small">This request is no longer open.</p>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      </Panel>
    </div>
  );
}
