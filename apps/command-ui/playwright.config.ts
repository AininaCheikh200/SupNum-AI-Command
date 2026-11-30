import { defineConfig } from "@playwright/test";

const PORT = 3100;

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: "list",
  timeout: 45_000,
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: "retain-on-failure",
  },
  webServer: {
    // Serve the production build (`next build` + `next start`) rather than `next dev`:
    // the smoke suite asserts post-hydration UI states, and dev mode did not
    // reliably commit client state updates when driven headless here.
    command: `npm run build && npm run start -- -p ${PORT}`,
    url: `http://127.0.0.1:${PORT}/api/health`,
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
    env: {
      // The smoke test intentionally runs without a bridge so it can verify
      // honest "not configured" states instead of live data.
      SUPNUM_BRIDGE_URL: "",
      SUPNUM_BRIDGE_TOKEN: "",
    },
  },
});
