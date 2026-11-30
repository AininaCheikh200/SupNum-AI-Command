"use client";

import { useSyncExternalStore } from "react";

/**
 * One clock for the whole application. Every relative timestamp reads the
 * same `now` value, so two components can never disagree about whether an
 * event happened "1m ago" or "2m ago".
 *
 * The interval parameter is kept for call-site compatibility; the shared
 * clock ticks once a second regardless of how many subscribers are mounted.
 */
const TICK_MS = 1_000;

const listeners = new Set<() => void>();
let current: number | null = null;
let timer: ReturnType<typeof setInterval> | null = null;

function tick(): void {
  current = Date.now();
  for (const listener of listeners) listener();
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  if (listeners.size === 1) {
    current = Date.now();
    timer = setInterval(tick, TICK_MS);
  }
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0 && timer !== null) {
      clearInterval(timer);
      timer = null;
    }
  };
}

function getSnapshot(): number | null {
  return current;
}

function getServerSnapshot(): null {
  return null;
}

/** Test helper: reset the shared clock between isolated test cases. */
export function resetSharedClock(): void {
  for (const listener of listeners) listener();
  if (timer !== null) clearInterval(timer);
  timer = null;
  current = null;
  listeners.clear();
}

export function useNow(_intervalMs = 15_000): number | null {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}
