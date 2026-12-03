/**
 * Visual finish gate.
 *
 * Renders the main routes at desktop (1440x900) and mobile (390x844), captures
 * screenshots, and fails on console errors or horizontal overflow. Run it after
 * `npm run build && npm run start` (or against `npm run dev`).
 *
 *   npm run visual:qa
 *   npm run visual:qa -- --base-url http://127.0.0.1:3000 --out artifacts/visual-qa
 */
import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import path from "node:path";

const args = process.argv.slice(2);
const argValue = (name, fallback) => {
  const index = args.indexOf(name);
  return index >= 0 && args[index + 1] ? args[index + 1] : fallback;
};

const BASE_URL = argValue("--base-url", "http://127.0.0.1:3000");
const OUT_DIR = argValue("--out", "artifacts/visual-qa");
const ROUTES = ["/", "/operations", "/tasks", "/workers", "/approvals", "/models", "/hub"];
const VIEWPORTS = [
  { name: "desktop", width: 1440, height: 900 },
  { name: "mobile", width: 390, height: 844 },
];

const slug = (route) => (route === "/" ? "home" : route.replace(/^\//, "").replace(/\//g, "-"));

async function main() {
  await mkdir(OUT_DIR, { recursive: true });
  const browser = await chromium.launch();
  const failures = [];

  for (const viewport of VIEWPORTS) {
    const context = await browser.newContext({
      viewport: { width: viewport.width, height: viewport.height },
      deviceScaleFactor: 1,
    });
    for (const route of ROUTES) {
      const page = await context.newPage();
      const consoleErrors = [];
      page.on("console", (message) => {
        if (message.type() === "error") consoleErrors.push(message.text().slice(0, 300));
      });
      page.on("pageerror", (error) => consoleErrors.push(`pageerror: ${error.message}`));

      try {
        // The dashboard keeps a live polling connection open, so
        // "networkidle" never settles. Wait for load, then let hydration finish.
        await page.goto(`${BASE_URL}${route}`, { waitUntil: "load", timeout: 20000 });
        await page.waitForTimeout(400);

        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
        );
        const textLength = (await page.locator("body").innerText()).trim().length;
        const file = path.join(OUT_DIR, `${slug(route)}-${viewport.name}.png`);
        await page.screenshot({ path: file, fullPage: true });

        if (overflow > 2) {
          failures.push(`${route} ${viewport.name}: horizontal overflow ${overflow}px`);
        }
        if (textLength < 40) {
          failures.push(`${route} ${viewport.name}: page looks empty (${textLength} chars)`);
        }
        if (consoleErrors.length) {
          failures.push(`${route} ${viewport.name}: console errors: ${consoleErrors.slice(0, 3).join(" | ")}`);
        }
        console.log(`ok   ${route} ${viewport.name} -> ${file}`);
      } catch (error) {
        failures.push(`${route} ${viewport.name}: ${error.message}`);
        console.log(`fail ${route} ${viewport.name}: ${error.message}`);
      } finally {
        await page.close();
      }
    }
    await context.close();
  }

  await browser.close();

  if (failures.length) {
    console.error(`\nVisual QA failed (${failures.length}):`);
    for (const failure of failures) console.error(` - ${failure}`);
    process.exit(1);
  }
  console.log(`\nVisual QA passed: ${ROUTES.length * VIEWPORTS.length} screenshots in ${OUT_DIR}`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
