import { defineConfig, devices } from "@playwright/test";

/**
 * Playwright config for end-to-end tests. Assumes the app is served at
 * PLAYWRIGHT_BASE_URL (default http://localhost:3000). CI starts the app before
 * running these; locally, run `npm run dev` in another terminal first.
 */
export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: process.env.PLAYWRIGHT_BASE_URL ?? "http://localhost:3000",
    trace: "on-first-retry",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
