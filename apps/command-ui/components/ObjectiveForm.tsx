"use client";

import { useState } from "react";

import { InlineAlert } from "@/components/StateViews";
import { errorMessage, postAction } from "@/lib/api/client";
import { requireAccepted } from "@/lib/api/actions";
import { endpoints } from "@/lib/api/endpoints";
import { useBridge } from "@/lib/bridge";

const PRIORITIES = ["normal", "high", "urgent", "low"];

export function ObjectiveForm() {
  const { refresh } = useBridge();
  const [objective, setObjective] = useState("");
  const [context, setContext] = useState("");
  const [priority, setPriority] = useState("normal");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!objective.trim()) {
      setError("An objective is required.");
      return;
    }
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const response = await postAction(endpoints.objectives, {
        objective: objective.trim(),
        context: context.trim() || undefined,
        priority,
      });
      requireAccepted(response);
      setMessage(
        typeof response.message === "string" && response.message.trim()
          ? response.message
          : "Objective submitted to the control plane.",
      );
      setObjective("");
      setContext("");
      setPriority("normal");
      refresh();
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="stack" onSubmit={(event) => void submit(event)}>
      <label className="field">
        <span className="field__label">Objective</span>
        <textarea
          className="input input--textarea"
          rows={4}
          value={objective}
          onChange={(event) => setObjective(event.target.value)}
          placeholder="Build the authentication and account-management module. Follow the approved design system, add tests, document the API and report blockers."
          maxLength={20_000}
          required
          disabled={busy}
        />
        <span className="field__hint">
          The executive coordinator decomposes objectives into atomic tasks. Human approval
          still applies to merges, releases and destructive work.
        </span>
      </label>
      <label className="field">
        <span className="field__label">Context (optional)</span>
        <textarea
          className="input input--textarea"
          rows={2}
          value={context}
          onChange={(event) => setContext(event.target.value)}
          placeholder="Constraints, links to designs, existing decisions, acceptance criteria."
          maxLength={100_000}
          disabled={busy}
        />
      </label>
      <div className="row">
        <label className="field field--inline">
          <span className="field__label">Priority</span>
          <select
            className="input"
            value={priority}
            onChange={(event) => setPriority(event.target.value)}
            disabled={busy}
          >
            {PRIORITIES.map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
        <button type="submit" className="button button--primary" disabled={busy}>
          {busy ? "Submitting…" : "Submit objective"}
        </button>
      </div>
      {message ? <InlineAlert tone="success">{message}</InlineAlert> : null}
      {error ? <InlineAlert tone="danger">{error}</InlineAlert> : null}
    </form>
  );
}
