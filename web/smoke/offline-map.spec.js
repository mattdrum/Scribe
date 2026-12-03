import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import * as core from "../dist/pkg/scribe_preview.js";
import { blankDoc } from "../model.js";

core.initSync({ module: readFileSync(new URL("../dist/pkg/scribe_preview_bg.wasm", import.meta.url)) });
const document = blankDoc(380, 240);
document.chunks[1].ops = [
  ["MAPVIEW", [10, 10], 360, 220, 3600000, -8300000, 3520000, -8200000, 0, 1],
  ["GEOMARK", 3559500, -8255100, 0, "Field net"],
];
const bytes = Buffer.from(core.encode(JSON.stringify(document)));
const openMap = page => page.locator("#file").setInputFiles({
  name: "field-net.sbrd", mimeType: "application/octet-stream", buffer: bytes,
});

async function installed(page) {
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
    if (!navigator.serviceWorker.controller) await new Promise(resolve =>
      navigator.serviceWorker.addEventListener("controllerchange", resolve, { once: true }));
  });
}

test("an installed editor opens its first map offline with boundaries and labels", async ({ page, context }) => {
  await page.goto("/");
  await installed(page);
  await context.setOffline(true);
  await page.reload();
  await expect(page.locator("#bytes")).toContainText("bytes");
  await openMap(page);
  await expect(page.locator("#picture path.map-base-0").first()).toBeAttached();
  await expect(page.locator("#picture path.map-guides-0").first()).toBeAttached();
  // Text is drawn as Hershey strokes. Filled paths are city markers; county/state
  // outlines and the stroked text remain present with an empty offline tile store.
  expect(await page.locator("#picture path.map-guides-0").count()).toBeGreaterThan(15);
  await expect(page.locator(".tileph, .basemap-detail image")).toHaveCount(0);
  expect(await page.evaluate(() => caches.has("scribe-saved-map-detail-v1"))).toBe(false);
  const next = page.waitForEvent("download");
  await page.locator("#save").click();
  expect(readFileSync(await (await next).path())).toEqual(bytes);
});

test("fresh tiles take priority and saved detail survives an offline reload", async ({ page, context }) => {
  const png = readFileSync(new URL("../../app/src-tauri/icons/32x32.png", import.meta.url));
  let fail = false;
  let requests = 0;
  await page.route("https://basemap.nationalmap.gov/**", async route => {
    requests++;
    if (fail) return route.abort();
    return route.fulfill({ contentType: "image/png", body: png, headers: { "Access-Control-Allow-Origin": "*" } });
  });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await openMap(page);
  await expect(page.locator(".basemap-detail image").first()).toBeVisible();
  await installed(page);
  expect(await page.evaluate(() => caches.has("scribe-saved-map-detail-v1"))).toBe(false);
  await page.getByRole("button", { name: "Save this area’s detail offline" }).click();
  await expect(page.locator("#map-detail-status")).toHaveText(/Saved (\d+) of \1 detail tiles/);
  const saved = await page.evaluate(async () => (await (await caches.open("scribe-saved-map-detail-v1")).keys()).length);
  expect(saved).toBeGreaterThan(0);
  await page.reload();
  await expect(page.locator("#bytes")).toContainText("bytes");
  fail = true;
  const before = requests;
  await openMap(page);
  await expect(page.locator(".basemap-detail image")).toHaveCount(saved);
  expect(requests).toBeGreaterThan(before);
  await context.setOffline(true);
  await page.reload();
  await expect(page.locator("#bytes")).toContainText("bytes");
  await openMap(page);
  await expect(page.locator(".basemap-detail image")).toHaveCount(saved);
  await expect(page.locator(".map-guides-0").first()).toBeAttached();
});


test("receiver opens an unseen area offline and keeps its guides through partial tile failure", async ({ page, context }) => {
  const receiver = "http://127.0.0.1:4187/";
  await page.goto(receiver);
  await installed(page);
  await context.setOffline(true);
  await page.reload();
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await openMap(page);
  const guides = page.locator("#viewport .map-guides-0");
  await expect(guides.first()).toBeAttached();
  const count = await guides.count();
  expect(count).toBeGreaterThan(15);
  await expect(page.locator("#viewport .basemap-detail image")).toHaveCount(0);

  let served;
  const png = readFileSync(new URL("../../app/src-tauri/icons/32x32.png", import.meta.url));
  await page.route("https://basemap.nationalmap.gov/**", route => {
    served ??= route.request().url();
    if (route.request().url() !== served) return route.abort();
    return route.fulfill({ contentType: "image/png", body: png, headers: { "Access-Control-Allow-Origin": "*" } });
  });
  await context.setOffline(false);
  await expect(page.locator("#viewport .basemap-detail image")).toHaveCount(1);
  await page.locator("#save-map-area").click();
  await expect(page.locator("#map-detail-status")).toHaveText(/Saved 1 of [2-9]\d* detail tiles/);
  await expect(guides).toHaveCount(count);
  await context.setOffline(true);
  await page.reload();
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await openMap(page);
  await expect(page.locator("#viewport .basemap-detail image")).toHaveCount(1);
  await expect(guides).toHaveCount(count);
});

test("the sender's map label takes precedence over colliding basemap text", async ({page}) => {
  await page.goto("/");
  const plot = ops => {
    const doc = structuredClone(document);
    doc.chunks[1].ops = ops;
    const input = core.encode(JSON.stringify(doc));
    return JSON.parse(core.receiver_view(input, 0, 0, 0, 1)).svg;
  };
  const [map, pin] = document.chunks[1].ops;
  const count = svg => page.evaluate(value =>
    new DOMParser().parseFromString(value, "image/svg+xml").querySelectorAll("path.map-base-0,path.map-guides-0").length, svg);
  const background = await count(plot([map]));
  expect(await count(plot([map, pin]))).toBeLessThan(background);
});

test("a corrupt online tile is refused and the built-in guides remain available", async ({page}) => {
  await page.route("https://basemap.nationalmap.gov/**", route => route.fulfill({
    status: 200, contentType: "image/png", body: Buffer.from([137,80,78,71,0,0,0]),
    headers: {"Access-Control-Allow-Origin": "*"},
  }));
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await openMap(page);
  await expect(page.locator("#map-detail-status")).toContainText("Showing the built-in map");
  await expect(page.locator(".basemap-detail image")).toHaveCount(0);
  await expect(page.locator("#picture path.map-base-0").first()).toBeAttached();
  expect(await page.locator("#picture path.map-guides-0").count()).toBeGreaterThan(15);
  await page.locator("#save-map-area").click();
  await expect(page.locator("#map-detail-status")).toHaveText(/Saved 0 of \d+ detail tiles/);
  const saved = await page.evaluate(async () => (await (await caches.open("scribe-saved-map-detail-v1")).keys()).length);
  expect(saved).toBe(0);
});
