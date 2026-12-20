import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { PREVIEW_BYTES, preparePreview, previewFile, readPreview } from "../dist/file-preview.mjs";
import { MAX_BUNDLE_BYTES } from "../dist/card-bundle.mjs";
import { signed } from "./shared-editor-fixtures.js";

test.use({ serviceWorkers: "block" });
const chart = readFileSync(new URL("../../conformance/app/daily-reports.sbrd", import.meta.url));
const file = name => ({ name, buffer: chart, mimeType: "application/vnd.scribe" });

test("the document, view and inspection share a single UTF-8 byte limit", () => {
  const doc = JSON.stringify({ version: 1, canvas: {} });
  const view = JSON.stringify({ svg: "<svg/>" });
  const account = JSON.stringify({ chunks: [], label: "café" });
  const room = PREVIEW_BYTES - Buffer.byteLength(doc + view + account);
  // Ordinary JSON with trailing whitespace. No large drawing or WASM allocation.
  const core = {
    decode_json: () => doc, edit_admitted: () => false, receiver_view: () => view,
    inspect: () => account + " ".repeat(room),
  };
  const result = preparePreview(core, chart);
  expect(result.doc.byteLength + result.view.byteLength + result.account.byteLength).toBe(PREVIEW_BYTES);
  expect(readPreview(result).account.label).toBe("café");
  const extras = { card: new ArrayBuffer(1), meta: new ArrayBuffer(1) };
  expect(() => readPreview({ ...result, ...extras }, true)).toThrow(/transfer limit/);
  expect(() => readPreview({ ...result, ...extras })).toThrow(/invalid response/);
  expect(() => readPreview({ ...result, card: extras.card }, true)).toThrow(/invalid response/);
  expect(() => readPreview({ ...result, ...extras, meta: new ArrayBuffer(4194305) }, true)).toThrow(/receive limit/);
  core.inspect = () => account + " ".repeat(room + 1);
  expect(() => preparePreview(core, chart)).toThrow(/transfer limit/);
  expect(() => readPreview({ ...result, doc: new ArrayBuffer(result.doc.byteLength + 1) })).toThrow(/transfer limit/);
  expect(() => readPreview({ ...result, view: null })).toThrow(/invalid response/);
  expect(() => preparePreview(core, new Uint8Array(4194305))).toThrow(/receive limit/);
  core.decode_json = () => { throw new WebAssembly.RuntimeError("trap"); };
  expect(() => preparePreview(core, chart)).toThrow(/trap/);
  core.decode_json = () => { throw "rejected"; };
  expect(readPreview(preparePreview(core, chart)).doc.reject).toBe("rejected");
});

test("oversized bundles are refused before creating a worker", async () => {
  const input = { byteLength: MAX_BUNDLE_BYTES + 1 };
  await expect(previewFile(input, new AbortController().signal, undefined, true)).rejects.toThrow(/receive limit/);
});

test("a real worker matches the editor's first frame and leaves the receipt intact", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  const results = await page.evaluate(async cards => {
    const { previewFile } = await import("./file-preview.mjs");
    const core = await (await import("./core.js")).loadCore();
    const checks = [];
    for (const [index, data] of cards.entries()) {
      const source = Uint8Array.from([0, ...data, 0]).subarray(1, data.length + 1);
      const module = index === 0 ? core.compiledModule : undefined;
      const result = await previewFile(source, new AbortController().signal, module);
      const equal = (obj, json) => JSON.stringify(obj) === JSON.stringify(JSON.parse(json));
      checks.push([
        equal(result.doc, core.decode_json(source)),
        result.admitted === core.edit_admitted(source),
        equal(result.view, core.receiver_view(source, 0, 0, 0, 0, 0, false)),
        equal(result.account, core.inspect(source)),
        source.length === data.length && data.every((byte, i) => byte === source[i]),
      ]);
    }
    return checks;
  }, [[...chart], [...signed]]);
  for (const row of results) expect(row).toEqual([true, true, true, true, true]);
});

