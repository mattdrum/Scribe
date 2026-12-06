import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

const fixture = readFileSync(new URL("../../scribe/samples/p2/map_overlay.sbrd", import.meta.url));
const tile = readFileSync(new URL("../../app/src-tauri/icons/32x32.png", import.meta.url));

for (const [name, url, stage, svgButton, pngButton, saveButton] of [
  ["installed", "http://127.0.0.1:4187", "#stage", "#svg", "#png", "#save"],
  ["Pages", "/", "#view", "#export-svg", "#export-png", "#save"],
]) {
  test(`${name}: receiver tiles have out-of-card attribution only when displayed or exported`, async ({ page }) => {
    let available = true;
    await page.route(/https:\/\/(basemap\.nationalmap\.gov|tile\.openstreetmap\.org|[^/]*\.tile\.opentopomap\.org)\//,
      route => {
        if (!available || route.request().url().includes("nationalmap")) return route.abort();
        return route.fulfill({ contentType: "image/png", body: tile, headers: { "Access-Control-Allow-Origin": "*" } });
      });
    await page.goto(url);
    if (name === "installed") {
      await expect(page.locator("#ex-grid .preview-held")).toHaveCount(4);
      await expect(page.locator("#ex-grid .preview-held").first()).toHaveText("Preview held");
      await expect.poll(() => page.evaluate(async () => {
        const registration = await navigator.serviceWorker.getRegistration();
        if (!registration?.active) return false;
        const cache = await caches.open("scribe-viewer-v16");
        const base = "examples/map_sar/";
        return !!await cache.match(base + "map_sar.sbrd") && !await cache.match(base + "thumb.png");
      })).toBe(true);
    }
    await page.locator("#file").setInputFiles({ name: "exercise.sbrd", mimeType: "application/octet-stream", buffer: fixture });
    const footer = page.locator("#live-map-credit");
    await expect(page.locator("#basemap")).toBeVisible();
    await expect(footer).toBeHidden();
    const get = async selector => {
      const waiting = page.waitForEvent("download");
      await page.locator(selector).click();
      return readFileSync(await (await waiting).path());
    };
    const card = page.locator(`${stage} .basemap-detail image`);
    for (const [provider, text] of [["osm", "OpenStreetMap"], ["opentopomap", "OpenTopoMap"]]) {
      await page.locator("#basemap").selectOption(provider);
      await expect(card.first()).toBeAttached();
      await expect(footer).toContainText(text);
      for (const [width,height] of [[1270,780],[390,710],[320,640]]) {
        await page.setViewportSize({width,height});
        const box = await footer.evaluate((node, stage) => {
          const r = node.getBoundingClientRect(), body = document.body.getBoundingClientRect();
          const text = document.createRange();
          text.selectNodeContents(node);
          const lines = [...text.getClientRects()];
          return { outside: !document.querySelector(stage)?.contains(node),
            fixed: getComputedStyle(node).position === "fixed",
            bodyClipped: getComputedStyle(document.body).overflowY === "auto",
            bodyBottom: body.bottom, top: r.top, bottom: r.bottom, right: r.right,
            oneLine: lines.length === 1 && lines[0].left >= r.left && lines[0].right <= r.right,
            hit: document.elementFromPoint(r.right - 10, r.bottom - 10) === node };
        }, stage);
        expect(box).toMatchObject({outside:true,fixed:true,bodyClipped:true,oneLine:true,hit:true});
        expect(box.bottom).toBeCloseTo(height,0);
        expect(box.right).toBeCloseTo(width,0);
        expect(box.bodyBottom).toBeCloseTo(box.top,0);
      }
      await page.setViewportSize({width:1270,height:780});
      const svg = (await get(svgButton)).toString("utf8");
      expect(svg).toContain('id="map-attribution-footer"');
      expect(svg).toContain('id="map-attribution"');
      expect(svg).toContain(text);
      expect(svg).toContain("data:image/png;base64");
      const png = await get(pngButton);
      expect(png.subarray(12, 16).toString()).toBe("IHDR");
      if (provider === "osm") expect(png.readUInt32BE(16)).toBe(320);
      expect(png.readUInt32BE(20)).toBe(284); // original 256 pixels plus a 28 px page footer
      expect(png.includes(Buffer.from("iTXtAttribution"))).toBe(true);
      expect(png.includes(Buffer.from(text))).toBe(true);
      await page.locator("#credit-free").check();
      const noCredit = (await get(svgButton)).toString("utf8");
      expect(noCredit).not.toContain("map-attribution-footer");
      expect(noCredit).not.toContain("basemap-detail");
      const compactPng = await get(pngButton);
      expect(compactPng.readUInt32BE(16)).toBe(320);
      expect(compactPng.readUInt32BE(20)).toBe(256);
      expect(compactPng.includes(Buffer.from("iTXtAttribution"))).toBe(false);
      await expect(footer).toContainText(text); // the control only affects exports
      await page.locator("#credit-free").uncheck();
    }
    expect(await get(saveButton)).toEqual(fixture);
    await page.locator("#basemap").selectOption("bundled");
    await expect(card).toHaveCount(0);
    await expect(footer).toBeHidden();
    available = false;
    await page.locator("#basemap").selectOption("usgs-topo");
    await expect(footer).toBeHidden();
  });
}
