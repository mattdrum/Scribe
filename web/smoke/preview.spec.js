import { test, expect } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

async function ink(page) {
  return page.locator("#view").evaluate((canvas) => {
    const x = Math.floor(canvas.width / 2) - 40;
    const y = Math.floor(canvas.height / 2) - 20;
    const data = canvas.getContext("2d").getImageData(Math.max(0, x), Math.max(0, y), 80, 40).data;
    let n = 0;
    for (let i = 0; i < data.length; i += 4) {
      if (data[i] < 250 || data[i + 1] < 250 || data[i + 2] < 250) n += 1;
    }
    return n;
  });
}

test("loads a bundled document", async ({ page }) => {
  await page.goto("/viewer.html");
  await expect(page.locator("#bytes")).toContainText("497 bytes");
  await expect(page.locator("#chunks")).toContainText("D");
  expect(await ink(page)).toBeGreaterThan(5);
  await expect(page.locator("#credit")).toHaveCount(0);
});

test("edits a card and exports the file", async ({ page }) => {
  await page.goto("/editor.html");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  const before = await page.locator("#bytes").innerText();
  await page.locator("#tools button", { hasText: "Text" }).click();
  await page.locator("#label").fill("ALPHA");
  await page.locator("#view").click({ position: { x: 120, y: 48 } });
  await expect(page.locator("#status")).toContainText("Edited");
  await expect(page.locator("#bytes")).not.toHaveText(before);
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Export .sbrd" }).click(),
  ]);
  const file = await download.path();
  const bytes = readFileSync(file);
  expect(bytes.subarray(1, 5).toString()).toBe("SCRB");
  expect(bytes.includes(Buffer.from("USGS"))).toBe(false);
});

test("a malformed file is a notice, not a crash", async ({ page }) => {
  const path = join(tmpdir(), "not-scribe.sbrd");
  writeFileSync(path, Buffer.from([0x89, 0x53, 0x43, 0x52, 0x42, 0x0d, 0x0a, 0x00]));
  await page.goto("/viewer.html");
  await page.locator("#file").setInputFiles(path);
  await expect(page.locator("#status")).toContainText(/magic|damaged/i);
});

test("a missing basemap still draws the file", async ({ page }) => {
  await page.route("**/ne_basemap.neb*", (route) => route.abort());
  await page.goto("/viewer.html");
  await page.locator('#samples button[data-id="ham"]').click();
  await expect(page.locator("#status")).toContainText("was not used");
  await expect(page.locator("#bytes")).toContainText("458 bytes");
  expect(await ink(page)).toBeGreaterThan(5);
});
