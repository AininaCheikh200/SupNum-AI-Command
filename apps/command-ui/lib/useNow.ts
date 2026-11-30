"use client";

import { useEffect, useState } from "react";

/**
 * Current time in milliseconds, or `null` before the component has mounted.
 *
 * Returning `null` during server rendering keeps formatted relative times
 * deterministic: the server and the first client render both show an absolute
 * timestamp, then the clock starts after hydration.
 */
export function useNow(intervalMs = 15_000): number | null {
  const [now, setNow] = useState<number | null>(null);

  useEffect(() => {
    setNow(Date.now());
    const timer = setInterval(() => setNow(Date.now()), intervalMs);
    return () => clearInterval(timer);
  }, [intervalMs]);

  return now;
}
