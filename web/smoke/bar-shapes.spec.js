import { readFileSync } from "node:fs";
import { test, expect } from "@playwright/test";
import { createHash } from "node:crypto";
import { decode, encode } from "./shared-editor-fixtures.js";
import { pickTool } from "./tool-helper.mjs";

test.use({ serviceWorkers: "block" });

async function saved(page) {
  const [download] = await Promise.all([page.waitForEvent("download"), page.locator("#save").click()]);
  return readFileSync(await download.path());
}

test("style 22 bars, preview and cancel, then convert, save and undo as one edit", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await pickTool(page, "chart");
  const view = page.locator("#view");
  await view.dragTo(view, { sourcePosition: { x: 94, y: 110 }, targetPosition: { x: 730, y: 465 } });
  const data = page.locator("#chart-data-btn");
  const style = page.locator("#chart-style-bars");
  await data.click();
  await expect(style).toBeHidden();
  await page.locator("#chart-data-close").click();
  await page.locator('[data-chart-style="1"]').click();
  await data.click();
  const paste = page.locator("#chart-paste");
  await paste.fill(["Reports",4,6,5,8,12,10,13,9,7,5,8,14,18,16,21,24,29,19,13,12,7,9].join("\n"));
  await paste.press("Tab");
  await page.locator("#chart-data-close").click();
  const original = await saved(page);
  await data.click();
  await style.click();
  const apply = page.locator("#bar-apply");
  const download = page.locator("#bar-download");
  const preview = page.locator("#bar-preview svg");
  await expect(preview).toBeVisible();
  await expect(page.locator("#bar-max")).toHaveValue("30");
  await page.locator("#bar-max").fill("20");
  await expect(apply).toBeDisabled();
  await expect(download).toBeDisabled();
  await expect(page.locator("#bar-error")).toContainText("all data");
  await page.locator("#bar-max").fill("40");
  await expect(apply).toBeEnabled();
  await page.locator("#bar-colours input").fill("#123456");
  const [copy] = await Promise.all([page.waitForEvent("download"), download.click()]);
  expect(copy.suggestedFilename()).toBe("bar-chart.sbrd");
  const bytes = readFileSync(await copy.path());
  const card = decode(bytes);
  await expect(page.locator("#bar-size")).toHaveText(".sbrd · " + bytes.length + " bytes");
  expect(encode(card)).toEqual(bytes);
  expect(card.chunks.map(c => c.type)).toEqual(["H", "D"]);
  expect(card.chunks[0].ops).toEqual([["COLOR", 48, 18, 52, 86]]);
  expect(card.chunks[1].ops.filter(op => op[0] === "RECT")).toHaveLength(22);
  expect(card.chunks[1].ops.some(op => ["CHART", "DATASET"].includes(op[0]))).toBe(false);
  expect(JSON.stringify(card)).not.toContain("Reports");
  await page.locator("#bar-cancel").click();
  await page.locator("#chart-data-close").click();
  expect(await saved(page)).toEqual(original);
  await data.click();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(style).toBeInViewport();
  await style.click();
  await expect(preview).toBeInViewport();
  await expect(page.locator("#bar-max")).toHaveValue("30");
  await page.locator("#bar-step").fill("5");
  await page.locator("#bar-legend").uncheck();
  await page.locator("#bar-colours input").fill("#157d81");
  await page.locator("#bar-caption").fill("Nov 11");
  await page.locator("#bar-point").selectOption("17");
  await page.locator("#bar-caption").fill("Nov 27\nPeak day");
  await page.locator("#bar-annotations input").fill("29 reports · Nov. 27");
  await page.locator("#bar-ascii").check();
  await page.locator("#bar-point").selectOption("1");
  await expect(page.locator("#bar-caption")).toHaveValue("Nov 11");
  await expect(preview).toBeVisible();
  const [mobileCopy] = await Promise.all([page.waitForEvent("download"), download.click()]);
  const mobileOps = decode(readFileSync(await mobileCopy.path())).chunks[1].ops;
  expect(mobileOps).toContainEqual(["TEXT", expect.any(Array), "29 reports . Nov. 27"]);
  expect(mobileOps).toContainEqual(["TEXT", expect.any(Array), "Peak day"]);
  await apply.click();
  await page.setViewportSize({ width: 1440, height: 900 });
  await expect(page.locator("#status")).toContainText("Converted chart");
  await expect(page.locator(".layer-row", { hasText: "Rectangle" })).toHaveCount(22);
  const converted = decode(await saved(page));
  const ops = doc => doc.chunks.flatMap(c => c.ops || []);
  const record = doc => ops(doc).find(op => op[0] === "DATASET");
  expect(record(converted)).toEqual(record(decode(original)));
  expect(ops(converted).some(op => op[0] === "CHART")).toBe(false);
  expect(converted.canvas.ops).toContainEqual(["COLOR", 48, 21, 125, 129]);
  expect(ops(converted).filter(op => op[0] === "TEXT").map(op => op[2])).toEqual([
    "Signal", "0", "5", "10", "15", "20", "25", "30", "29 reports . Nov. 27", "Nov 11", "Nov 27", "Peak day",
  ]);
  await page.keyboard.press("Control+z");
  await expect(page.locator("#tree")).toContainText("CHART");
  expect(await saved(page)).toEqual(original);
});

test("both browser readers preserve legacy charts and the standalone bar example", async ({ page }) => {
  const read = path => readFileSync(new URL(path, import.meta.url));
  const samples = JSON.parse(read("../../conformance/app/chart-cards.json"));
  const { instance: { exports: core } } = await WebAssembly.instantiate(read("../../app/web/scribe_core.wasm"), {});
  await page.goto("/");
  for (const { name, hex, rust_svg } of samples) {
    const wire = Buffer.from(hex, "hex");
    const preview = await page.evaluate(async raw => {
      const api = await (await import("./core.js")).loadCore();
      const input = Uint8Array.from(raw);
      return { svg: api.svg(input), encoded: [...api.encode(api.decode_json(input))] };
    }, [...wire]);
    expect(Buffer.from(preview.encoded), name).toEqual(wire);
    expect(createHash("sha256").update(preview.svg).digest("hex"), name).toBe(rust_svg);
    const ptr = core.scribe_in(wire.length);
    expect(ptr).toBeTruthy();
    new Uint8Array(core.memory.buffer, ptr, wire.length).set(wire);
    const out = core.scribe_view(wire.length, 0, 0);
    const len = new DataView(core.memory.buffer).getUint32(out, true);
    const view = JSON.parse(Buffer.from(core.memory.buffer, out + 4, len).toString());
    expect(view.notices, name).toEqual([]);
    expect(view.svg, name).toBe(preview.svg);
  }
});
