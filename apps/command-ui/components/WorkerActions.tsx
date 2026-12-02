"use client";

import { useState } from "react";

import { ConfirmDialog } from "@/components/ConfirmDialog";
import { InlineAlert } from "@/components/StateViews";
import { requireAccepted } from "@/lib/api/actions";
import { errorMessage, postAction } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import { useBridge } from "@/lib/bridge";

type Pending = "pause" | "resume" | "revoke" | null;

export function WorkerActions({
  workerId,
  paused,
}: {
  workerId: string;
  paused: boolean;
}) {
  const { refresh } = useBridge();
  const [pending, setPending] = useState<Pending>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const run = async (path: string, body: Record<string, unknown>, fallback: string) => {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const response = await postAction(path, body);
      requireAccepted(response);
      setMessage(
        typeof response.message === "string" && response.message.trim()
          ? response.message
          : fallback,
      );
      refresh();
    } catch (caught) {
      setError(errorMessage(caught));
      throw caught;
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="stack stack--tight">
      <div className="row">
        {paused ? (
          <button
            type="button"
            className="button button--primary"
            disabled={busy}
            onClick={() => {
              setPending(null);
              void run(
                endpoints.pauseWorker(workerId),
                { action: "resume" },
                "Resume request accepted by the bridge.",
              );
            }}
          >
            Resume worker
          </button>
        ) : (
          <button
            type="button"
            className="button button--warning"
            disabled={busy}
            onClick={() => setPending("pause")}
          >
            Pause worker
          </button>
        )}
        <button
          type="button"
          className="button button--danger"
          disabled={busy}
          onClick={() => setPending("revoke")}
        >
          Revoke worker
        </button>
      </div>
      {message ? <InlineAlert tone="success">{message}</InlineAlert> : null}
      {error ? <InlineAlert tone="danger">{error}</InlineAlert> : null}

      <ConfirmDialog
        open={pending === "pause"}
        title="Pause this worker?"
        tone="warning"
        confirmLabel="Pause worker"
        noteLabel="Reason"
        noteRequired
        description={
          <p>
            The worker finishes its current job and stops accepting new leases. Its credential
            remains valid until revoked.
          </p>
        }
        onConfirm={async (note) => {
          await run(
            endpoints.pauseWorker(workerId),
            { action: "pause", reason: note },
            "Pause request accepted by the bridge.",
          );
        }}
        onClose={() => setPending(null)}
      />

      <ConfirmDialog
        open={pending === "revoke"}
        title="Revoke this worker?"
        tone="danger"
        confirmLabel="Revoke credential"
        requireText="REVOKE"
        noteLabel="Reason"
        noteRequired
        description={
          <p>
            Revocation invalidates the worker credential immediately. The worker cannot
            re-enroll without a new enrollment token. This cannot be undone from the UI.
          </p>
        }
        onConfirm={async (note) => {
          await run(
            endpoints.revokeWorker(workerId),
            { reason: note },
            "Revocation accepted by the bridge.",
          );
        }}
        onClose={() => setPending(null)}
      />
    </div>
  );
}
