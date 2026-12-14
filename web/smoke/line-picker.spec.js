import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { pickTool } from "./tool-helper.mjs";
import { decode } from "./shared-editor-fixtures.js";

test.use({ serviceWorkers: "block", viewport: { width: 1280, height: 800 } });

async function blank(page) {
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await blank(page);
});

async function openPicker(page, tool = "line") {
  await pickTool(page, tool);
  await page.locator("#line-style").click();
}

async function drag(page) {
  await page.locator("#line-group-0-toggle").press("Escape");
  const view = page.locator("#view");
  await view.dragTo(view, { sourcePosition: { x: 60, y: 80 }, targetPosition: { x: 240, y: 160 } });
}

async function exportCard(page) {
  const summary = page.locator("#line-group-0-toggle");
  if (await summary.isVisible()) await summary.press("Escape");
  const pending = page.waitForEvent("download");
  await page.locator("#export").click();
  const bytes = await readFile(await (await pending).path());
  const doc = decode(bytes);
  return { bytes, ops: [...doc.canvas.ops, ...doc.chunks.flatMap(c => c.ops || [])] };
}

const named = (ops, name) => ops.filter(op => op[0] === name);

test("default sine adds only the three LSTYLE bytes to a line", async ({ page }) => {
  await openPicker(page);
  await expect(page.locator("#line-recent")).toBeAttached();
  await expect(page.locator("#line-pop .picker-groups summary").first()).toHaveText("General");
  await expect(page.locator("#line-group-0")).toHaveJSProperty("open", true);
  await page.locator("#line-group-0-kind-9").click();
  await drag(page);
  const sine = await exportCard(page);
  expect(named(sine.ops, "LINE")).toHaveLength(1);
  expect(named(sine.ops, "LSTYLE")).toEqual([["LSTYLE", 9]]);
  expect(named(sine.ops, "SSTYLE")).toEqual([]);

  await page.locator("#line-style").click();
  await page.locator("#line-group-0-kind-0").click();
  const solid = await exportCard(page);
  expect(solid.ops).toEqual(sine.ops.filter(op => op[0] !== "LSTYLE"));
  expect(sine.bytes.length - solid.bytes.length).toBe(3);
});

test("sine size and spacing share one row and restoring defaults recovers every byte", async ({ page }) => {
  await openPicker(page);
  await page.locator("#line-group-0-kind-9").click();
  await drag(page);
  const initial = await exportCard(page);

  await page.locator("#line-style").click();
  await page.locator("#line-size").press("ArrowRight");
  await page.locator("#line-spacing").press("ArrowRight");
  const custom = await exportCard(page);
  expect(named(custom.ops, "SSTYLE")).toEqual([["SSTYLE", 1, { kind: 9, params: { PS: 9, PP: 29 } }]]);
  expect(named(custom.ops, "LSTYLE")).toEqual([["LSTYLE", 16320]]);

  await page.locator("#line-style").click();
  await page.locator("#line-size").press("ArrowLeft");
  await page.locator("#line-spacing").press("ArrowLeft");
  const restored = await exportCard(page);
  expect(restored.ops).toEqual(initial.ops);
  expect(restored.bytes.length).toBe(initial.bytes.length);
});

for (const [tool, shape] of [["line", "LINE"], ["rect", "RECT"]]) {
  test(`sine with start and end markers round-trips on a ${tool}`, async ({ page }) => {
    await openPicker(page, tool);
    await page.locator("#line-group-0-kind-9").click();
    await page.locator("#line-marker-start-toggle").click();
    await page.locator("#line-marker-start-1").click();
    await page.locator("#line-marker-end-toggle").click();
    await page.locator("#line-marker-end-33").click();
    await drag(page);
    const { bytes, ops } = await exportCard(page);
    expect(named(ops, shape)).toHaveLength(1);
    expect(named(ops, "SSTYLE")).toEqual([["SSTYLE", 1, { kind: 9, markers: { start_type: 1, end_type: 33, mflags: 0 } }]]);
    expect(named(ops, "LSTYLE")).toEqual([["LSTYLE", 16320]]);
    expect(named(ops, "MARKERS")).toEqual([]);

    await page.locator("#new").click();
    await page.locator("#replace-discard").click();
    await expect(page.locator("#status")).toContainText("New drawing");
    await page.locator("#file").setInputFiles({ name: "markers.sbrd", mimeType: "application/octet-stream", buffer: bytes });
    await expect(page.locator("#name")).toHaveText("markers.sbrd");
    expect((await exportCard(page)).ops).toEqual(ops);
  });
}

test("Recent keeps sine after reload", async ({ page }) => {
  await openPicker(page);
  await page.locator("#line-group-0-kind-9").click();
  await page.reload();
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("scribe.picker.recent.line.v1"))?.[0]?.kind)).toBe(9);
  await blank(page);
  await openPicker(page);
  await expect(page.locator("#line-recent-0")).toHaveAttribute("title", "sine");
  await page.locator("#line-group-1-toggle").click();
  await page.locator("#line-group-8-toggle").scrollIntoViewIfNeeded();
  const groups = page.locator("#line-pop .picker-groups");
  expect(await groups.evaluate(el => el.scrollTop)).toBeGreaterThan(0);
  for (const id of ["line-pop", "line-width", "line-size", "line-spacing", "line-marker-size", "line-marker-start-toggle", "line-marker-end-toggle"])
    await expect(page.locator("#" + id)).toBeInViewport({ ratio: 1 });
  if (process.env.PICKER_SHOTS) {
    await groups.evaluate(el => { el.scrollTop = 0; });
    await page.locator("#line-recent-0").click();
    await expect(page.locator("#line-size")).toBeEnabled();
    for (const i of [0, 1]) await expect(page.locator(`#line-group-${i} button svg`).first()).toBeVisible();
    await page.screenshot({ path: join(process.env.PICKER_SHOTS, "line-picker.png") });
  }
});
