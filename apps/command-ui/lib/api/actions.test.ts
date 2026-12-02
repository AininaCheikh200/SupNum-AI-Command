import { describe, expect, it } from "vitest";

import { requireAccepted } from "@/lib/api/actions";
import { ApiError } from "@/lib/api/client";

describe("requireAccepted", () => {
  it("rejects null, undefined, and non-object responses", () => {
    expect(() => requireAccepted(null)).toThrow(ApiError);
    expect(() => requireAccepted(undefined)).toThrow(ApiError);
    // @ts-expect-error testing runtime behavior with invalid types
    expect(() => requireAccepted("not an object")).toThrow(ApiError);
    // @ts-expect-error testing runtime behavior with invalid types
    expect(() => requireAccepted([])).toThrow(ApiError);
    expect(() => requireAccepted({})).toThrow(ApiError); // empty object is not an ack
  });

  it("allows accepted or neutral responses", () => {
    expect(() => requireAccepted({ accepted: true })).not.toThrow();
    expect(() => requireAccepted({ ok: true })).not.toThrow();
    expect(() => requireAccepted({ acknowledged: true })).not.toThrow();
    expect(() => requireAccepted({ status: "accepted" })).not.toThrow();
    expect(() => requireAccepted({ status: "queued" })).not.toThrow();
    expect(() => requireAccepted({ status: "success" })).not.toThrow();
  });

  it("rejects an explicit negative even on HTTP 200", () => {
    expect(() => requireAccepted({ accepted: false })).toThrow(ApiError);
    expect(() => requireAccepted({ ok: false, message: "not allowed" })).toThrow("not allowed");
    expect(() => requireAccepted({ acknowledged: false })).toThrow(ApiError);
    expect(() => requireAccepted({ status: "rejected" })).toThrow(ApiError);
    expect(() => requireAccepted({ status: "failed" })).toThrow(ApiError);
  });
});
