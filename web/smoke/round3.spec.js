import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { pickTool } from "./tool-helper.mjs";

// Round-3 tester findings on r3, plus snap-to-pins.
test.use({ serviceWorkers: "block" });

async function blank(page, w = 1280, h = 800) {
  await page.setViewportSize({ width: w, height: h });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}
// Canvas-unit to screen mapping (page is 800 × 500 units).
async function mapper(page) {
  const pic = await page.locator("#picture svg").boundingBox();
  const k = pic.width / 800;
  return (x, y) => [pic.x + x * k, pic.y + y * k];
}
const layers = page => page.locator("#layers");
const clickAt = async (page, x, y) => { const m = await mapper(page); await page.mouse.click(...m(x, y)); };
const pressed = (page, tool) => page.locator(`#tools [data-tool="${tool}"]`).getAttribute("aria-pressed");

// ---- Major 1: cancelling Save as new keeps the card dirty ----
for (const mode of ["abort", "nothing"]) {
  test(`cancelling Save as new (${mode}) leaves the card unsaved and shows no success`, async ({ page }) => {
    await page.addInitScript(mode => {
      window.showSaveFilePicker = async () => {
        if (mode === "abort") throw new DOMException("The user aborted a request.", "AbortError");
        return null;
      };
    }, mode);
    await blank(page);
    await pickTool(page, "rect");
    const m = await mapper(page);
    await page.mouse.move(...m(100, 100)); await page.mouse.down(); await page.mouse.move(...m(260, 200), { steps: 3 }); await page.mouse.up();
    await page.locator("#menubar summary", { hasText: "File" }).click();
    await page.locator('#menubar [data-cmd="save-new"]').click();
    await page.waitForTimeout(300);
    await expect(page.locator("#status")).not.toContainText("Saved");
    await page.locator(".lib-tabs button", { hasText: "Samples" }).click();
    await page.locator("#samples button").first().click();
    await expect(page.locator("#replace-dialog")).toBeVisible();
  });
}

test("a completed Save as new through the save dialog marks the card saved", async ({ page }) => {
  await page.addInitScript(() => {
    window.__written = 0;
    window.showSaveFilePicker = async () => ({
      createWritable: async () => ({ write: async b => { window.__written = b.byteLength ?? b.length; }, close: async () => {} }),
    });
  });
  await blank(page);
  await pickTool(page, "rect");
  const m = await mapper(page);
  await page.mouse.move(...m(100, 100)); await page.mouse.down(); await page.mouse.move(...m(260, 200), { steps: 3 }); await page.mouse.up();
  await page.locator("#save-new").click();
  await expect(page.locator("#status")).toContainText("Saved");
  expect(await page.evaluate(() => window.__written)).toBeGreaterThan(0);
  await page.locator(".lib-tabs button", { hasText: "Samples" }).click();
  await page.locator("#samples button").first().click();
  await expect(page.locator("#replace-dialog")).toBeHidden();
});

// ---- Major 2: the Label field edits the just-placed text ----
test("with the Text tool still on, editing Label changes the text just placed", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await page.locator("#label").fill("73");
  await clickAt(page, 150, 150);
  await expect(layers(page)).toContainText("Text: 73");
  await page.locator("#label").fill("99");
  await page.locator("#label").press("Tab");
  await expect(layers(page)).toContainText("Text: 99");
  expect(await pressed(page, "text")).toBe("true");
});

// ---- Major 3: rubber-band preview for Polyline and Map path ----
for (const tool of ["polyline", "path"]) {
  test(`${tool}: points so far and a segment to the cursor show before Finish`, async ({ page }) => {
    await blank(page);
    await pickTool(page, tool);
    await clickAt(page, 100, 100);
    await clickAt(page, 200, 150);
    const m = await mapper(page);
    await page.mouse.move(...m(260, 80));
    await expect(page.locator("#overlay .rubber-path")).toHaveCount(1);
    await expect(page.locator("#overlay .rubber-seg")).toHaveCount(1);
    await page.keyboard.press("Escape");
    await expect(page.locator("#overlay .rubber-path")).toHaveCount(0);
  });
}

// ---- Major 4: Card details from the menu is usable ----
test("Card details opened from the File menu is visible and scrollable at 1280×800", async ({ page }) => {
  await blank(page);
  await page.locator("#menubar summary", { hasText: "File" }).click();
  await page.locator('#menubar [data-panel="card-details"]').click();
  const d = page.locator("#card-details");
  await expect(d).toBeVisible();
  const r = await d.boundingBox();
  const dock = await page.locator("aside.dock").boundingBox();
  expect(r.height).toBeGreaterThan(200);
  expect(r.y).toBeGreaterThanOrEqual(dock.y - 1);
  expect(r.y).toBeLessThan(dock.y + dock.height);
  await expect(d.locator("#save-new")).toBeInViewport();
  // The dock itself scrolls, so the rest of the panel can be reached.
  const scroll = await page.locator("aside.dock").evaluate(e => [getComputedStyle(e).overflowY, e.scrollHeight > e.clientHeight]);
  expect(["auto", "scroll"]).toContain(scroll[0]);
});

