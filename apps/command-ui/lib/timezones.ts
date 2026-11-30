/**
 * Shared timezone definitions used by both the React provider and the pure
 * formatting helpers. Keeping the allowlist in one place means a persisted
 * value can never be accepted by one side and rejected by the other.
 */

export const DEFAULT_TIME_ZONE = "UTC";

export const FALLBACK_ZONES = [
  "UTC",
  "Africa/Cairo",
  "Africa/Nairobi",
  "America/Chicago",
  "America/Los_Angeles",
  "America/New_York",
  "Asia/Dubai",
  "Asia/Kolkata",
  "Asia/Riyadh",
  "Asia/Singapore",
  "Australia/Sydney",
  "Europe/Berlin",
  "Europe/London",
  "Europe/Paris",
] as const;

export function isValidTimeZone(value: string | null | undefined): value is string {
  if (!value || value.trim() === "") return false;
  try {
    // Intl throws RangeError for unknown zones. Formatting a date is the most
    // widely supported validation (Intl.supportedValuesOf is not universal).
    new Intl.DateTimeFormat("en-GB", { timeZone: value }).format(new Date(0));
    return true;
  } catch {
    return false;
  }
}

export function localZone(): string {
  try {
    const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
    return isValidTimeZone(zone) ? zone : DEFAULT_TIME_ZONE;
  } catch {
    return DEFAULT_TIME_ZONE;
  }
}

/** The exact set of zones offered in the UI selector. */
export function timezoneOptions(detected?: string | null): string[] {
  const zones = new Set<string>(FALLBACK_ZONES);
  if (detected && isValidTimeZone(detected)) zones.add(detected);
  return Array.from(zones).sort((a, b) => a.localeCompare(b));
}
