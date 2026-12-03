"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { bridgeUrl } from "./api/client";
import type { ConnectionState } from "./api/types";

interface BridgeContextValue {
  connection: ConnectionState;
  bridgeConfigured: boolean | null;
  lastContactAt: number | null;
  detail: string | null;
  revision: number;
  refresh: () => void;
}

const BridgeContext = createContext<BridgeContextValue | null>(null);

interface HealthPayload {
  status?: string;
  bridge_configured?: boolean;
  environment?: string | null;
}

async function readHealth(signal: AbortSignal): Promise<HealthPayload> {
  const response = await fetch("/api/health", { cache: "no-store", signal });
  if (!response.ok) throw new Error(`UI health check failed (${response.status})`);
  return (await response.json()) as HealthPayload;
}

export function BridgeProvider({ children }: { children: ReactNode }) {
  const [connection, setConnection] = useState<ConnectionState>("connecting");
  const [bridgeConfigured, setBridgeConfigured] = useState<boolean | null>(null);
  const [lastContactAt, setLastContactAt] = useState<number | null>(null);
  const [detail, setDetail] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);
  const pollTimer = useRef<ReturnType<typeof setInterval> | null>(null);

  const probe = useCallback(async (signal: AbortSignal) => {
    let configured: boolean | null = null;
    try {
      const health = await readHealth(signal);
      configured = health.bridge_configured ?? null;
      if (signal.aborted) return;
      setBridgeConfigured(configured);
    } catch {
      if (signal.aborted) return;
      setConnection("offline");
      setDetail("The command UI server is unreachable from this browser.");
      return;
    }

    if (configured === false) {
      setConnection("offline");
      setDetail("SUPNUM_BRIDGE_URL is not configured on the UI server.");
      return;
    }

    try {
      const response = await fetch(bridgeUrl("/health"), {
        cache: "no-store",
        signal,
        headers: { Accept: "application/json" },
      });
      if (signal.aborted) return;
      if (response.ok) {
        setConnection((current) => (current === "live" ? "live" : "polling"));
        setLastContactAt(Date.now());
        setDetail(null);
      } else {
        setConnection("offline");
        setDetail(`The bridge health check returned ${response.status}.`);
      }
    } catch {
      if (signal.aborted) return;
      setConnection("offline");
      setDetail("The bridge is unreachable from the UI server.");
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void probe(controller.signal);
    pollTimer.current = setInterval(() => {
      if (document.hidden) return;
      void probe(controller.signal);
    }, 15_000);
    const onVisible = () => {
      if (!document.hidden) void probe(controller.signal);
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      controller.abort();
      if (pollTimer.current) clearInterval(pollTimer.current);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [probe]);

  useEffect(() => {
    if (bridgeConfigured === false) return;
    // The bridge exposes a JSON event list, not an SSE stream. Poll it so the
    // dashboard still refreshes on new events without a failing EventSource.
    let closed = false;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let lastEventId: string | null = null;

    const schedule = () => {
      if (!closed) timer = setTimeout(pollEvents, 10_000);
    };

    const pollEvents = async () => {
      if (closed) return;
      if (document.hidden) {
        schedule();
        return;
      }
      try {
        const response = await fetch(bridgeUrl("/v1/system/events?limit=1"), {
          cache: "no-store",
          headers: { Accept: "application/json" },
        });
        if (!response.ok) throw new Error(`events ${response.status}`);
        const data = (await response.json()) as { events?: Array<{ id?: string }> };
        const latestId = data.events?.[0]?.id ?? null;
        if (lastEventId === null) lastEventId = latestId;
        else if (latestId !== lastEventId) {
          lastEventId = latestId;
          setRevision((value) => value + 1);
        }
        setConnection("live");
        setLastContactAt(Date.now());
        setDetail(null);
      } catch {
        if (!closed) {
          setConnection((current) => (current === "offline" ? "offline" : "polling"));
        }
      } finally {
        schedule();
      }
    };

    void pollEvents();
    return () => {
      closed = true;
      if (timer) clearTimeout(timer);
    };
  }, [bridgeConfigured]);

  const refresh = useCallback(() => {
    setRevision((value) => value + 1);
  }, []);

  const value = useMemo(
    () => ({ connection, bridgeConfigured, lastContactAt, detail, revision, refresh }),
    [connection, bridgeConfigured, lastContactAt, detail, revision, refresh],
  );

  return <BridgeContext.Provider value={value}>{children}</BridgeContext.Provider>;
}

export function useBridge(): BridgeContextValue {
  const context = useContext(BridgeContext);
  if (!context) throw new Error("useBridge must be used inside BridgeProvider");
  return context;
}
