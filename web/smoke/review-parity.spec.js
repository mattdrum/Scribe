import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

const app = "http://127.0.0.1:4187/";
const card = readFileSync(new URL("./fixtures/christmas-cq-radio.sbrd", import.meta.url));

// Mean absolute difference per channel after both captures are scaled to 640 x 400.
async function meanDiff(page, a, b, region) {
  return page.evaluate(async ({ a, b, region }) => {
    const load = async base64 => {
      const img = new Image();
      img.src = "data:image/png;base64," + base64;
      await img.decode();
      const canvas = document.createElement("canvas");
      canvas.width = 640; canvas.height = 400;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      ctx.drawImage(img, 0, 0, 640, 400);
      const [x, y, w, h] = region;
      return ctx.getImageData(x, y, w, h).data;
    };
    const [p, q] = [await load(a), await load(b)];
    let sum = 0;
    for (let i = 0; i < p.length; i += 4) sum += Math.abs(p[i] - q[i]) + Math.abs(p[i + 1] - q[i + 1]) + Math.abs(p[i + 2] - q[i + 2]);
    return sum / (p.length / 4) / 3;
  }, { a: a.toString("base64"), b: b.toString("base64"), region });
}

test("Review before sending draws an animated, textured card exactly like the viewer's first frame", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto(app);
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await page.locator("#file").setInputFiles({ name: "christmas-cq-radio.sbrd", mimeType: "application/vnd.scribe", buffer: card });
  await expect(page.locator("#meta")).toContainText("Timeline");
  await expect(page.locator("#meta")).toContainText("13.2 s");
  await page.locator("#playback [data-stop]").click();
  const viewer = page.locator("#viewport svg");
  await expect(viewer).toBeVisible();
  const shot = async locator => {
    const box = await locator.boundingBox();
    return page.screenshot({ clip: box });
  };
  const first = await shot(viewer);
  await page.evaluate(() => { location.hash = "#send"; });
  await page.locator("#radio-call").fill("W1AW");
  await page.locator("#radio-send").click();
  const review = page.locator("#review-picture svg");
  await expect(review).toBeVisible();
  const second = await shot(review);
  // Whole picture, then the wood floor and the brick alone.
  for (const region of [[0, 0, 640, 400], [0, 335, 640, 65], [470, 140, 160, 190]]) {
    expect(await meanDiff(page, first, second, region), `region ${region}`).toBeLessThan(4);
  }
  // A paint server is looked up by id; no id may appear twice on the page.
  const duplicates = await page.evaluate(() => {
    const seen = new Set(), dup = [];
    for (const el of document.querySelectorAll("svg [id]")) { if (seen.has(el.id)) dup.push(el.id); seen.add(el.id); }
    return dup;
  });
  expect(duplicates).toEqual([]);
});

test("review keeps the exact byte count of the published demo-signed mesh", async ({ page }) => {
  const name = "W1QTH-signed-mesh.sbrd";
  const mesh = readFileSync(new URL("./fixtures/" + name, import.meta.url));
  await page.goto(app);
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await page.locator("#file").setInputFiles({ name, mimeType: "application/vnd.scribe", buffer: mesh });
  await expect(page.locator("#document-title")).toHaveText(name);
  await page.evaluate(() => { location.hash = "#send"; });
  await page.locator("#radio-call").fill("K2XYZ");
  await page.locator("#radio-send").click();
  await expect(page.locator("#review-source")).toContainText(name);
  await expect(page.locator("#review-info")).toContainText(mesh.length + " bytes");
});
