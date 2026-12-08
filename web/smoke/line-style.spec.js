import { test, expect } from "@playwright/test";
import { pickTool, pickDash, pickMarker, openAdvanced } from "./tool-helper.mjs";
import { decode } from "./shared-editor-fixtures.js";

test.use({ serviceWorkers: "block" });

async function blank(page) {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}

async function drag(page, x1, y1, x2, y2) {
  await page.locator("#view").dragTo(page.locator("#view"), {
    sourcePosition: { x: x1, y: y1 },
    targetPosition: { x: x2, y: y2 },
  });
}

const tree = (page, name) => page.locator("#tree .node-line").filter({ has: page.locator(".op", { hasText: new RegExp("^" + name + "$") }) });

test("dash presets emit DASH, solid emits nothing, and the preview shows the pattern", async ({ page }) => {
  await blank(page);
  await pickTool(page, "line");
  await expect(page.locator("#dash-style")).toBeVisible();
  await pickDash(page, "Dash");
  await expect(page.locator("#stroke-cost")).toHaveText(/^\d+ B$/);
  await drag(page, 40, 80, 240, 80);
  await expect(page.locator("#tree")).toContainText("DASH");
  await expect(tree(page, "DASH")).toContainText(/8.*6/);
  const svg = await page.locator("#picture").innerHTML();
  expect(svg).toMatch(/stroke-dasharray="8 6"/);
  await pickDash(page, "Solid");
  await expect(page.locator("#tree")).not.toContainText("DASH");
  expect(await page.locator("#picture").innerHTML()).not.toMatch(/stroke-dasharray/);
});

test("ends reuse MARKERS and a custom dash round-trips through save and load", async ({ page }) => {
  await blank(page);
  await pickTool(page, "line");
  await pickDash(page, "Custom…");
  await page.locator("#dash-custom").fill("10 4 2 4");
  await page.locator("#dash-custom").press("Enter");
  await pickMarker(page, "end", "Arrow");
  await drag(page, 50, 100, 260, 140);
  await expect(tree(page, "DASH")).toContainText(/10.*4.*2.*4/);
  await expect(tree(page, "MARKERS")).toContainText(/0\s+1\s+14|0, 1, 14|0 1 14/);
  const beforeSvg = await page.locator("#picture svg.recv").innerHTML();
  expect(beforeSvg).toMatch(/stroke-dasharray="10 4 2 4"/);
  const pending = page.waitForEvent("download");
  await page.locator("#export").click();
  const { readFileSync } = await import("node:fs");
  const bytes = readFileSync(await (await pending).path());
  const ops = decode(bytes).chunks.flatMap(c => c.ops || []);
  expect(ops).toEqual(expect.arrayContaining([
    ["DASH", [10, 4, 2, 4]],
    ["MARKERS", 0, 1, 14],
  ]));
  expect(ops.some(op => op[0] === "DASH" && op[1]?.length === 0)).toBe(false);
  await page.locator("#new").click();
  await page.locator("#file").setInputFiles({ name: "line.sbrd", mimeType: "application/vnd.scribe", buffer: bytes });
  await expect(page.locator("#tree")).toContainText("DASH");
  await expect(page.locator("#tree")).toContainText("MARKERS");
  const afterSvg = await page.locator("#picture svg.recv").innerHTML();
  expect(afterSvg).toMatch(/stroke-dasharray="10 4 2 4"/);
});

test("caps and dash offset live under Advanced and a dashed rectangle uses the same style", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await pickDash(page, "Dot");
  await page.locator("#stroke-advanced").locator("summary").click();
  await page.locator("#line-cap").selectOption("1");
  await drag(page, 60, 70, 200, 160);
  await expect(tree(page, "DASH")).toContainText(/2.*4/);
  await openAdvanced(page);
  await expect(tree(page, "CAPJOIN")).toBeVisible();
  const svg = await page.locator("#picture").innerHTML();
  expect(svg).toMatch(/stroke-dasharray="2 4"/);
  expect(svg).toMatch(/stroke-linecap="round"/);
});

test("a map path keeps DASH and MARKERS from the stroke style", async ({ page }) => {
  await blank(page);
  await pickTool(page, "path");
  await pickDash(page, "Dash");
  await pickMarker(page, "end", "Arrow");
  await page.locator("#view").click({ position: { x: 80, y: 160 } });
  await page.locator("#view").click({ position: { x: 240, y: 200 } });
  await page.locator("#view").click({ position: { x: 300, y: 140 } });
  await page.locator("#finish-points").click();
  await expect(page.locator("#tree")).toContainText("GEOPATH");
  await expect(page.locator("#tree")).toContainText("DASH");
  await expect(page.locator("#tree")).toContainText("MARKERS");
  expect(await page.locator("#picture").innerHTML()).toMatch(/stroke-dasharray="8 6"/);
});
