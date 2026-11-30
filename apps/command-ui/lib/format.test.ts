import { describe, expect, it } from "vitest";

import {
  formatBytes,
  formatCurrency,
  formatDuration,
  formatMb,
  formatNumber,
  formatPercent,
  formatRelative,
  formatTimestamp,
  titleCaseStatus,
  truncate,
} from "@/lib/format";

describe("numeric formatting", () => {
  it("never renders NaN or Infinity as a value", () => {
    expect(formatNumber(Number.NaN)).toBe("Unknown");
    expect(formatNumber(Number.POSITIVE_INFINITY)).toBe("Unknown");
    expect(formatCurrency(undefined)).toBe("Unknown");
    expect(formatPercent(null)).toBe("Unknown");
    expect(formatMb(Number.NaN)).toBe("Unknown");
    expect(formatBytes(null)).toBe("Unknown");
    expect(formatDuration(-1)).toBe("Unknown");
  });

  it("formats known values", () => {
    expect(formatNumber(1234)).toBe("1,234");
    expect(formatCurrency(12.5)).toBe("$12.50");
    expect(formatPercent(42)).toBe("42%");
    expect(formatMb(2048)).toBe("2 GB");
    expect(formatMb(512)).toBe("512 MB");
    expect(formatBytes(1536)).toBe("1.5 KB");
    expect(formatDuration(3661)).toBe("1h 1m");
  });
});

describe("time formatting", () => {
  it("uses the requested timezone", () => {
    expect(formatTimestamp("2026-11-30T12:00:00Z", "UTC")).toContain("30 Nov 2026");
    expect(formatTimestamp("not-a-date", "UTC")).toBe("Unknown");
  });

  it("formats relative deltas", () => {
    const now = Date.parse("2026-11-30T12:00:00Z");
    expect(formatRelative("2026-11-30T12:00:30Z", now)).toBe("in 30s");
    expect(formatRelative("2026-11-30T11:59:30Z", now)).toBe("30s ago");
    expect(formatRelative("2026-11-30T11:00:00Z", now)).toBe("1h ago");
    expect(formatRelative(null, now)).toBe("Unknown");
  });
});

describe("text helpers", () => {
  it("title-cases status keys", () => {
    expect(titleCaseStatus("PENDING_APPROVAL")).toBe("Pending Approval");
    expect(titleCaseStatus(null)).toBe("Unknown");
  });

  it("truncates without inventing output", () => {
    expect(truncate("abcdef", 4)).toBe("abc…");
    expect(truncate("abc", 4)).toBe("abc");
    expect(truncate(null)).toBe("Unknown");
  });
});
