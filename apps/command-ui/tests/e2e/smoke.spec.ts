import { expect, test } from "@playwright/test";

test.describe("command UI shell", () => {
  test("renders the overview and navigation without a bridge", async ({ page }) => {
    await page.goto("/");

    await expect(page.getByRole("heading", { level: 1, name: "Command overview" })).toBeVisible();
    await expect(page.getByRole("navigation", { name: "Primary" })).toBeVisible();

    // The dashboard must never invent data when the bridge is missing.
    await expect(page.getByText(/No simulated metrics/i)).toBeVisible();
  });

  test("navigates across the main sections", async ({ page }) => {
    await page.goto("/");

    const nav = page.getByRole("navigation", { name: "Primary" });

    await nav.getByRole("link", { name: "Workers", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Worker fleet" })).toBeVisible();

    await nav.getByRole("link", { name: "Approvals", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Human approvals" })).toBeVisible();

    await nav.getByRole("link", { name: "Models & usage", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Models and usage" })).toBeVisible();

    await nav.getByRole("link", { name: "Hub health", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Hub and system health" })).toBeVisible();
  });

  test("shows a clear configuration error instead of fake status", async ({
    page,
  }) => {
    // This suite runs without a bridge. Emulate what the proxy does when
    // SUPNUM_BRIDGE_URL is unset (503 BRIDGE_NOT_CONFIGURED): the browser-level
    // response is deterministic, though compiling the route on first hit still
    // has to finish before the client fetch can resolve.
    await page.route("**/api/health", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          status: "ok",
          service: "supnum-command-ui",
          bridge_configured: false,
          environment: null,
        }),
      }),
    );
    await page.route("**/api/bridge/**", (route) =>
      route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({
          error: {
            code: "BRIDGE_NOT_CONFIGURED",
            message: "SUPNUM_BRIDGE_URL is not set. Configure it in the UI server environment and restart.",
          },
        }),
      }),
    );

    await page.goto("/workers");
    // Deferred chunks (route + catch-all proxy) must not leave a pending state
    // standing in for the terminal one.
    await page.waitForLoadState("networkidle");

    await expect(page.getByText(/Could not load data/i)).toBeVisible({
      timeout: 30_000,
    });
    await expect(
      page.getByText(/SUPNUM_BRIDGE_URL is not set/i),
    ).toBeVisible();
  });
});
