import { test, expect } from "@playwright/test";
import { pickTool, openAdvanced } from "./tool-helper.mjs";
import { readFileSync } from "node:fs";

async function download(page, selector) {
  const next = page.waitForEvent("download");
  await page.locator(selector).click();
  return readFileSync(await (await next).path());
}

test("Make symbol preserves the live picture, the PNG export and the reopened file", async ({ page }, info) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await pickTool(page, "ellipse");
  const canvas = page.locator("#view");
  await canvas.dragTo(canvas, {
    sourcePosition: { x: 160, y: 165 },
    targetPosition: { x: 400, y: 260 },
  });
  await expect(page.locator("#tree")).toContainText("ELLIPSE");
  const picture = page.locator("#picture svg");
  const before = await picture.innerHTML();
  const png = await download(page, "#export-png");
  await page.locator("#symbol").click();
  await expect(page.locator("#tree")).toContainText("USE");
  const after = await picture.innerHTML();
  const exported = await download(page, "#export-png");
  const file = await download(page, "#save");
  await page.locator("#file").setInputFiles({
    name: "ellipse.sbrd", mimeType: "application/octet-stream", buffer: file,
  });
  await expect(page.locator("#name")).toContainText("ellipse.sbrd");
  await picture.screenshot({ path: info.outputPath("made-symbol.png") });
  expect(exported.equals(png)).toBe(true);
  expect(after).toBe(before);
  expect(await picture.innerHTML()).toBe(before);
  const order = await page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.decode_json(Uint8Array.from(bytes))).chunks.map(c => c.type);
  }, [...file]);
  expect(order).toContain("S");
  expect(order.indexOf("S")).toBeLessThan(order.indexOf("D"));
});

test("grouped and repeated parts retain child offsets and rotations", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async () => {
    const m = await import("/model.js");
    const api = await (await import("/core.js")).loadCore();
    const render = doc => api.svg(api.encode(JSON.stringify(doc)));
    const groupDoc = m.blankDoc();
    // Exercise grouping independently of the definition-order bug.
    groupDoc.chunks.splice(1, 0, { type: "S", ops: [], cmode: 0 });
    const ellipse = m.appendOps(groupDoc, m.objectOps(160, 90, 0, [["ELLIPSE", [0, 0], 28, 12]]));
    const rib = m.appendOps(groupDoc, m.objectOps(185, 101, 128, [["RECT", [0, 0], 16, 4]]));
    const group = m.groupIds(groupDoc, [ellipse, rib]);
    const groupBefore = render(groupDoc);
    const made = m.makeSymbol(groupDoc, [group]);

    const copies = m.blankDoc();
    const copy = (x, angle, childX) => m.objectOps(x, 170, angle,
      m.objectOps(childX, 9, 128, [["RECT", [0, 0], 14, 5]]));
    const first = copy(90, 0, 11);
    const second = copy(150, 128, 11);
    const different = copy(200, 0, 21);
    for (const object of [first, second, different]) m.appendOps(copies, object);
    const before = render(copies);
    const key = m.shapeKey(first);
    const sid = m.convertRepeats(copies, key);
    const order = copies.chunks.map(chunk => chunk.type);
    const uses = copies.chunks.find(chunk => chunk.type === "D").ops.filter(op => op[0] === "USE");
    return {
      groupedOK: render(groupDoc) === groupBefore,
      selected: m.resolve(groupDoc, made.node)?.op[0],
      repeatedOK: before === render(copies),
      matched: uses.map(use => use[1]),
      sid, order,
    };
  });
  expect(result.groupedOK).toBe(true);
  expect(result.selected).toBe("PUSH");
  expect(result.sid).toBe(1);
  expect(result.matched).toEqual([1, 1]);
  expect(result.order).toEqual(["H", "S", "D"]);
  expect(result.repeatedOK).toBe(true);
});

test("Duplicate moves each USE once and preserves its local point and scale", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async () => {
    const m = await import("/model.js");
    const doc = m.blankDoc();
    const use = ["USE", 128, [5, -3], 24];
    const wrapped = m.objectOps(120, 90, 256, [use]);
    const id = m.appendOps(doc, wrapped);
    m.duplicateIds(doc, [id], 8, 8);
    m.duplicateIds(doc, [`c1.o${wrapped.length}`], 8, 8);
    const ops = doc.chunks[1].ops;
    return {
      placements: ops.filter(op => op[0] === "TRANSLATE").map(op => op.slice(1)),
      uses: ops.filter(op => op[0] === "USE"),
    };
  });
  expect(result.placements).toEqual([[120, 90], [128, 98], [136, 106]]);
  expect(result.uses).toEqual(Array(3).fill(["USE", 128, [5, -3], 24]));
});

test("making the first symbol preserves hidden objects through undo and redo", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  const canvas = page.locator("#view");
  await pickTool(page, "rect");
  await canvas.dragTo(canvas, { sourcePosition: { x: 80, y: 120 }, targetPosition: { x: 180, y: 190 } });
  await openAdvanced(page);
  const firstObject = chunk => page.locator(`[data-id="c${chunk}.o0"]`).locator("..").locator(".eye");
  await firstObject(1).click();
  await pickTool(page, "ellipse");
  await canvas.dragTo(canvas, { sourcePosition: { x: 260, y: 165 }, targetPosition: { x: 420, y: 260 } });
  const picture = page.locator("#picture svg");
  const before = await picture.innerHTML();
  await page.locator("#symbol").click();
  await expect(firstObject(2)).toHaveText("show");
  expect(await picture.innerHTML()).toBe(before);
  await page.locator("#undo").click();
  await expect(firstObject(1)).toHaveText("show");
  expect(await picture.innerHTML()).toBe(before);
  await page.locator("#redo").click();
  await expect(firstObject(2)).toHaveText("show");
  expect(await picture.innerHTML()).toBe(before);
});

test("a symbol created on a later page is defined before the first drawing on any page", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async () => {
    const m = await import("/model.js");
    const api = await (await import("/core.js")).loadCore();
    const doc = m.blankDoc();
    // Page zero has no drawing; use distinct, out-of-order page IDs.
    doc.chunks.pop();
    doc.chunks.push({ type: "G", page: 9, title: "Inventory", cmode: 0 },
                    { type: "G", page: 4, title: "Chart", cmode: 0 });
    m.appendOps(doc, m.objectOps(70, 40, 0, [["RECT", [0, 0], 14, 8]]), 9);
    const id = m.appendOps(doc, m.objectOps(32, 71, 0, [["ELLIPSE", [0, 0], 18, 11]]), 4);
    const render = () => {
      const bytes = api.encode(JSON.stringify(doc));
      return [0, 9, 4].map(n => JSON.parse(api.receiver_view(bytes, 0, 0, 0, 0, n)).svg);
    };
    const before = render();
    const made = m.makeSymbol(doc, [id]);
    return {
      made,
      order: doc.chunks.map(chunk => chunk.type === "G" ? chunk.page : chunk.type),
      before,
      after: render(),
    };
  });
  expect(result.made?.id).toBe(1);
  expect(result.order).toEqual(["H", 9, "S", "D", 4, "D"]);
  expect(result.after).toEqual(result.before);
});
