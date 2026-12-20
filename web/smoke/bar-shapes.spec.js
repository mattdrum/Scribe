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
  const opaque = JSON.parse(read("../../conformance/app/chart-skip.json"));
  for (const { name, hex, rust_svg, fallback, notice } of [...samples, opaque]) {
    const surviving = fallback ? samples.find(c => c.name === fallback).hex : hex;
    const notices = notice ? [notice] : [];
    const wire = Buffer.from(hex, "hex");
    const preview = await page.evaluate(async raw => {
      const api = await (await import("./core.js")).loadCore();
      const input = Uint8Array.from(raw);
      const doc = api.decode_json(input);
      return { svg: api.svg(input), encoded: [...api.encode(doc)], warnings: JSON.parse(doc).warnings };
    }, [...wire]);
    expect(preview.warnings, name).toEqual(notices);
    expect(Buffer.from(preview.encoded), name).toEqual(Buffer.from(surviving, "hex"));
    if (rust_svg) expect(createHash("sha256").update(preview.svg).digest("hex"), name).toBe(rust_svg);
    const ptr = core.scribe_in(wire.length);
    expect(ptr).toBeTruthy();
    new Uint8Array(core.memory.buffer, ptr, wire.length).set(wire);
    const out = core.scribe_view(wire.length, 0, 0);
    const len = new DataView(core.memory.buffer).getUint32(out, true);
    const view = JSON.parse(Buffer.from(core.memory.buffer, out + 4, len).toString());
    expect(view.notices, name).toEqual(notices);
    expect(view.svg, name).toBe(preview.svg);
  }
});

test("resume a styled bar preview after value edits without changing the live chart format", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await pickTool(page, "chart");
  const view = page.locator("#view");
  await view.dragTo(view, { sourcePosition: { x: 94, y: 110 }, targetPosition: { x: 730, y: 465 } });
  await page.locator('[data-chart-style="1"]').click();
  const original = await saved(page);
  const data = page.locator("#chart-data-btn"), style = page.locator("#chart-style-bars");
  const back = page.locator("#bar-back"), caption = page.locator("#bar-caption");
  const note = page.locator("#bar-annotations input"), colour = page.locator("#bar-colours input");
  const cell = page.locator('#chart-grid-table input[data-r="1"][data-s="0"]');
  await data.click();
  await style.click();
  await page.locator("#bar-max").fill("10");
  await page.locator("#bar-step").fill("2");
  await colour.fill("#123456");
  await page.locator("#bar-grid").uncheck();
  await page.locator("#bar-point").selectOption("2");
  await caption.fill("Day 2\nField");
  await note.fill("Peak · A");
  await page.locator("#bar-ascii").check();
  const first = await page.locator("#bar-preview").innerHTML();
  await back.click();
  await expect(style).toHaveText("Resume bar preview…");
  await page.locator("#chart-data-close").click();
  expect(await saved(page)).toEqual(original);
  await data.click();
  await cell.fill("11");
  await cell.press("Tab");
  await style.click();
  await expect(page.locator("#bar-error")).toContainText("all data");
  await expect(back).toBeDisabled();
  await expect(page.locator("#bar-download")).toBeDisabled();
  await expect(page.locator("#bar-save-style")).toBeDisabled();
  await caption.fill("Discard this");
  await page.locator("#bar-cancel").click();
  await cell.fill("9");
  await cell.press("Tab");
  await style.click();
  await expect(colour).toHaveValue("#123456");
  await expect(page.locator("#bar-grid")).not.toBeChecked();
  await expect(page.locator("#bar-point")).toHaveValue("2");
  await expect(caption).toHaveValue("Day 2\nField");
  await expect(note).toHaveValue("Peak · A");
  await expect(page.locator("#bar-ascii")).toBeChecked();
  await expect(page.locator("#bar-preview svg")).toBeVisible();
  expect(await page.locator("#bar-preview").innerHTML()).not.toEqual(first);
  await back.click();
  await page.locator("#chart-add-row").click();
  await expect(style).toHaveText("Style bars…");
  await style.click();
  await expect(page.locator("#bar-point")).toHaveValue("1");
  await expect(caption).toHaveValue("");
  await back.click();
  await page.locator("#chart-forget-bars").click();
  await expect(style).toHaveText("Style bars…");
  await expect(page.locator("#chart-convert")).toBeVisible();
});

