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

  test("shows a clear configuration error instead of fake status", async ({ page }) => {
    await page.goto("/workers");

    await expect(page.getByText(/Could not load data/i)).toBeVisible();
    await expect(page.getByText(/BRIDGE_NOT_CONFIGURED|SUPNUM_BRIDGE_URL/i)).toBeVisible();
  });
});
