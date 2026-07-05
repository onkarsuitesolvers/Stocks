import { expect, test } from "@playwright/test";

test.describe("dashboard", () => {
  test("renders the shell and heading", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
    await expect(page.getByText("SwingScan")).toBeVisible();
  });

  test("theme toggle switches the document theme", async ({ page }) => {
    await page.goto("/");
    const toggle = page.getByRole("button", { name: /switch to .* theme/i });
    await expect(toggle).toBeVisible();
    const before = await page.evaluate(() =>
      document.documentElement.getAttribute("data-theme"),
    );
    await toggle.click();
    const after = await page.evaluate(() => document.documentElement.getAttribute("data-theme"));
    expect(after).not.toBe(before);
  });
});
