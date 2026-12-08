import { expect, test } from "@playwright/test";

test("observed snapshot, regional states and linked keyword evidence work", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/Global AI Discourse Observatory/);
  await expect(page.locator("#regions")).toBeVisible();
  await expect(page.locator("#comparison")).toBeVisible();
  await expect(page.locator("#sources")).toBeVisible();
  await expect(page.getByText("OBSERVED PUBLIC SAMPLE", { exact: true })).toBeVisible();
  await expect(page.getByText("DEMONSTRATION DATA", { exact: true })).toHaveCount(0);
  const global = page.getByTestId("region-global");
  const firstTopic = global.getByTestId("word-cloud").getByRole("button").first();
  await firstTopic.click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByText("Traceable source documents")).toBeVisible();
  const evidence = page.getByRole("dialog").locator('a[href^="https://"]').first();
  await expect(evidence).toBeVisible();
  await expect(evidence).toHaveAttribute("href", /^https:\/\/(news\.ycombinator\.com|openai\.com|huggingface\.co)\//);
  await page.getByRole("button", { name: "Close keyword detail" }).click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(page.getByText("Not enough comparable evidence.")).toBeVisible();
});

test("source filters and evidence ledger reflect observed source types", async ({ page }) => {
  await page.goto("/");
  const global = page.getByTestId("region-global");
  await global.getByRole("button", { name: "Official", exact: true }).click();
  await expect(global.getByRole("button", { name: "Official", exact: true })).toHaveAttribute("aria-pressed", "true");
  await expect(global.getByTestId("word-cloud").getByRole("button").first()).toBeVisible();
  await expect(page.locator("#evidence a").first()).toHaveAttribute("href", /^https:\/\//);
  await expect(page.locator("#sources").getByText("Failed", { exact: true })).toHaveCount(0);
});

test("mobile layout has no horizontal overflow and methodology reflects real status", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const sizes = await page.evaluate(() => ({ viewport: window.innerWidth, content: document.documentElement.scrollWidth }));
  expect(sizes.content).toBeLessThanOrEqual(sizes.viewport);
  await page.getByRole("button", { name: "Data", exact: true }).click();
  await expect(page.getByRole("dialog", { name: "Methodology and limitations" })).toBeVisible();
  await expect(page.getByText(/Current status: Phase 4/)).toBeVisible();
});
