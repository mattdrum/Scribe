import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import * as core from "../dist/pkg/scribe_preview.js";

const file = path => fileURLToPath(new URL(path, import.meta.url));
core.initSync({ module: readFileSync(file("../dist/pkg/scribe_preview_bg.wasm")) });
const fixture = readFileSync(file("../../conformance/completeness/f04-multipage.sbrd"));
const decode = bytes => JSON.parse(core.decode_json(bytes));
const original = decode(fixture);

function drawings(doc) {
  let pageId = 0;
  const pages = new Map();
  for (const chunk of doc.chunks) {
    if (chunk.type === "G") pageId = chunk.page;
    if (chunk.type === "D") pages.set(pageId, [...(pages.get(pageId) || []), ...chunk.ops]);
  }
  return pages;
}

const originalDrawings = drawings(original);
expect([...originalDrawings.keys()]).toEqual([0, 9, 4]);
expect(originalDrawings.get(0).find(op => op[0] === "TABLE")[2][3][1]).toEqual(["Paper lamps", "7"]);
expect(originalDrawings.get(4)).toContainEqual(["TEXT", [20, 35], "Dépôt de l’Aurore"]);
expect(originalDrawings.get(4)).toContainEqual(["QR", [20, 64], 3, 1, "https://example.invalid/aurora"]);

for (const bundled of [false, true]) {
  test(`${bundled ? "bundled app" : "Pages"} navigates, edits and reopens all pages in order`, async ({ page }) => {
    await page.goto(bundled ? "http://127.0.0.1:4187/?example=chart_bars" : "/");
    const svg = page.locator(bundled ? "#viewport svg" : "#picture svg");
    await expect(svg).toBeVisible();
    async function open(bytes, name) {
      await page.locator("#file").setInputFiles({ buffer: bytes, name, mimeType: "application/vnd.scribe" });
      await expect(page.locator(bundled ? "#meta" : "#name")).toContainText(name);
      await expect(page.locator("#page-count")).toHaveText("Page 1 of 3");
    }
    const counter = page.locator("#page-count");
    const next = page.locator("#page-next");
    const prev = page.locator("#page-prev");
    const download = async () => {
      const pending = page.waitForEvent("download");
      await page.locator("#save").click();
      return readFileSync(await (await pending).path());
    };
    async function pos(x, y) {
      await svg.scrollIntoViewIfNeeded();
      const bounds = await svg.boundingBox();
      return { x: bounds.x + x * bounds.width / 400, y: bounds.y + y * bounds.height / 240 };
    }
    async function tap(x, y) {
      const point = await pos(x, y);
      await page.mouse.click(point.x, point.y);
    }

    await open(fixture, "f04.sbrd");
    expect(await download()).toEqual(fixture);
    await expect(prev).toBeDisabled();
    await next.click();
    await expect(counter).toHaveText("Page 2 of 3 · Chart");
    await next.click();
    await expect(counter).toHaveText("Page 3 of 3 · Notes");
    await expect(next).toBeDisabled();
    await prev.click();
    await expect(counter).toHaveText("Page 2 of 3 · Chart");
    await prev.click();
    await page.getByRole("button", { name: "Go to Chart", exact: true }).click();
    await expect(counter).toHaveText("Page 2 of 3 · Chart");
    if (!bundled) await page.locator("#viewonly").check();
    await tap(38, 210); // LINK hot region goes to wire page 4, not ordinal 4.
    await expect(counter).toHaveText("Page 3 of 3 · Notes");
    if (bundled) await page.locator("#mode").click();
    else await page.locator("#viewonly").uncheck();

    await page.locator(bundled ? "#tool-row" : "#tools").getByRole("button", { name: "Line", exact: true }).click();
    const a = await pos(190, 185), b = await pos(282, 202);
    await page.mouse.move(a.x, a.y);
    await page.mouse.down();
    await page.mouse.move(b.x, b.y, { steps: 4 });
    await page.mouse.up();
    const saved = await download();
    const edited = decode(saved);
    const after = drawings(edited);
    expect(edited.chunks.filter(c => c.type === "G")).toEqual(original.chunks.filter(c => c.type === "G"));
    expect(edited.chunks.filter(c => c.type === "r").flatMap(c => c.ops).find(op => op[0] === "DATASET"))
      .toEqual(original.chunks.find(c => c.type === "r").ops[0]);
    expect(after.get(0)).toEqual(originalDrawings.get(0));
    expect(after.get(9)).toEqual(originalDrawings.get(9));
    expect(after.get(4).slice(0, originalDrawings.get(4).length)).toEqual(originalDrawings.get(4));
    expect(after.get(4).slice(originalDrawings.get(4).length).some(op => op[0] === "LINE")).toBe(true);
    if (bundled) page.once("dialog", dialog => dialog.accept()); // Replace the edited drawing with its saved copy.
    await open(saved, "saved-f04.sbrd");
    await next.click();
    await next.click();
    await expect(counter).toHaveText("Page 3 of 3 · Notes");
    expect(drawings(decode(await download())).get(4)).toEqual(after.get(4));
  });
}
