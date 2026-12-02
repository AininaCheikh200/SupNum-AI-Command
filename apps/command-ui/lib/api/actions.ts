import { ApiError, type ActionResponse } from "./client";

/**
 * Bridge actions use a positive acknowledgement envelope: `accepted: true`,
 * `ok: true`, `acknowledged: true`, or a documented success `status`.
 * A 2xx response with an empty body, HTML, or an unrecognised shape is *not*
 * an acknowledgement — reporting success there would be a false claim that
 * the control plane changed state.
 */
const SUCCESS_STATUSES = new Set([
  "accepted",
  "acknowledged",
  "ok",
  "success",
  "succeeded",
  "queued",
  "scheduled",
]);

const FAILURE_STATUSES = new Set([
  "rejected",
  "denied",
  "failed",
  "error",
  "cancelled",
  "canceled",
]);

function acknowledgementError(response: ActionResponse): ApiError {
  const message =
    typeof response.message === "string" && response.message.trim()
      ? response.message
      : "The bridge did not acknowledge this action. Nothing was changed.";
  return new ApiError(message, 0, "NO_ACKNOWLEDGEMENT");
}

export function requireAccepted(response: ActionResponse | null | undefined): void {
  if (!response || typeof response !== "object" || Array.isArray(response)) {
    throw new ApiError(
      "The bridge did not acknowledge this action. Nothing was changed.",
      0,
      "NO_ACKNOWLEDGEMENT",
    );
  }

  const status =
    typeof response.status === "string" ? response.status.trim().toLowerCase() : null;

  if (
    response.accepted === false ||
    response.ok === false ||
    response.acknowledged === false ||
    (status !== null && FAILURE_STATUSES.has(status))
  ) {
    const message =
      typeof response.message === "string" && response.message.trim()
        ? response.message
        : "The bridge rejected this action.";
    throw new ApiError(message, 0, "REJECTED");
  }

  const positive =
    response.accepted === true ||
    response.ok === true ||
    response.acknowledged === true ||
    (status !== null && SUCCESS_STATUSES.has(status));

  if (!positive) throw acknowledgementError(response);
}
