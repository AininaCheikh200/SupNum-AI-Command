"use client";

import { useState } from "react";

import { ConfirmDialog } from "@/components/ConfirmDialog";
import { InlineAlert } from "@/components/StateViews";
import { errorMessage, postAction } from "@/lib/api/client";
import { requireAccepted } from "@/lib/api/actions";
import { endpoints } from "@/lib/api/endpoints";
import { useBridge } from "@/lib/bridge";

export function EmergencyStop({ full = false }: { full?: boolean }) {
  const { refresh } = useBridge();
  const [open, setOpen] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const stop = async (note: string) => {
    setError(null);
    setResult(null);
    const response = await postAction(endpoints.emergencyStop, {
      reason: note || "Emergency stop requested from SUPNUM Command",
    });
    requireAccepted(response);
    const message =
      typeof response.message === "string" && response.message.trim()
        ? response.message
        : "Emergency stop accepted by the bridge.";
    setResult(message);
    refresh();
  };

  return (
    <div className="emergency">
      <button
        type="button"
        className={`button button--danger${full ? " button--block" : " button--small"}`}
        onClick={() => {
          setError(null);
          setResult(null);
          setOpen(true);
        }}
      >
        Emergency stop
      </button>
      {full ? (
        <p className="muted">
          Stops agent dispatch and running work at the control plane. Use only for a real
          incident; every stop is audited.
        </p>
      ) : null}
      {result ? <InlineAlert tone="success">{result}</InlineAlert> : null}
      {error ? <InlineAlert tone="danger">{error}</InlineAlert> : null}
      <ConfirmDialog
        open={open}
        title="Stop all agent activity?"
        tone="danger"
        confirmLabel="Stop everything"
        requireText="STOP"
        noteLabel="Incident reason"
        noteRequired
        notePlaceholder="What is happening, and who authorized this stop?"
        description={
          <p>
            This asks the bridge to pause dispatch and cancel active work. It cannot undo
            completed work. If the bridge does not support this action, the request fails and
            nothing is changed.
          </p>
        }
        onConfirm={async (note) => {
          try {
            await stop(note);
          } catch (caught) {
            setError(errorMessage(caught));
            throw caught;
          }
        }}
        onClose={() => setOpen(false)}
      />
    </div>
  );
}
