import { describe, expect, it } from "vitest";

import { requireAccepted } from "@/lib/api/actions";
import { ApiError } from "@/lib/api/client";

describe("requireAccepted", () => {
  it("allows accepted or neutral responses", () => {
    expect(() => requireAccepted(undefined)).not.toThrow();
    expect(() => requireAccepted({ accepted: true })).not.toThrow();
    expect(() => requireAccepted({ ok: true })).not.toThrow();
  });

  it("rejects an explicit negative even on HTTP 200", () => {
    expect(() => requireAccepted({ accepted: false })).toThrow(ApiError);
    expect(() => requireAccepted({ ok: false, message: "not allowed" })).toThrow("not allowed");
  });
});