// ---- Minor: schematic part tool stays on ----
test("the schematic part tool stays on after placing a part until Escape", async ({ page }) => {
  await blank(page);
  await page.getByRole("button", { name: "Library section: schematic parts" }).click();
  await page.getByText("Semiconductors", { exact: true }).click();
  await page.locator('.lib-item[title="led · Library 9"]:visible').first().click();
  await clickAt(page, 150, 150);
  await clickAt(page, 350, 150);
  await expect(layers(page)).toContainText("Schematic");
  const tree = await page.locator("#tree").textContent();
  expect(tree).toMatch(/D2|2 parts/);
  await page.keyboard.press("Escape");
});

// ---- Minor: corner resize anchors the opposite corner ----
for (const tool of ["select", "rect"]) {
  test(`corner resize with the ${tool} tool anchors the opposite corner`, async ({ page }) => {
    await blank(page);
    await pickTool(page, "rect");
    const m = await mapper(page);
    await page.mouse.move(...m(100, 100)); await page.mouse.down(); await page.mouse.move(...m(200, 180), { steps: 4 }); await page.mouse.up();
    if (tool === "select") { await page.keyboard.press("Escape"); await clickAt(page, 150, 140); }
    const h = async name => { const b = await page.locator(`#overlay .handle[data-handle="${name}"]`).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
    const nw0 = await h("nw"), se0 = await h("se");
    await page.mouse.move(...se0); await page.mouse.down(); await page.mouse.move(se0[0] + 60, se0[1] + 30, { steps: 4 }); await page.mouse.up();
    const nw1 = await h("nw"), se1 = await h("se");
    expect(Math.abs(nw1[0] - nw0[0])).toBeLessThan(2);
    expect(Math.abs(nw1[1] - nw0[1])).toBeLessThan(2);
    expect(se1[0] - se0[0]).toBeGreaterThan(40);
  });
}

// ---- Minor: table cell editor contrast ----
test("the table cell editor has dark text on a light background", async ({ page }) => {
  await blank(page);
  await pickTool(page, "table");
  const m = await mapper(page);
  await page.mouse.move(...m(100, 100)); await page.mouse.down(); await page.mouse.move(...m(400, 250), { steps: 4 }); await page.mouse.up();
  await page.mouse.dblclick(...m(150, 125));
  const ed = page.locator("#cell-editor");
  if (!(await ed.count())) { await page.keyboard.type("a"); }
  await expect(ed).toBeVisible();
  const c = await ed.evaluate(e => { const s = getComputedStyle(e); return [s.color, s.backgroundColor]; });
  const lum = s => { const [r, g, b] = s.match(/\d+/g).map(Number); return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255; };
  const [hi, lo] = [lum(c[0]), lum(c[1])].sort((a, b) => b - a);
  expect(lum(c[1])).toBeGreaterThan(lum(c[0]));
  expect((hi + 0.05) / (lo + 0.05)).toBeGreaterThan(7);
});

// ---- Minor: fixed toolbar height ----
for (const width of [1280, 1024]) {
  test(`the options bar keeps one height for every tool, including Pin and Map path, at ${width}`, async ({ page }) => {
    await blank(page, width, 800);
    const heights = {};
    for (const tool of ["select", "rect", "pin", "path", "polyline", "text", "line"]) {
      await pickTool(page, tool);
      if (tool !== "select") await clickAt(page, 150, 120);
      heights[tool] = await page.evaluate(() => [Math.round(document.querySelector("#draw-panel").getBoundingClientRect().height), Math.round(document.querySelector("#picture svg").getBoundingClientRect().y)].join("/"));
      await page.keyboard.press("Escape"); await page.keyboard.press("Escape");
    }
    expect(new Set(Object.values(heights)).size, JSON.stringify(heights)).toBe(1);
    // Pin and Map path controls, and the tool hint, are not clipped by the bar.
    for (const tool of ["pin", "path"]) {
      await pickTool(page, tool);
      await clickAt(page, 150, 120);
      const clipped = await page.evaluate(() => {
        const bar = document.querySelector("#draw-panel"), br = bar.getBoundingClientRect();
        const items = [...bar.querySelectorAll("input, select, button, #tool-hint")].filter(e => e.checkVisibility({ checkVisibilityCSS: true }) && !e.closest("#help") && !e.closest("details:not([open])") && !(e.id === "tool-hint" && !e.textContent.trim()));
        return items.filter(e => { const r = e.getBoundingClientRect(); return r.bottom > br.bottom + 1 || r.top < br.top - 1; }).map(e => e.id || e.className);
      });
      expect(clipped, `${tool} at ${width}`).toEqual([]);
    }
  });
}

// ---- Minor: double-click finishes Polyline and Map path ----
for (const tool of ["polyline", "path"]) {
  test(`double-click finishes a ${tool} without adding an extra point`, async ({ page }) => {
    await blank(page);
    await pickTool(page, tool);
    await clickAt(page, 100, 100);
    await clickAt(page, 200, 150);
    const m = await mapper(page);
    await page.mouse.dblclick(...m(260, 80));
    await expect(page.locator("#status")).toContainText("Edited");
    await expect(page.locator("#tree")).toContainText(tool === "path" ? "GEOPATH" : "POLYLINE");
    if (tool === "polyline") await expect(page.locator("#tree")).toContainText("3 pts");
    else {
      // GEOPATH rows show no point count: read the saved file.
      const pending = page.waitForEvent("download");
      await page.locator("#save").click();
      const bytes = [...readFileSync(await (await pending).path())];
      const doc = await page.evaluate(async b => { const core = await import("./pkg/scribe_preview.js"); await core.default(); return JSON.parse(core.decode_json(new Uint8Array(b))); }, bytes);
      const flat = [];
      const collect = ops => { for (const o of ops) { flat.push(o); for (const a of o.slice(1)) if (Array.isArray(a) && a.length && Array.isArray(a[0]) === false && typeof a[0] === "string") collect([a]); } };
      collect(doc.chunks.find(c => c.type === "D").ops);
      const geo = flat.find(o => o[0] === "GEOPATH");
      expect(geo[2][1]).toHaveLength(3);
    }
    await expect(page.locator("#overlay .rubber-path")).toHaveCount(0);
  });
}

// ---- Minor: LED vs Zener ----
test("LED arrows and the Zener bent bar are larger than before and the parts render differently", async ({ page }) => {
  const parts = JSON.parse(readFileSync(new URL("../../app/core/assets/schem.json", import.meta.url), "utf8"));
  const body = name => parts.find(p => p.name === name).styles.ieee.null;
  const reach = ops => Math.min(...ops.flatMap(o => (o[1] && typeof o[1][0] === "number" ? [o[1][1]] : Array.isArray(o[1]) ? o[1].map(q => q[1]) : [])));
  expect(body("led").box[1]).toBeLessThanOrEqual(-25);
  expect(reach(body("led").ops)).toBeLessThanOrEqual(-25);
  expect(body("zener").box[3]).toBeGreaterThanOrEqual(16);
  expect(body("zener").ops.some(o => o[0] === "POLYLINE" && o[1].at(-1)[0] >= 16)).toBe(true);
  await blank(page);
  await page.getByRole("button", { name: "Library section: schematic parts" }).click();
  await page.getByText("Semiconductors", { exact: true }).click();
  const view = page.locator("#view");
  await page.locator('.lib-item[title="led · Library 9"]:visible').first().dragTo(view, { targetPosition: { x: 150, y: 150 } });
  const led = await page.locator("#picture svg").innerHTML();
  await page.keyboard.press("Control+z");
  await page.locator('.lib-item[title="zener · Library 9"]:visible').first().dragTo(view, { targetPosition: { x: 150, y: 150 } });
  expect(await page.locator("#picture svg").innerHTML()).not.toBe(led);
});

// ---- Snap to pins ----
test("Pins snap: on by default, Path points land on a pin's tip, Alt bypasses", async ({ page }) => {
  await blank(page);
  const pinsBtn = page.locator('#snap-strip button[aria-label="Snap: Pins"]');
  if (await pinsBtn.isVisible()) await expect(pinsBtn).toHaveAttribute("aria-pressed", "true");
  else {
    await page.locator("#snap-strip .snap-more").click();
    await expect(page.locator(".snap-pop label").filter({ hasText: "Pins" }).locator("input")).toBeChecked();
    await page.keyboard.press("Escape");
  }
  // Grid off so only the pin can pull the cursor.
  const grid = page.locator('#snap-strip button[aria-label="Snap: Grid"]');
  if ((await grid.getAttribute("aria-pressed")) === "true") await grid.click();
  const m = await mapper(page);
  await pickTool(page, "pin");
  await page.keyboard.down("Alt");
  await page.mouse.click(...m(203, 157));
  await page.keyboard.up("Alt");
  await page.keyboard.press("Escape");
  await pickTool(page, "path");
  await page.mouse.click(...m(120, 300));
  const readout = () => page.locator("#coord-text").textContent();
  const near = [];
  for (const [dx, dy] of [[4, 3], [-3, 4]]) {
    await page.mouse.move(...m(203 + dx, 157 + dy));
    await expect(page.locator("#overlay .snap-marker").first()).toBeVisible();
    near.push((await readout()).match(/X (\d+) · Y (\d+)/).slice(1).join(","));
  }
  expect(near[0]).toBe(near[1]);
  // Alt: the cursor is not pulled, so the two positions differ.
  await page.keyboard.down("Alt");
  const free = [];
  for (const [dx, dy] of [[4, 3], [-3, 4]]) {
    await page.mouse.move(...m(203 + dx, 157 + dy));
    free.push((await readout()).match(/X (\d+) · Y (\d+)/).slice(1).join(","));
  }
  await page.keyboard.up("Alt");
  expect(free[0]).not.toBe(free[1]);
  await expect(page.locator("#overlay .snap-marker")).toHaveCount(0);
  // Finish a route that starts on the pin: its first point is the pin's tip.
  await page.mouse.move(...m(207, 160));
  await page.mouse.click(...m(207, 160));
  await page.mouse.dblclick(...m(400, 300));
  await expect(page.locator("#tree")).toContainText("GEOPATH");
});
