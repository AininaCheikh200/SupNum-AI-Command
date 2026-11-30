import { ApiError, type ActionResponse } from "./client";

/**
 * Treat an explicit negative in the bridge response as a failure even when the
 * HTTP status is 2xx. The UI must never report success for a rejected action.
 */
export function requireAccepted(response: ActionResponse | null | undefined): void {
  if (!response) return;
  if (response.accepted === false || response.ok === false) {
    const message =
      typeof response.message === "string" && response.message.trim()
        ? response.message
        : "The bridge rejected this action.";
    throw new ApiError(message, 0, "REJECTED");
  }
}
