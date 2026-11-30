"use client";

import { useState } from "react";

import { PageHeader } from "@/components/PageHeader";
import { Panel } from "@/components/Panel";
import { ResourceMeter } from "@/components/Panels";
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
import { parseModelList, parseUsage } from "@/lib/api/parse";
import {
  formatCurrency,
  formatNumber,
} from "@/lib/format";
import { modelTone } from "@/lib/status";
import { useLiveData } from "@/lib/useLiveData";

export default function ModelsPage() {
  const models = useLiveData(endpoints.models, parseModelList, { intervalMs: 20_000 });
  const usage = useLiveData(endpoints.usage, parseUsage, { intervalMs: 20_000 });
  const [showUsage, setShowUsage] = useState(true);

  const modelList = models.data ?? [];
  const usageData = usage.data;
  const budgetPercent =
    usageData && usageData.budgetTotalUsd && usageData.budgetRemainingUsd !== null
      ? (1 - usageData.budgetRemainingUsd / usageData.budgetTotalUsd) * 100
      : null;

  return (
    <div className="page">
      <PageHeader
        title="Models and usage"
        description="Provider health, rate-limit state and estimated spend reported by the model gateway. Costs are estimates; the provider bill is authoritative."
        updatedAt={models.lastUpdated ?? usage.lastUpdated}
        refreshing={models.refreshing || usage.refreshing}
        actions={
          <button
            type="button"
            className="button"
            onClick={() => {
              models.refresh();
              usage.refresh();
            }}
            disabled={models.loading || usage.loading}
          >
            Refresh
          </button>
        }
      />

      {models.isStale || usage.isStale ? (
        <StaleNotice
          onRetry={() => {
            models.refresh();
            usage.refresh();
          }}
        />
      ) : null}

      <div className="grid grid--metrics">
        <div className="metric">
          <span className="metric__label">Models reported</span>
          <span className="metric__value">
            {models.data ? formatNumber(modelList.length) : <Unknown />}
          </span>
          <span className="metric__hint">Configured aliases</span>
        </div>
        <div className="metric metric--success">
          <span className="metric__label">Healthy</span>
          <span className="metric__value">
            {models.data
              ? formatNumber(
                  modelList.filter((model) =>
                    ["HEALTHY", "OK"].includes((model.status ?? "").toUpperCase()),
                  ).length,
                )
              : <Unknown />}
          </span>
          <span className="metric__hint">Gateway reports healthy</span>
        </div>
        <div className="metric metric--warning">
          <span className="metric__label">Degraded / limited</span>
          <span className="metric__value">
            {models.data
              ? formatNumber(
                  modelList.filter((model) =>
                    ["DEGRADED", "COOLDOWN", "RATE_LIMITED"].includes(
                      (model.status ?? "").toUpperCase(),
                    ),
                  ).length,
                )
              : <Unknown />}
          </span>
          <span className="metric__hint">Needs attention</span>
        </div>
        <div className="metric">
          <span className="metric__label">Estimated spend</span>
          <span className="metric__value">{formatCurrency(usageData?.estimatedCostUsd)}</span>
          <span className="metric__hint">
            {usageData?.tokensTotal === null || usageData === null
              ? "Tokens unknown"
              : `${formatNumber(usageData.tokensTotal)} tokens`}
          </span>
        </div>
      </div>

      {usage.error && !usageData ? (
        <ErrorState error={usage.error} title="Could not load usage" onRetry={usage.refresh} />
      ) : null}

      <div className="grid grid--two">
        <Panel title="Budget" description="Reported by the usage endpoint.">
          {usage.loading && !usageData ? (
            <LoadingPanel label="Loading budget" />
          ) : !usageData ? (
            <EmptyState
              title="No usage data"
              description="The bridge did not return usage. Budget is unknown, not zero."
            />
          ) : (
            <div className="stack">
              <ResourceMeter
                label="Budget consumed"
                percent={budgetPercent}
                detail={
                  usageData.budgetTotalUsd === null
                    ? "Budget total unknown"
                    : `${formatCurrency(usageData.estimatedCostUsd)} estimated of ${formatCurrency(
                        usageData.budgetTotalUsd,
                      )}`
                }
              />
              <dl className="key-value">
                <div className="key-value__row">
                  <dt>Remaining</dt>
                  <dd>{formatCurrency(usageData.budgetRemainingUsd)}</dd>
                </div>
                <div className="key-value__row">
                  <dt>Total budget</dt>
                  <dd>{formatCurrency(usageData.budgetTotalUsd)}</dd>
                </div>
                <div className="key-value__row">
                  <dt>Tokens</dt>
                  <dd>{formatNumber(usageData.tokensTotal)}</dd>
                </div>
                <div className="key-value__row">
                  <dt>Updated</dt>
                  <dd>
                    <TimeAgo value={usageData.updatedAt} />
                  </dd>
                </div>
              </dl>
            </div>
          )}
        </Panel>

        <Panel title="Rate limit and health summary" description="Model alias status as reported.">
          {modelList.length === 0 ? (
            <p className="faint">No models reported.</p>
          ) : (
            <div className="chips">
              {modelList.map((model) => (
                <StatusBadge
                  key={model.id}
                  value={model.status}
                  tone={modelTone(model.status)}
                  label={`${model.alias ?? model.model ?? model.id}: ${model.status ?? "Unknown"}`}
                  compact
                />
              ))}
            </div>
          )}
        </Panel>
      </div>

      <Panel
        title="Model health"
        description="Latency, errors and rate-limit state per alias."
      >
        {models.error && !models.data ? (
          <ErrorState error={models.error} onRetry={models.refresh} />
        ) : models.loading && !models.data ? (
          <LoadingPanel label="Loading models" />
        ) : modelList.length === 0 ? (
          <EmptyState
            title="No models reported"
            description="Check that the bridge proxies the model gateway's /v1/models endpoint."
          />
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">Alias</th>
                  <th scope="col">Provider</th>
                  <th scope="col">Status</th>
                  <th scope="col" className="num">Requests</th>
                  <th scope="col" className="num">Tokens in</th>
                  <th scope="col" className="num">Tokens out</th>
                  <th scope="col" className="num">Latency</th>
                  <th scope="col" className="num">Errors</th>
                  <th scope="col" className="num">Est. cost</th>
                  <th scope="col">Cooldown</th>
                </tr>
              </thead>
              <tbody>
                {modelList.map((model) => (
                  <tr key={model.id}>
                    <td>
                      <span className="mono">{model.alias ?? model.model ?? model.id}</span>
                      <div className="faint small">{model.id}</div>
                    </td>
                    <td>{model.provider ?? <Unknown />}</td>
                    <td>
                      <StatusBadge
                        value={model.status}
                        tone={modelTone(model.status)}
                        label={model.status ?? "Unknown"}
                        compact
                      />
                    </td>
                    <td className="num">{formatNumber(model.requests)}</td>
                    <td className="num">{formatNumber(model.tokensIn)}</td>
                    <td className="num">{formatNumber(model.tokensOut)}</td>
                    <td className="num">
                      {model.latencyMs === null ? <Unknown /> : `${formatNumber(model.latencyMs)} ms`}
                    </td>
                    <td className="num">{formatNumber(model.errors)}</td>
                    <td className="num">{formatCurrency(model.estimatedCostUsd)}</td>
                    <td>{model.cooldownUntil ? <TimeAgo value={model.cooldownUntil} /> : <span className="faint">None</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      <Panel
        title="Usage by alias"
        description="Estimated cost and token counts reported by the gateway."
        actions={
          <button
            type="button"
            className="button button--small button--ghost"
            aria-pressed={showUsage}
            onClick={() => setShowUsage((value) => !value)}
          >
            {showUsage ? "Hide table" : "Show table"}
          </button>
        }
      >
        {!showUsage ? (
          <p className="faint">Usage table hidden.</p>
        ) : usage.loading && !usageData ? (
          <LoadingPanel label="Loading usage" />
        ) : !usageData ? (
          <EmptyState title="No usage rows" description="The usage endpoint returned no data." />
        ) : usageData.rows.length === 0 ? (
          <EmptyState title="No usage rows" description="No per-alias usage was reported." />
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">Alias</th>
                  <th scope="col">Provider</th>
                  <th scope="col" className="num">Requests</th>
                  <th scope="col" className="num">Tokens in</th>
                  <th scope="col" className="num">Tokens out</th>
                  <th scope="col" className="num">Est. cost</th>
                  <th scope="col" className="num">Latency</th>
                  <th scope="col" className="num">Errors</th>
                </tr>
              </thead>
              <tbody>
                {usageData.rows.map((row, index) => (
                  <tr key={`${row.modelAlias ?? "row"}-${index}`}>
                    <td className="mono">{row.modelAlias ?? <Unknown />}</td>
                    <td>{row.provider ?? <Unknown />}</td>
                    <td className="num">{formatNumber(row.requests)}</td>
                    <td className="num">{formatNumber(row.tokensIn)}</td>
                    <td className="num">{formatNumber(row.tokensOut)}</td>
                    <td className="num">{formatCurrency(row.estimatedCostUsd)}</td>
                    <td className="num">
                      {row.latencyMs === null ? <Unknown /> : `${formatNumber(row.latencyMs)} ms`}
                    </td>
                    <td className="num">{formatNumber(row.errors)}</td>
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
