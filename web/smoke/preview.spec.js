import { test, expect } from "@playwright/test";
import { pickTool, openAdvanced } from "./tool-helper.mjs";
import { readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

async function drawn(page) {
  return page.locator("#picture svg").evaluate((svg) => svg.querySelectorAll("path, text, image").length);
}

test("loads a bundled document", async ({ page }) => {
  await page.goto("/");
  const bytes = readFileSync(new URL("../samples/landing-qsl.sbrd", import.meta.url)).length;
  await expect(page.locator("#bytes")).toHaveText(`${bytes} bytes`);
  await expect(page.locator("#chunks")).toContainText("D");
  expect(await drawn(page)).toBeGreaterThan(5);
  await expect(page.locator("#tree")).toContainText("W1AW");
  await expect(page.locator("#tree")).toContainText("Newington, CT FN31");
  await expect(page.locator("#credit")).toHaveCount(0);
  await expect(page.locator("#picture svg")).toBeVisible();
});

test("edits a card and exports the file", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  const before = await page.locator("#bytes").innerText();
  await page.getByRole("button", {name:"Edit",exact:true}).click();
  await pickTool(page, "text");
  await page.locator("#label").fill("ALPHA");
  await page.locator("#view").click({ position: { x: 120, y: 48 } });
  await expect(page.locator("#status")).toContainText("Edited");
  await expect(page.locator("#bytes")).not.toHaveText(before);
  await expect(page.locator("#tree")).toContainText("ALPHA");
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Export .sbrd" }).click(),
  ]);
  const file = await download.path();
  const bytes = readFileSync(file);
  expect(bytes.subarray(1, 5).toString()).toBe("SCRB");
  expect(bytes.includes(Buffer.from("USGS"))).toBe(false);
  expect(bytes.includes(Buffer.from("Natural Earth"))).toBe(false);
});

test("a malformed file is a notice, not a crash", async ({ page }) => {
  const path = join(tmpdir(), "not-scribe.sbrd");
  writeFileSync(path, Buffer.from([0x89, 0x53, 0x43, 0x52, 0x42, 0x0d, 0x0a, 0x00]));
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#file").setInputFiles(path);
  await expect(page.locator("#status")).toContainText(/magic|damaged/i);
  await expect(page.locator("#picture svg text")).toContainText(/magic|damaged/i);
});

test("the bundled basemap opens without a basemap server", async ({ page }) => {
  await page.route("**/ne_basemap.neb*", (route) => route.abort());
  await page.goto("/");
  await page.locator('#samples button[data-id="ham"]').click();
  await expect(page.locator("#picture .map-base-0").first()).toBeAttached();
  await expect(page.locator("#bytes")).toContainText("456 bytes");
  expect(await drawn(page)).toBeGreaterThan(5);
});

test("viewer and editor addresses open the same page", async ({ page }) => {
  await page.goto("/viewer.html");
  await expect(page.getByRole("button", {name:"Edit",exact:true})).toBeEnabled();
  // View mode keeps the palette on screen, greyed out, with an Edit button.
  await expect(page.locator('#tools [data-group="shapes"] .tool-face')).toBeDisabled();
  await expect(page.locator("#palette-edit")).toBeVisible();
  await page.goto("/editor.html");
  await page.getByRole("button", {name:"Edit",exact:true}).click();
  await openAdvanced(page);
  await expect(page.locator("#tree")).toBeVisible();
  await page.locator("summary", { hasText: "Menu" }).click();
  await expect(page.locator("a", { hasText: "Specification" })).toBeVisible();
  await expect(page.locator("a", { hasText: "About and licenses" })).toBeVisible();
});
