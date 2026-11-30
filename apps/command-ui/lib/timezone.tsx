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

import {
  DEFAULT_TIME_ZONE,
  localZone,
  timezoneOptions,
} from "./timezones";

const STORAGE_KEY = "supnum.timezone";

interface TimezoneContextValue {
  timeZone: string;
  setTimeZone: (value: string) => void;
  options: string[];
}

const TimezoneContext = createContext<TimezoneContextValue | null>(null);

function readStoredZone(): string | null {
  try {
    return window.localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

function persistZone(value: string): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, value);
  } catch {
    // Local storage may be unavailable (private mode); the in-memory value still applies.
  }
}

export function TimezoneProvider({ children }: { children: ReactNode }) {
  const [timeZone, setTimeZoneState] = useState(DEFAULT_TIME_ZONE);
  const [detected, setDetected] = useState<string | null>(null);
  const options = useMemo(() => timezoneOptions(detected), [detected]);

  useEffect(() => {
    const detectedZone = localZone();
    const allowed = timezoneOptions(detectedZone);
    const stored = readStoredZone();

    // A stale or hand-edited localStorage value must not leave every date
    // rendering as "Unknown" forever. Resolve it against the *same* options
    // the selector offers, then write the correction back.
    const resolved =
      stored && allowed.includes(stored)
        ? stored
        : allowed.includes(detectedZone)
          ? detectedZone
          : DEFAULT_TIME_ZONE;

    setDetected(detectedZone);
    setTimeZoneState(resolved);
    if (stored !== null && stored !== resolved) persistZone(resolved);
  }, []);

  const setTimeZone = useCallback(
    (value: string) => {
      if (!timezoneOptions(detected).includes(value)) return;
      setTimeZoneState(value);
      persistZone(value);
    },
    [detected],
  );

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
