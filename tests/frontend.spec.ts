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
  await expect(page.getByRole("link", { name: "Download filtered CSV" })).toBeVisible();
  await expect(page.locator('#evidence a[href^="https://"]').first()).toHaveAttribute("href", /^https:\/\//);
  await expect(page.locator("#sources").getByText("Failed", { exact: true })).toHaveCount(0);
});

test("mobile layout has no horizontal overflow and methodology reflects real status", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const sizes = await page.evaluate(() => ({ viewport: window.innerWidth, content: document.documentElement.scrollWidth }));
  expect(sizes.content).toBeLessThanOrEqual(sizes.viewport);
  await page.getByRole("button", { name: "Data", exact: true }).click();
  await expect(page.getByRole("dialog", { name: "Methodology and limitations" })).toBeVisible();
  await expect(page.getByText(/Current status: Phase 5/)).toBeVisible();
});

test("evidence search, downloads, history and read-only APIs retain their scope", async ({ page, request }) => {
  await page.goto("/");
  await expect(page.getByText("PHASE 5 / OBSERVED", { exact: true })).toBeVisible();
  await expect(page.getByText("Media + Community", { exact: false })).toHaveCount(0);
  await expect(page.locator("#comparison").getByText(/Media 与 Community/)).toBeVisible();
  await page.getByRole("textbox", { name: "Search evidence" }).fill("OpenAI");
  await expect(page.getByRole("textbox", { name: "Search evidence" })).toHaveValue("OpenAI");
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download filtered CSV" }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe("observed-evidence-2026-12-08.csv");
  await expect(page.locator("#research")).toContainText("Only one formal observation exists; no trend chart is shown.");
  await expect(page.locator("#research")).toContainText("not_yet_observed");
  const response = await request.get("/api/v1/evidence?q=OpenAI&sourceType=official&limit=2");
  expect(response.ok()).toBeTruthy();
  const data = await response.json();
  expect(data.dataMode).toBe("OBSERVED");
  expect(data.retainedEvidence).toBe(60);
  expect(data.documents.length).toBeLessThanOrEqual(2);
  expect(data.documents.every((document: { sourceType: string }) => document.sourceType === "official")).toBeTruthy();
  const csv = await request.get("/api/v1/evidence?q=OpenAI&format=csv");
  expect(csv.headers()["content-type"]).toContain("text/csv");
  expect(await csv.text()).toContain('"title"');
  expect((await request.get("/api/v1/evidence?limit=NaN")).status()).toBe(400);
  expect((await request.get("/api/v1/evidence?sourceType=invented")).status()).toBe(400);
  const snapshot = await request.get("/api/v1/snapshots/2026-12-08");
  expect(snapshot.ok()).toBeTruthy();
  expect(snapshot.headers()["x-content-sha256"]).toBe("92eeede73fbeaa9f1b29433aa38a28d5fad4f668e8adad3782e3fadd222a252d");
  expect((await snapshot.json()).verifiedDocuments).toBe(360);
  expect((await request.get("/api/v1/snapshots/2026-12-09")).status()).toBe(404);
});
