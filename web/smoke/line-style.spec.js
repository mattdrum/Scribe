import { test, expect } from "@playwright/test";
import { pickTool, pickLineKind, pickMarker } from "./tool-helper.mjs";
import { readFile } from "node:fs/promises";
import { newDrawingDoc } from "../model.js";
import { decode, encode } from "./shared-editor-fixtures.js";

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

async function exported(page) {
  const pending = page.waitForEvent("download");
  await page.locator("#export").click();
  return decode(await readFile(await (await pending).path()));
}

test("a loaded legacy stroke keeps its dash and markers until the picker edits it", async ({ page }) => {
  await blank(page);
  const doc = newDrawingDoc(320, 160);
  const ops = [["PUSH"], ["DASH", [10, 4, 2, 4]], ["MARKERS", 0, 1, 14],
    ["MOVE", [20, 50]], ["LINE", [200, 50]], ["POP"]];
  doc.chunks[0].ops = ops;
  await page.locator("#file").setInputFiles({ name: "legacy.sbrd", mimeType: "application/octet-stream", buffer: encode(doc) });
  await expect(page.locator("#name")).toHaveText("legacy.sbrd");
  await page.locator("#mode").click();
  await expect(page.locator('#picture svg.recv [stroke-dasharray="10 4 2 4"]')).toHaveCount(1);
  expect((await exported(page)).chunks.find(c => c.type === "D").ops).toEqual(ops);

  await page.keyboard.press("Control+a");
  await pickMarker(page, "start", 1);
  const edited = await exported(page);
  expect(edited.canvas.ops).toContainEqual(["SSTYLE", 1, { markers: { start_type: 1, end_type: 0, mflags: 0 } }]);
  const drawing = edited.chunks.find(c => c.type === "D").ops;
  expect(drawing).toContainEqual(["LSTYLE", 16320]);
  expect(drawing.filter(op => ["DASH", "MARKERS"].includes(op[0]))).toEqual([]);
});

test("a rectangle keeps its selected line kind and advanced cap", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await pickLineKind(page, 2);
  await expect(page.locator("#stroke-cost")).toHaveText(/^\d+ B$/);
  await page.locator("#stroke-advanced summary").click();
  await page.locator("#line-cap").selectOption("1");
  await drag(page, 60, 70, 200, 160);
  const ops = (await exported(page)).chunks.flatMap(c => c.ops || []);
  expect(ops).toContainEqual(["LSTYLE", 2]);
  expect(ops).toContainEqual(["CAPJOIN", 1]);
});

test("a map path keeps its line kind and end marker", async ({ page }) => {
  await blank(page);
  await pickTool(page, "path");
  await pickLineKind(page, 2);
  await pickMarker(page, "end", 1);
  await page.locator("#view").click({ position: { x: 80, y: 160 } });
  await page.locator("#view").click({ position: { x: 240, y: 200 } });
  await page.locator("#view").click({ position: { x: 300, y: 140 } });
  await page.locator("#finish-points").click();
  const doc = await exported(page);
  expect(doc.canvas.ops).toContainEqual(["SSTYLE", 1, { kind: 2, markers: { start_type: 0, end_type: 1, mflags: 0 } }]);
  const ops = doc.chunks.flatMap(c => c.ops || []);
  expect(ops.some(op => op[0] === "GEOPATH")).toBe(true);
  expect(ops).toContainEqual(["LSTYLE", 16320]);
});

test("dash offset shifts a selected dashed line and survives export", async ({ page }) => {
  await blank(page);
  await pickTool(page, "line");
  await pickLineKind(page, 1);
  await drag(page, 80, 110, 330, 160);
  const before = await page.locator("#picture svg.recv").innerHTML();
  await page.locator("#stroke-advanced summary").click();
  const phase = page.locator("#line-offset");
  await phase.fill("4");
  await phase.press("Tab");
  await expect.poll(() => page.locator("#picture svg.recv").innerHTML()).not.toBe(before);
  expect((await exported(page)).chunks.find(c => c.type === "D").ops).toContainEqual(["DASHOFF", 4]);
  await phase.fill("0");
  await phase.press("Tab");
  expect(await page.locator("#picture svg.recv").innerHTML()).toBe(before);
});