test("a stalled file cannot replace a previous drawing or win a later open", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  const title = page.locator("#name");
  const previous = await title.textContent();
  const view = page.locator("#view");
  const mode = page.locator("#mode");
  await expect(mode).toBeEnabled();
  await page.evaluate(() => {
    const NativeWorker = window.Worker;
    const nativeTimer = window.setTimeout;
    window.stalled = [];
    window.Worker = class {
      constructor(url, options) {
        if (!url.pathname.endsWith("/file-preview-worker.mjs") || window.retry) {
          return new NativeWorker(url, options);
        }
        window.stalled.push(this);
      }
      postMessage({ input, module, bundle }, transfer) {
        this.bundle = bundle;
        this.compiled = module instanceof WebAssembly.Module;
        this.transferred = transfer.length === 1 && transfer[0] === input.buffer;
      }
      terminate() { this.stopped = true; }
    };
    window.setTimeout = (callback, ms, ...args) => {
      if (ms === 30000 && window.stalled.length && !window.retry) {
        window.expire = callback;
        return nativeTimer(callback, ms, ...args);
      }
      return nativeTimer(callback, ms, ...args);
    };
  });
  const open = name => page.locator("#file").setInputFiles(file(name));
  await open("stalled.sbrd");
  await page.waitForFunction(() => window.stalled[0]?.transferred);
  await expect(view).toHaveAttribute("aria-busy", "true");
  await expect(mode).toBeDisabled();
  await expect(page.locator("#status")).toHaveText("Opening drawing…");
  expect(await page.evaluate(() => window.stalled[0].compiled)).toBe(true);
  await page.evaluate(() => window.expire());
  await expect(page.locator("#status")).toContainText("timed out");
  await expect(title).toHaveText(previous);
  await expect(view).toHaveAttribute("aria-busy", "false");
  await expect(mode).toBeEnabled();
  expect(await page.evaluate(() => window.stalled[0].stopped)).toBe(true);
  await open("superseded.scribe-bundle");
  await page.waitForFunction(() => window.stalled[1]?.transferred);
  expect(await page.evaluate(() => window.stalled[1].bundle)).toBe(true);
  const requests = [];
  page.on("request", request => {
    if (request.url().includes("scribe_preview_bg.wasm")) requests.push(request.url());
  });
  await page.evaluate(() => { window.retry = true; });
  await open("current.sbrd");
  await expect(title).toHaveText("current.sbrd");
  expect(await page.evaluate(() => window.stalled[1].stopped)).toBe(true);
  await page.evaluate(() => window.stalled[1].onmessage({ data: { error: "failed" } }));
  await expect(page.locator("#status")).not.toContainText("Could not prepare");
  await expect(title).toHaveText("current.sbrd");
  expect(requests).toEqual([]);

  await page.evaluate(() => { window.retry = false; });
  await open("error.sbrd");
  await page.waitForFunction(() => window.stalled[2]?.transferred);
  await page.evaluate(() => window.stalled[2].onmessageerror());
  await expect(page.locator("#status")).toContainText("Could not prepare");
  expect(await page.evaluate(() => window.stalled[2].stopped)).toBe(true);
  await expect(title).toHaveText("current.sbrd");

  await open("pending.sbrd");
  await page.waitForFunction(() => window.stalled[3]?.transferred);
  await page.locator("#new").click();
  await expect(title).toHaveText("new drawing");
  expect(await page.evaluate(() => window.stalled[3].stopped)).toBe(true);
});

test("cancelling the replace prompt keeps a file load that is still in flight", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
  const { pickTool } = await import("./tool-helper.mjs");
  await pickTool(page, "rect");
  await page.locator("#view").dragTo(page.locator("#view"), { sourcePosition: { x: 100, y: 100 }, targetPosition: { x: 260, y: 200 } });
  await page.evaluate(() => {
    const NativeWorker = window.Worker;
    window.stalled = [];
    window.Worker = class {
      constructor(url, options) {
        if (!url.pathname.endsWith("/file-preview-worker.mjs") || window.release) return new NativeWorker(url, options);
        window.stalled.push(this);
      }
      postMessage({ input }, transfer) { this.transferred = transfer.length === 1 && transfer[0] === input.buffer; }
      terminate() { this.stopped = true; }
    };
  });
  const dlg = page.locator("#replace-dialog");
  const open = name => page.locator("#file").setInputFiles(file(name));
  await open("first.sbrd");
  await expect(dlg).toBeVisible();
  await dlg.getByRole("button", { name: "Don’t save" }).click();
  await page.waitForFunction(() => window.stalled[0]?.transferred);
  await expect(page.locator("#view")).toHaveAttribute("aria-busy", "true");

  await open("second.sbrd");
  await expect(dlg).toBeVisible();
  await dlg.getByRole("button", { name: "Cancel" }).click();
  await expect(dlg).toBeHidden();
  expect(await page.evaluate(() => window.stalled[0].stopped ?? false)).toBe(false);
  expect(await page.evaluate(() => window.stalled.length)).toBe(1);
  await expect(page.locator("#view")).toHaveAttribute("aria-busy", "true");

  // Confirming a later replace still cancels the older load and opens the new file.
  await open("third.sbrd");
  await expect(dlg).toBeVisible();
  await page.evaluate(() => { window.release = true; });
  await dlg.getByRole("button", { name: "Don’t save" }).click();
  await expect(page.locator("#name")).toHaveText("third.sbrd");
  expect(await page.evaluate(() => window.stalled[0].stopped)).toBe(true);
});

