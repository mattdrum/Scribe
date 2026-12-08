import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { pickTool } from "./tool-helper.mjs";

// Step 4: missing mouse tools (coverage matrix: ops reachable only through Add any command).
test.use({ serviceWorkers: "block" });

async function blank(page) {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}
async function mapper(page) {
  const pic = await page.locator("#picture svg").boundingBox();
  const k = pic.width / 800;
  return (x, y) => [pic.x + x * k, pic.y + y * k];
}
async function savedOps(page) {
  const pending = page.waitForEvent("download");
  await page.locator("#save").click();
  const bytes = [...readFileSync(await (await pending).path())];
  const doc = await page.evaluate(async b => { const core = await import("./pkg/scribe_preview.js"); await core.default(); return JSON.parse(core.decode_json(new Uint8Array(b))); }, bytes);
  const flat = [];
  const walk = ops => { for (const o of ops) { flat.push(o); for (const a of o.slice(1)) if (Array.isArray(a) && Array.isArray(a[0])) walk(a); } };
  for (const c of doc.chunks) if (Array.isArray(c.ops)) walk(c.ops);
  return flat;
}

test("Pie tool: three taps (centre, start, end) place a filled PIE wedge", async ({ page }) => {
  await blank(page);
  await pickTool(page, "pie");
  await expect(page.locator("#tool-hint")).toContainText("Pie · Tap the centre");
  const m = await mapper(page);
  await page.mouse.click(...m(300, 250));
  await expect(page.locator("#tool-hint")).toContainText("start");
  await page.mouse.click(...m(380, 250));
  await page.mouse.click(...m(300, 170));
  await expect(page.locator("#status")).toContainText("Edited");
  const ops = await savedOps(page);
  const pie = ops.find(o => o[0] === "PIE");
  expect(pie, JSON.stringify(ops)).toBeTruthy();
  // Radius 80; start pointing right (0); sweep of three quarters of a turn (768/1024), as the Arc tool computes it.
  expect(pie.slice(2)).toEqual([80, 0, 768]);
  const fill = ops.find(o => o[0] === "FILL");
  expect(fill[1]).not.toBe(0);
});

test("Pie tool sits in the Lines and curves flyout next to Arc", async ({ page }) => {
  await blank(page);
  const toggle = page.locator('#tools .tool-group:has([data-tool="arc"]) .flyout-toggle');
  if (!(await page.locator('#tools [data-tool="pie"]').isVisible())) await toggle.click();
  const order = await page.locator('#tools .tool-group:has([data-tool="arc"]) [data-tool]').evaluateAll(els => els.map(e => e.dataset.tool));
  expect(order.indexOf("pie")).toBe(order.indexOf("arc") + 1);
});

test("Clip rectangle tool: drag over an object wraps it in a PUSH … POP group starting with CLIPRECT", async ({ page }) => {
  await blank(page);
  const m = await mapper(page);
  const drag = async (a, b) => { await page.mouse.move(...m(...a)); await page.mouse.down(); await page.mouse.move(...m(...b), { steps: 5 }); await page.mouse.up(); };
  await pickTool(page, "ellipse");
  await drag([250, 200], [550, 350]);
  await pickTool(page, "select");
  await page.keyboard.press("Escape");
  await pickTool(page, "clip");
  await drag([300, 150], [500, 400]);
  await expect(page.locator("#status")).toContainText("Edited");
  const ops = await savedOps(page);
  const at = ops.findIndex(o => o[0] === "CLIPRECT");
  expect(at, JSON.stringify(ops)).toBeGreaterThan(0);
  expect(ops[at - 1][0]).toBe("PUSH");
  expect(ops[at].slice(1)).toEqual([[304, 152], 200, 248]);
  expect(ops.some(o => o[0] === "ELLIPSE")).toBe(true);
});

test("Bézier pen: tap for corners, drag for curve handles, Enter finishes with P_CUBIC segments", async ({ page }) => {
  await blank(page);
  const m = await mapper(page);
  await pickTool(page, "pen");
  await page.mouse.click(...m(150, 300));
  await page.mouse.move(...m(300, 200)); await page.mouse.down(); await page.mouse.move(...m(360, 160), { steps: 5 }); await page.mouse.up();
  await page.mouse.click(...m(450, 300));
  await expect(page.locator("#overlay .rubber-path")).toHaveCount(1);
  await page.keyboard.press("Enter");
  await expect(page.locator("#status")).toContainText("Edited");
  const ops = await savedOps(page);
  const names = ops.map(o => o[0]);
  expect(names, JSON.stringify(ops)).toContain("P_MOVE");
  expect(names.filter(n => n === "P_CUBIC")).toHaveLength(2);
  expect(names).toContain("P_END");
  await expect(page.locator("#overlay .rubber-path")).toHaveCount(0);
});
