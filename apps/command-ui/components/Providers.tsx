"use client";

import type { ReactNode } from "react";

import { BridgeProvider } from "@/lib/bridge";
import { TimezoneProvider } from "@/lib/timezone";

export function Providers({ children }: { children: ReactNode }) {
  return (
    <TimezoneProvider>
      <BridgeProvider>{children}</BridgeProvider>
    </TimezoneProvider>
  );
}
