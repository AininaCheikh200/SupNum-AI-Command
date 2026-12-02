"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, apiGet } from "./api/client";
import { useBridge } from "./bridge";
import { useNow } from "./useNow";

export interface LiveResource<T> {
  data: T | null;
  error: ApiError | null;
  loading: boolean;
  refreshing: boolean;
  lastUpdated: number | null;
  isStale: boolean;
  refresh: () => void;
}

interface Options {
  intervalMs?: number;
  staleAfterMs?: number;
}

export function useLiveData<T>(
  path: string,
  parse: (raw: unknown) => T,
  options: Options = {},
): LiveResource<T> {
  const { intervalMs = 20_000, staleAfterMs = Math.max(60_000, intervalMs * 3) } = options;
  const { revision } = useBridge();
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<number | null>(null);
  const [nonce, setNonce] = useState(0);
  const parseRef = useRef(parse);
  const hasData = useRef(false);
  const now = useNow(10_000);

  parseRef.current = parse;

  useEffect(() => {
    const controller = new AbortController();
    let active = true;

    const load = async () => {
      if (active) {
        if (hasData.current) setRefreshing(true);
        else setLoading(true);
      }
      try {
        const next = await apiGet(path, parseRef.current, controller.signal);
        if (!active) return;
        hasData.current = true;
        setData(next);
        setError(null);
        setLastUpdated(Date.now());
      } catch (caught) {
        if (!active || controller.signal.aborted) return;
        setError(caught instanceof ApiError ? caught : new ApiError("Unexpected error"));
      } finally {
        if (active) {
          setLoading(false);
          setRefreshing(false);
        }
      }
    };

    void load();
    const timer = setInterval(() => {
      if (document.hidden) return;
      void load();
    }, intervalMs);
    const onVisible = () => {
      if (!document.hidden) void load();
    };
    document.addEventListener("visibilitychange", onVisible);

    return () => {
      active = false;
      controller.abort();
      clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [path, intervalMs, nonce, revision]);

  const refresh = useCallback(() => setNonce((value) => value + 1), []);

  const isStale =
    now !== null &&
    lastUpdated !== null &&
    now - lastUpdated > staleAfterMs &&
    (error !== null || data !== null);

  return { data, error, loading, refreshing, lastUpdated, isStale, refresh };
}