test("save and load style separately from live data and reproduce the daily reports drawing", async ({ page }) => {
  const read = name => readFileSync(new URL("../../conformance/app/" + name, import.meta.url));
  const source = read("daily-reports.sbrd");
  const style = read("daily-reports.style.json");
  const expected = JSON.parse(read("chart-cards.json")).find(c => c.name === "daily-reports");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#file").setInputFiles({ name: "reports.sbrd", mimeType: "application/vnd.scribe", buffer: source });
  await expect(page.locator("#name")).toHaveText("reports.sbrd");
  await page.getByRole("button", { name: "Edit", exact: true }).first().click();
  await page.locator("#layers .layer-name").first().click();
  await page.locator("#chart-data-btn").click();
  await page.locator("#chart-style-bars").click();
  const status = page.locator("#bar-style-status");
  const load = buffer => page.locator("#bar-style-file").setInputFiles({
    name: "reports.style.json", mimeType: "application/json", buffer,
  });
  const exportFile = async id => {
    const [file] = await Promise.all([page.waitForEvent("download"), page.locator(id).click()]);
    return readFileSync(await file.path());
  };
  await load(style);
  await expect(status).toContainText("Style loaded");
  await expect(page.locator("#bar-point")).toHaveValue("17");
  await expect(page.locator("#bar-caption")).toHaveValue("Nov 27\nPeak day");
  await expect(page.locator("#bar-annotations input")).toHaveValue("29 reports, Nov. 27");
  await expect(page.locator("#bar-colours input")).toHaveValue("#157d81");
  await expect(page.locator("#bar-legend")).not.toBeChecked();
  await expect(page.locator("#bar-grid")).toBeChecked();
  expect(await exportFile("#bar-save-style")).toEqual(style);
  const before = await page.locator("#bar-preview").innerHTML();
  for (const [invalid, message] of [
    [Buffer.alloc(32769), "32 KiB"],
    [Buffer.from("not JSON"), "valid Scribe"],
    [Buffer.from(JSON.stringify({ ...JSON.parse(style), seriesLengths: [21] })), "same number"],
    [Buffer.from(JSON.stringify({ ...JSON.parse(style), max: 20 })), "all data"],
  ]) {
    await load(invalid);
    await expect(status).toContainText(message);
    expect(await page.locator("#bar-preview").innerHTML()).toEqual(before);
  }
  expect((await exportFile("#bar-download")).toString("hex")).toBe(expected.hex);
  // A slow file read must not overwrite a newer edit in the dialog.
  await page.locator("#bar-style-file").evaluate((input, data) => {
    const file = new File([data], "delayed.json");
    const transfer = new DataTransfer();
    transfer.items.add(file);
    input.files = transfer.files;
    const pending = input.files[0];
    const read = pending.arrayBuffer.bind(pending);
    pending.arrayBuffer = () => new Promise(resolve => {
      window.finishStyleRead = () => resolve(read());
    });
    window.styleRead = input.onchange();
  }, style.toString());
  await page.locator("#bar-max").fill("40");
  await page.evaluate(() => {
    window.finishStyleRead();
    return window.styleRead;
  });
  await expect(page.locator("#bar-max")).toHaveValue("40");
  await expect(page.locator("#bar-style-status")).toBeEmpty();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.locator("#bar-save-style")).toBeInViewport();
  await expect(page.locator("#bar-load-style")).toBeInViewport();
  await load(style);
  await expect(page.locator("#bar-max")).toHaveValue("30");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.locator("#bar-cancel").click();
  await page.locator("#chart-data-close").click();
  expect(await saved(page)).toEqual(source);
});

test("cancelling the Android style save does not report Style saved", async ({ browser }) => {
  const source = readFileSync(new URL("../../conformance/app/daily-reports.sbrd", import.meta.url));
  const context = await browser.newContext({
    userAgent: "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
    viewport: { width: 1440, height: 900 }, serviceWorkers: "block",
  });
  const page = await context.newPage();
  await page.addInitScript(() => {
    window.savedCalls = [];
    window.__TAURI_INTERNALS__ = { invoke: async (cmd, args) => {
      window.savedCalls.push([cmd, args?.name]);
      return window.saveResult;
    } };
  });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#file").setInputFiles({ name: "reports.sbrd", mimeType: "application/vnd.scribe", buffer: source });
  await expect(page.locator("#name")).toHaveText("reports.sbrd");
  await page.getByRole("button", { name: "Edit", exact: true }).first().click();
  await page.locator("#layers .layer-name").first().click();
  await page.locator("#chart-data-btn").click();
  await page.locator("#chart-style-bars").click();
  const status = page.locator("#bar-style-status");
  await page.evaluate(() => { window.saveResult = false; });
  await page.locator("#bar-save-style").click();
  await expect.poll(() => page.evaluate(() => window.savedCalls.filter(c => c[0] === "save_android_document").length)).toBe(1);
  await page.waitForTimeout(200);
  await expect(status).not.toContainText("Style saved");
  await page.evaluate(() => { window.saveResult = true; });
  await page.locator("#bar-save-style").click();
  await expect(status).toHaveText("Style saved.");
  expect(await page.evaluate(() => window.savedCalls.filter(c => c[0] === "save_android_document").length)).toBe(2);
  await context.close();
});
