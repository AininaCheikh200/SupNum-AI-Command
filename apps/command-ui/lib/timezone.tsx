"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

const STORAGE_KEY = "supnum.timezone";

interface TimezoneContextValue {
  timeZone: string;
  setTimeZone: (value: string) => void;
  options: string[];
}

const TimezoneContext = createContext<TimezoneContextValue | null>(null);

const FALLBACK_ZONES = [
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
];

function localZone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  } catch {
    return "UTC";
  }
}

export function TimezoneProvider({ children }: { children: ReactNode }) {
  const [timeZone, setTimeZoneState] = useState("UTC");
  const [detected, setDetected] = useState<string | null>(null);

  useEffect(() => {
    const zone = localZone();
    setDetected(zone);
    let stored: string | null = null;
    try {
      stored = window.localStorage.getItem(STORAGE_KEY);
    } catch {
      stored = null;
    }
    setTimeZoneState(stored || zone);
  }, []);

  const setTimeZone = useCallback((value: string) => {
    setTimeZoneState(value);
    try {
      window.localStorage.setItem(STORAGE_KEY, value);
    } catch {
      // Local storage may be unavailable (private mode); the in-memory value still applies.
    }
  }, []);

  const options = useMemo(() => {
    const zones = new Set<string>(FALLBACK_ZONES);
    if (detected) zones.add(detected);
    if (timeZone) zones.add(timeZone);
    return Array.from(zones).sort((a, b) => a.localeCompare(b));
  }, [detected, timeZone]);

  const value = useMemo(
    () => ({ timeZone, setTimeZone, options }),
    [timeZone, setTimeZone, options],
  );

  return <TimezoneContext.Provider value={value}>{children}</TimezoneContext.Provider>;
}

export function useTimezone(): TimezoneContextValue {
  const context = useContext(TimezoneContext);
  if (!context) throw new Error("useTimezone must be used inside TimezoneProvider");
  return context;
}
