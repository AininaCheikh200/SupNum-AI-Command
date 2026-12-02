import type { ReactNode } from "react";

import type { Tone } from "@/lib/status";

export function MetricCard({
  label,
  value,
  hint,
  tone = "neutral",
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  tone?: Tone;
}) {
  return (
    <div className={`metric metric--${tone}`}>
      <span className="metric__label">{label}</span>
      <span className="metric__value">{value}</span>
      {hint ? <span className="metric__hint">{hint}</span> : null}
    </div>
  );
}

export function ResourceMeter({
  label,
  percent,
  detail,
}: {
  label: string;
  percent: number | null;
  detail?: ReactNode;
}) {
  const safe = percent === null ? null : Math.max(0, Math.min(100, percent));
  return (
    <div className="meter">
      <div className="meter__head">
        <span className="meter__label">{label}</span>
        <span className="meter__value">{safe === null ? "Unknown" : `${Math.round(safe)}%`}</span>
      </div>
      <div className="meter__track" aria-hidden="true">
        <div
          className="meter__fill"
          data-tone={safe === null ? "unknown" : safe >= 90 ? "danger" : safe >= 70 ? "warning" : "normal"}
          style={{ width: safe === null ? "0%" : `${safe}%` }}
        />
      </div>
      {detail ? <div className="meter__detail">{detail}</div> : null}
    </div>
  );
}

export function ProgressBar({
  percent,
  label,
}: {
  percent: number | null;
  label?: string;
}) {
  const safe = percent === null ? null : Math.max(0, Math.min(100, percent));
  return (
    <div
      className="progress"
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={safe ?? undefined}
      aria-label={label ?? "Progress"}
    >
      <div
        className="progress__fill"
        style={{ width: safe === null ? "0%" : `${safe}%` }}
        data-unknown={safe === null ? "true" : "false"}
      />
    </div>
  );
}

export function KeyValue({
  items,
  columns = 2,
}: {
  items: Array<{ label: string; value: ReactNode }>;
  columns?: number;
}) {
  return (
    <dl className="key-value" style={{ ["--kv-columns" as string]: String(columns) }}>
      {items.map((item) => (
        <div className="key-value__row" key={item.label}>
          <dt>{item.label}</dt>
          <dd>{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}
