"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { StatusBadge } from "@/components/StatusBadge";
import { useBridge } from "@/lib/bridge";
import { formatTimestamp } from "@/lib/format";
import { useTimezone } from "@/lib/timezone";
import type { ConnectionState } from "@/lib/api/types";
import type { Tone } from "@/lib/status";

import { EmergencyStop } from "./EmergencyStop";

const LINKS = [
  { href: "/", label: "Overview", hint: "Mission and health" },
  { href: "/operations", label: "Live operations", hint: "Jobs and board" },
  { href: "/tasks", label: "Tasks", hint: "Objectives and evidence" },
  { href: "/workers", label: "Workers", hint: "Fleet and runtimes" },
  { href: "/agents", label: "Teams & agents", hint: "Divisions and roles" },
  { href: "/approvals", label: "Approvals", hint: "Human decisions" },
  { href: "/models", label: "Models & usage", hint: "Providers and budget" },
  { href: "/hub", label: "Hub health", hint: "Control-plane host" },
];

const CONNECTION_TONE: Record<ConnectionState, Tone> = {
  connecting: "neutral",
  live: "success",
  polling: "warning",
  offline: "danger",
};

const CONNECTION_LABEL: Record<ConnectionState, string> = {
  connecting: "Connecting",
  live: "Live",
  polling: "Polling",
  offline: "Offline",
};

function isActive(pathname: string, href: string): boolean {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function AppNav() {
  const pathname = usePathname() ?? "/";
  const { connection, detail, bridgeConfigured, lastContactAt } = useBridge();
  const { timeZone, setTimeZone, options } = useTimezone();

  return (
    <aside className="sidebar">
      <div className="brand">
        <Link href="/" className="brand__mark" aria-label="SUPNUM Command home">
          <span className="brand__glyph" aria-hidden="true">
            SN
          </span>
          <span>
            <span className="brand__name">SUPNUM</span>
            <span className="brand__sub">AI COMMAND</span>
          </span>
        </Link>
      </div>

      <nav className="nav" aria-label="Primary">
        {LINKS.map((link) => {
          const active = isActive(pathname, link.href);
          return (
            <Link
              key={link.href}
              href={link.href}
              className={`nav__link${active ? " nav__link--active" : ""}`}
              aria-current={active ? "page" : undefined}
              title={link.hint}
            >
              <span>{link.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="sidebar__status">
        <div className="connection">
          <StatusBadge
            value={connection}
            tone={CONNECTION_TONE[connection]}
            label={CONNECTION_LABEL[connection]}
            compact
          />
          <span className="connection__note">
            {bridgeConfigured === false
              ? "Bridge URL not configured"
              : lastContactAt
                ? `Contact ${formatTimestamp(new Date(lastContactAt).toISOString(), timeZone)}`
                : "No contact yet"}
          </span>
        </div>
        {detail ? (
          <p className="sidebar__detail" role="status">
            {detail}
          </p>
        ) : null}
        <label className="field field--compact">
          <span className="field__label">Timezone</span>
          <select
            className="input"
            value={timeZone}
            onChange={(event) => setTimeZone(event.target.value)}
          >
            {options.map((zone) => (
              <option key={zone} value={zone}>
                {zone}
              </option>
            ))}
          </select>
        </label>
        <EmergencyStop />
      </div>

      <p className="sidebar__footer">
        Unknown values are shown as <span className="unknown">Unknown</span>. No
        simulated metrics.
      </p>
    </aside>
  );
}
