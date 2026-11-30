import type { Tone } from "@/lib/status";
import { titleCaseStatus } from "@/lib/format";

export function StatusBadge({
  value,
  tone = "neutral",
  label,
  compact = false,
}: {
  value: string | null | undefined;
  tone?: Tone;
  label?: string;
  compact?: boolean;
}) {
  const text = label ?? (value ? titleCaseStatus(value) : "Unknown");
  return (
    <span className={`badge badge--${tone}${compact ? " badge--compact" : ""}`}>{text}</span>
  );
}
