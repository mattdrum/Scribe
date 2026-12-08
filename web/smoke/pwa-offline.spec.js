import { test, expect } from "@playwright/test";
import { readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

// The public web editor on GitHub Pages is an installable, offline PWA, so an
// iPhone can add it to the home screen and use it with no connection.
const dist = fileURLToPath(new URL("../dist/", import.meta.url));

function shippedFiles(dir = dist) {
  const out = [];
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) out.push(...shippedFiles(path));
    else out.push(relative(dist, path));
  }
  return out;
}

async function controlled(page) {
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
    if (!navigator.serviceWorker.controller) await new Promise(resolve =>
      navigator.serviceWorker.addEventListener("controllerchange", resolve, { once: true }));
  });
}

async function cachedPaths(page) {
  return page.evaluate(async () => {
    const out = [];
    for (const key of await caches.keys()) {
      if (!key.startsWith("scribe-editor-")) continue;
      for (const request of await (await caches.open(key)).keys()) out.push(new URL(request.url).pathname);
    }
    return out;
  });
}

test("the web editor is installable: manifest, PNG icons and iPhone home-screen tags", async ({ page }) => {
  await page.goto("./");
  const manifestHref = await page.locator('link[rel="manifest"]').getAttribute("href");
  const manifest = await (await page.request.get(new URL(manifestHref, page.url()).href)).json();
  expect(manifest.display).toBe("standalone");
  expect(manifest.start_url).toBe("./");
  expect(manifest.scope).toBe("./");
  for (const size of ["192x192", "512x512"]) {
    expect(manifest.icons.some(icon => icon.sizes === size && icon.type === "image/png")).toBe(true);
  }
  await expect(page.locator('meta[name="apple-mobile-web-app-capable"]')).toHaveAttribute("content", "yes");
  await expect(page.locator('link[rel="apple-touch-icon"]')).toHaveAttribute("href", "apple-touch-icon.png");
});

test("the service worker precaches every shipped editor asset", async ({ page }) => {
  await page.goto("./");
  await controlled(page);
  const scope = new URL("./", page.url()).pathname;
  const cached = new Set((await cachedPaths(page)).map(path => path.slice(scope.length)));
  // size.json is a build report and sw.js updates itself; neither is needed offline.
  const missing = shippedFiles().filter(name => !["size.json", "sw.js"].includes(name) && !cached.has(name));
  expect(missing).toEqual([]);
});

test("the installed editor reloads and reads its samples offline", async ({ page, context, baseURL }) => {
  const origin = new URL(baseURL).origin;
  const external = [];
  page.on("request", request => {
    const url = new URL(request.url());
    if (url.protocol.startsWith("http") && url.origin !== origin) external.push(request.url());
  });
  await page.goto("./");
  await controlled(page);
  await context.setOffline(true);
  try {
    const failed = [];
    page.on("requestfailed", request => failed.push(request.url()));
    await page.reload();
    await expect(page.locator("#bytes")).toContainText("bytes");
    expect(await page.evaluate(() => Boolean(navigator.serviceWorker.controller))).toBe(true);
    const catalog = await page.evaluate(async () => (await fetch("./samples/catalog.json")).json());
    expect(catalog.length).toBeGreaterThan(0);
    const sample = await page.evaluate(async file => (await fetch("./" + file)).status, catalog[0].file);
    expect(sample).toBe(200);
    expect(failed).toEqual([]);
    expect(external).toEqual([]);
  } finally {
    await context.setOffline(false);
  }
});

test.describe("workspace app served in a browser", () => {
  test.use({ baseURL: process.env.SCRIBE_WORKSPACE_URL || "http://127.0.0.1:4187/" });

  test("the workspace is installable and reloads offline with its core and examples", async ({ page, context }) => {
    await page.goto("./");
    const manifestHref = await page.locator('link[rel="manifest"]').getAttribute("href");
    const manifest = await (await page.request.get(new URL(manifestHref, page.url()).href)).json();
    expect(manifest.display).toBe("standalone");
    expect(manifest.icons.some(icon => icon.sizes === "192x192" && icon.type === "image/png")).toBe(true);
    await expect(page.locator('meta[name="apple-mobile-web-app-capable"]')).toHaveAttribute("content", "yes");
    await controlled(page);
    await context.setOffline(true);
    try {
      const failed = [];
      page.on("requestfailed", request => failed.push(request.url()));
      await page.reload();
      await page.waitForLoadState("load");
      expect(await page.evaluate(() => Boolean(navigator.serviceWorker.controller))).toBe(true);
      for (const asset of ["./scribe_core.wasm", "./examples/catalog.json", "./apple-touch-icon.png"]) {
        expect(await page.evaluate(async url => (await fetch(url)).status, asset), asset).toBe(200);
      }
      expect(failed).toEqual([]);
    } finally {
      await context.setOffline(false);
    }
  });
});