async function designerWithRectangle(page) {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
  const { pickTool } = await import("./tool-helper.mjs");
  await pickTool(page, "rect");
  await page.locator("#view").dragTo(page.locator("#view"), { sourcePosition: { x: 100, y: 100 }, targetPosition: { x: 260, y: 200 } });
  await expect(page.locator("#layers")).toContainText("Rectangle");
}

async function holdRequests(page, pattern) {
  const held = [];
  await page.route(pattern, route => { held.push(route); });
  return held;
}

async function openGalleryExample(page) {
  await page.getByRole("button", { name: "Insert" }).or(page.locator(".mb-menu > summary", { hasText: "Insert" })).first().click();
  await page.locator('[data-lib-jump="examples"]').first().click();
  const library = page.locator("#examples-library");
  if (!(await library.evaluate(el => el.open))) await library.locator("summary").click();
  await page.locator("#examples-list button").first().click();
}

test("a delayed gallery example does not overwrite edits made while it downloads", async ({ page }) => {
  await designerWithRectangle(page);
  const held = await holdRequests(page, "**/examples/*/*.sbrd*");
  const name = await page.locator("#name").textContent();
  await openGalleryExample(page);
  const dlg = page.locator("#replace-dialog");
  if (await dlg.isVisible()) await dlg.getByRole("button", { name: "Don’t save" }).click();
  await expect.poll(() => held.length).toBe(1);
  // Edit the current drawing while the example is still downloading.
  const { pickTool } = await import("./tool-helper.mjs");
  await pickTool(page, "rect");
  await page.locator("#view").dragTo(page.locator("#view"), { sourcePosition: { x: 300, y: 300 }, targetPosition: { x: 420, y: 380 } });
  await expect(page.locator("#layers .layer-row")).toHaveCount(2);
  await held[0].continue();
  await page.waitForTimeout(500);
  await expect(page.locator("#name")).toHaveText(name);
  await expect(page.locator("#layers .layer-row")).toHaveCount(2);
});

test("a delayed gallery example does not supersede a newer file open", async ({ page }) => {
  await designerWithRectangle(page);
  const held = await holdRequests(page, "**/examples/*/*.sbrd*");
  await openGalleryExample(page);
  const dlg = page.locator("#replace-dialog");
  if (await dlg.isVisible()) await dlg.getByRole("button", { name: "Don’t save" }).click();
  await expect.poll(() => held.length).toBe(1);
  await page.locator("#file").setInputFiles(file("newer.sbrd"));
  if (await dlg.isVisible()) await dlg.getByRole("button", { name: "Don’t save" }).click();
  await expect(page.locator("#name")).toHaveText("newer.sbrd");
  await held[0].continue().catch(() => {});
  await page.waitForTimeout(500);
  await expect(page.locator("#name")).toHaveText("newer.sbrd");
});

test("a delayed sample does not overwrite edits made while it downloads", async ({ page }) => {
  await designerWithRectangle(page);
  const held = await holdRequests(page, "**/samples/*.sbrd*");
  const name = await page.locator("#name").textContent();
  await page.locator("#samples button").first().click();
  const dlg = page.locator("#replace-dialog");
  if (await dlg.isVisible()) await dlg.getByRole("button", { name: "Don’t save" }).click();
  await expect.poll(() => held.length).toBe(1);
  const { pickTool } = await import("./tool-helper.mjs");
  await pickTool(page, "rect");
  await page.locator("#view").dragTo(page.locator("#view"), { sourcePosition: { x: 300, y: 300 }, targetPosition: { x: 420, y: 380 } });
  await expect(page.locator("#layers .layer-row")).toHaveCount(2);
  await held[0].continue();
  await page.waitForTimeout(500);
  await expect(page.locator("#name")).toHaveText(name);
  await expect(page.locator("#layers .layer-row")).toHaveCount(2);
});
