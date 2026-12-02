import { DEFAULT_TIME_ZONE, isValidTimeZone } from "./timezones";

const UNKNOWN = "Unknown";

/** Never let an invalid persisted zone turn every date into "Unknown". */
function resolveTimeZone(timeZone: string): string {
  return isValidTimeZone(timeZone) ? timeZone : DEFAULT_TIME_ZONE;
}

export function formatNumber(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return UNKNOWN;
  return new Intl.NumberFormat("en-US", {
    maximumFractionDigits: digits,
    minimumFractionDigits: 0,
  }).format(value);
}

export function formatCurrency(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return UNKNOWN;
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: value < 1 ? 4 : 2,
  }).format(value);
}

export function formatPercent(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return UNKNOWN;
  return `${formatNumber(value, digits)}%`;
}

export function formatMb(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return UNKNOWN;
  if (value >= 1024) return `${formatNumber(value / 1024, 1)} GB`;
  return `${formatNumber(value)} MB`;
}

export function formatBytes(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return UNKNOWN;
  if (value >= 1024 * 1024) return `${formatNumber(value / (1024 * 1024), 1)} MB`;
  if (value >= 1024) return `${formatNumber(value / 1024, 1)} KB`;
  return `${formatNumber(value)} B`;
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds) || seconds < 0) {
    return UNKNOWN;
  }
  const total = Math.floor(seconds);
  const days = Math.floor(total / 86_400);
  const hours = Math.floor((total % 86_400) / 3_600);
  const minutes = Math.floor((total % 3_600) / 60);
  const secs = total % 60;
  if (days > 0) return `${days}d ${hours}h`;
  if (hours > 0) return `${hours}h ${minutes}m`;
  if (minutes > 0) return `${minutes}m ${secs}s`;
  return `${secs}s`;
}

export function formatTimestamp(value: string | null | undefined, timeZone: string): string {
  if (!value) return UNKNOWN;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return UNKNOWN;
  try {
    return new Intl.DateTimeFormat("en-GB", {
      timeZone: resolveTimeZone(timeZone),
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    }).format(date);
  } catch {
    return UNKNOWN;
  }
}

export function formatDate(value: string | null | undefined, timeZone: string): string {
  if (!value) return UNKNOWN;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return UNKNOWN;
  try {
    return new Intl.DateTimeFormat("en-GB", {
      timeZone: resolveTimeZone(timeZone),
      day: "2-digit",
      month: "short",
      year: "numeric",
    }).format(date);
  } catch {
    return UNKNOWN;
  }
}

export function formatRelative(
  value: string | null | undefined,
  nowMs = Date.now(),
): string {
  if (!value) return UNKNOWN;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return UNKNOWN;
  const deltaMs = date.getTime() - nowMs;
  const future = deltaMs > 0;
  const absolute = Math.abs(deltaMs) / 1000;
  // Boundaries are set at the half-unit mark: 59m30s rounds up to 1h and
  // 23h30s rounds up to 1d, so 3599s -> 1h and 86399s -> 1d.
  let amount: string;
  if (absolute < 5) amount = "moments";
  else if (absolute < 59.5) amount = `${Math.round(absolute)}s`;
  else if (absolute < 3_570) amount = `${Math.round(absolute / 60)}m`;
  else if (absolute < 84_600) amount = `${Math.round(absolute / 3_600)}h`;
  else amount = `${Math.round(absolute / 86_400)}d`;
  if (amount === "moments") return future ? "in moments" : "moments ago";
  return future ? `in ${amount}` : `${amount} ago`;
}

export function truncate(value: string | null | undefined, max = 120): string {
  if (!value) return UNKNOWN;
  if (value.length <= max) return value;
  return `${value.slice(0, Math.max(0, max - 1))}…`;
}

export function titleCaseStatus(value: string | null | undefined): string {
  if (!value) return UNKNOWN;
  return value
    .toLowerCase()
    .split(/[_\s-]+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export function formatUnknown(value: string | null | undefined): string {
  return value && value.trim() !== "" ? value : UNKNOWN;
}
