import Link from "next/link";

import type { SystemSummary } from "@/lib/api/types";
import { formatNumber } from "@/lib/format";
import { Unknown } from "@/components/StateViews";

/**
 * The command hero: the first thing a judge sees. It states the mission, shows
 * the three numbers that matter live, and gives one obvious next action.
 */
export function CommandHero({ data }: { data: SystemSummary | null }) {
  const online = data?.workers.online;
  const active = data?.tasks.active;
  const approvals = data?.tasks.pendingApproval;
  const executionReady = data?.workers.executionReady;
  const objective = data?.project.objective ?? data?.project.name;

  return (
    <section className="command-hero" aria-label="Mission control">
      <div className="command-hero__glow" aria-hidden="true" />
      <div className="command-hero__grid" aria-hidden="true" />

      <div className="command-hero__content">
        <p className="command-hero__eyebrow">
          <span className="pulse-dot" aria-hidden="true" />
          Nuit de l&apos;Info 2026 · live command plane
        </p>
        <h1 className="command-hero__title">
          Mission control<span className="command-hero__cursor">_</span>
        </h1>
        <p className="command-hero__objective">
          {objective ? objective : <Unknown label="No objective submitted yet" />}
        </p>

        <div className="command-hero__actions">
          <Link className="button button--primary" href="/operations">
            Open live operations
          </Link>
          <Link className="button" href="/workers">
            Worker fleet
          </Link>
          <Link className="button button--ghost" href="/approvals">
            Approvals{approvals ? ` · ${formatNumber(approvals)}` : ""}
          </Link>
        </div>
      </div>

      <div className="command-hero__stats" aria-label="Live status">
        <div className="hero-stat">
          <span className="hero-stat__value">{formatNumber(online)}</span>
          <span className="hero-stat__label">workers online</span>
          <span className="hero-stat__hint">
            {formatNumber(executionReady)} execution-ready
          </span>
        </div>
        <div className="hero-stat">
          <span className="hero-stat__value">{formatNumber(active)}</span>
          <span className="hero-stat__label">active tasks</span>
          <span className="hero-stat__hint">
            {formatNumber(data?.tasks.completed)} completed
          </span>
        </div>
        <div className="hero-stat">
          <span className="hero-stat__value">{formatNumber(approvals)}</span>
          <span className="hero-stat__label">awaiting approval</span>
          <span className="hero-stat__hint">
            {formatNumber(data?.tasks.blocked)} blocked
          </span>
        </div>
      </div>
    </section>
  );
}
