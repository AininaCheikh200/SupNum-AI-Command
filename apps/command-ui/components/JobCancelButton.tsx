"use client";

import { useState } from "react";

import { ConfirmDialog } from "@/components/ConfirmDialog";
import { InlineAlert } from "@/components/StateViews";
import { errorMessage, postAction } from "@/lib/api/client";
import { requireAccepted } from "@/lib/api/actions";
import { endpoints } from "@/lib/api/endpoints";
import { useBridge } from "@/lib/bridge";

export function JobCancelButton({
  jobId,
  label = "Cancel job",
  compact = true,
}: {
  jobId: string;
  label?: string;
  compact?: boolean;
}) {
  const { refresh } = useBridge();
  const [open, setOpen] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  return (
    <>
      <button
        type="button"
        className={`button button--danger${compact ? " button--small" : ""}`}
        onClick={() => {
          setError(null);
          setResult(null);
          setOpen(true);
        }}
      >
        {label}
      </button>
      {result ? <InlineAlert tone="success">{result}</InlineAlert> : null}
      {error ? <InlineAlert tone="danger">{error}</InlineAlert> : null}
      <ConfirmDialog
        open={open}
        title={`Cancel job ${jobId}?`}
        tone="danger"
        confirmLabel="Cancel job"
        noteLabel="Reason"
        noteRequired
        description={
          <p>
            The bridge will ask the worker to stop this job. Cancellation is not a rollback;
            completed work remains on the worker and in evidence until retention cleanup.
          </p>
        }
        onConfirm={async (note) => {
          try {
            const response = await postAction(endpoints.cancelJob(jobId), { reason: note });
            requireAccepted(response);
            setResult(
              typeof response.message === "string" && response.message.trim()
                ? response.message
                : "Cancellation accepted by the bridge.",
            );
            refresh();
          } catch (caught) {
            setError(errorMessage(caught));
            throw caught;
          }
        }}
        onClose={() => setOpen(false)}
      />
    </>
  );
}
