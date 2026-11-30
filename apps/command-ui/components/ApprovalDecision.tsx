"use client";

import { useState } from "react";

import { ConfirmDialog } from "@/components/ConfirmDialog";
import { InlineAlert } from "@/components/StateViews";
import { requireAccepted } from "@/lib/api/actions";
import { errorMessage, postAction } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import { useBridge } from "@/lib/bridge";

type Decision = "approve" | "reject" | null;

export function ApprovalDecision({
  approvalId,
  disabled = false,
}: {
  approvalId: string;
  disabled?: boolean;
}) {
  const { refresh } = useBridge();
  const [decision, setDecision] = useState<Decision>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const submit = async (note: string) => {
    if (!decision) return;
    setError(null);
    setMessage(null);
    try {
      const response = await postAction(endpoints.approvalDecision(approvalId), {
        decision,
        note,
      });
      requireAccepted(response);
      setMessage(
        typeof response.message === "string" && response.message.trim()
          ? response.message
          : `Decision recorded: ${decision}.`,
      );
      refresh();
    } catch (caught) {
      setError(errorMessage(caught));
      throw caught;
    }
  };

  return (
    <div className="stack stack--tight">
      <div className="row">
        <button
          type="button"
          className="button button--primary button--small"
          disabled={disabled}
          onClick={() => {
            setMessage(null);
            setError(null);
            setDecision("approve");
          }}
        >
          Approve
        </button>
        <button
          type="button"
          className="button button--danger button--small"
          disabled={disabled}
          onClick={() => {
            setMessage(null);
            setError(null);
            setDecision("reject");
          }}
        >
          Reject
        </button>
      </div>
      {message ? <InlineAlert tone="success">{message}</InlineAlert> : null}
      {error ? <InlineAlert tone="danger">{error}</InlineAlert> : null}

      <ConfirmDialog
        open={decision !== null}
        title={decision === "approve" ? "Approve this request?" : "Reject this request?"}
        tone={decision === "approve" ? "primary" : "danger"}
        confirmLabel={decision === "approve" ? "Approve" : "Reject"}
        noteLabel="Decision note"
        noteRequired
        description={
          decision === "approve" ? (
            <p>
              Approving lets the control plane proceed with the requested action. Your identity
              and note are recorded in the audit trail.
            </p>
          ) : (
            <p>
              Rejecting stops the requested action. The requester receives the rejection and
              your note.
            </p>
          )
        }
        onConfirm={submit}
        onClose={() => setDecision(null)}
      />
    </div>
  );
}
