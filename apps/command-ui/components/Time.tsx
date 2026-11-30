"use client";

import { useNow } from "@/lib/useNow";
import { formatRelative, formatTimestamp } from "@/lib/format";
import { useTimezone } from "@/lib/timezone";

export function TimeAgo({
  value,
  fallback = "Unknown",
}: {
  value: string | null | undefined;
  fallback?: string;
}) {
  const { timeZone } = useTimezone();
  const now = useNow(15_000);
  if (!value) return <span className="unknown">{fallback}</span>;
  const absolute = formatTimestamp(value, timeZone);
  return (
    <time dateTime={value} title={absolute}>
      {now === null ? absolute : formatRelative(value, now)}
    </time>
  );
}

export function Timestamp({ value }: { value: string | null | undefined }) {
  const { timeZone } = useTimezone();
  return <span title={timeZone}>{formatTimestamp(value, timeZone)}</span>;
}
