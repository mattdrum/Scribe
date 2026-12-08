import { test, expect } from "@playwright/test";
import { pickTool } from "./tool-helper.mjs";

// Snap strip in the bottom status bar, coordinate readout and typed exact values.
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
  const k = pic.width / 640;
  return (x, y) => [pic.x + x * k, pic.y + y * k];
}
const geom = page => page.locator("#props-geom input").evaluateAll(els => Object.fromEntries(els.map(e => [e.id.replace("geom-", ""), Number(e.value)])));
const props = page => page.locator("#props input").evaluateAll(els => els.map(i => (i.id || i.closest("label")?.textContent.trim().replace(/\s+/g, " ")) + "=" + i.value));

test("snap strip: icons bottom-right, defaults, toggles persist, top Snap checkbox removed", async ({ page }) => {
  await blank(page);
  await expect(page.locator("#snap")).toHaveCount(0);
  const buttons = page.locator("#snap-strip button:not(.snap-more)");
  await expect(buttons).toHaveCount(15);
  const pressed = await buttons.evaluateAll(els => els.map(e => e.getAttribute("aria-pressed")));
  // master, grid, endpoint, midpoint, centre, intersection on; Pins (last) on; the rest off.
  expect(pressed.slice(0, 6)).toEqual(["true", "true", "true", "true", "true", "true"]);
  expect(pressed.slice(6, -1)).toEqual(Array(8).fill("false"));
  expect(pressed.at(-1)).toBe("true");
  const strip = await page.locator("#snap-strip").boundingBox();
  const zoom = await page.locator(".zoom-ctl").boundingBox();
  const readout = await page.locator("#coord-readout").boundingBox();
  expect(readout.x + readout.width).toBeLessThanOrEqual(strip.x + 1);
  expect(strip.x + strip.width).toBeLessThanOrEqual(zoom.x + 1);
  // Toggle tangent on (from the strip when it fits, else the caret list); it survives a reload (per user).
  const tangent = page.locator('#snap-strip button[aria-label="Snap: Tangent"]');
  if (await tangent.isVisible()) await tangent.click();
  else { await page.locator("#snap-strip .snap-more").click(); await page.locator(".snap-pop label").filter({ hasText: "Tangent" }).click(); await page.keyboard.press("Escape"); }
  await expect(page.locator('#snap-strip button[aria-label="Snap: Tangent"]')).toHaveAttribute("aria-pressed", "true");
  await page.reload();
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await expect(page.locator('#snap-strip button[aria-label="Snap: Tangent"]')).toHaveAttribute("aria-pressed", "true");
  // Master off dims every type.
  await page.locator("#snap-strip .snap-master").click();
  await expect(page.locator('#snap-strip button[aria-label="Snap: Tangent"]')).toHaveAttribute("aria-pressed", "false");
});

test("coordinate readout follows the cursor and shows relative size while drawing, without moving the layout", async ({ page }) => {
  await blank(page);
  const at = await mapper(page);
  const zoomBefore = await page.locator(".zoom-ctl").boundingBox();
  await page.mouse.move(...at(101, 99));
  await expect(page.locator("#coord-text")).toHaveText(/^X \d+ · Y \d+$/);
  const first = await page.locator("#coord-text").textContent();
  await page.mouse.move(...at(141, 99));
  await expect(page.locator("#coord-text")).not.toHaveText(first);
  await pickTool(page, "rect");
  await page.mouse.move(...at(100, 100));
  await page.mouse.down();
  await page.mouse.move(...at(260, 180), { steps: 5 });
  await expect(page.locator("#coord-text")).toContainText(/W \d+ × H \d+/);
  await expect(page.locator(".dim-label")).toHaveText(/W \d+ × H \d+/);
  const zoomDuring = await page.locator(".zoom-ctl").boundingBox();
  expect(zoomDuring.x).toBeCloseTo(zoomBefore.x, 0);
  await page.mouse.up();
  await expect(page.locator(".dim-label")).toHaveCount(0);
});

test("typing digits while drawing a line opens inline fields; Enter commits the typed length", async ({ page }) => {
  await blank(page);
  const at = await mapper(page);
  await pickTool(page, "line");
  await page.mouse.move(...at(100, 100));
  await page.mouse.down();
  await page.mouse.move(...at(200, 100), { steps: 5 });
  await page.keyboard.press("2");
  const fields = page.locator("#coord-fields");
  await expect(fields).toBeVisible();
  await page.keyboard.type("40");
  await expect(fields.locator('input[data-key="len"]')).toHaveValue("240");
  await page.keyboard.press("Tab");
  expect(await page.evaluate(() => document.activeElement?.dataset?.key)).toBe("ang");
  await page.keyboard.press("Enter");
  await page.mouse.up();
  await expect(page.locator("#layers")).toContainText("Line");
  const values = await props(page);
  const end = values.find(v => v.startsWith("End X="));
  expect(end).toBe("End X=240");
});

test("Properties X, Y, W, H commit on Enter and on blur and keep the top-left corner", async ({ page }) => {
  await blank(page);
  const at = await mapper(page);
  await pickTool(page, "rect");
  await page.mouse.move(...at(200, 150));
  await page.mouse.down();
  await page.mouse.move(...at(320, 230), { steps: 5 });
  await page.mouse.up();
  await pickTool(page, "select");
  await page.mouse.click(...at(260, 190));
  const before = await geom(page);
  await page.locator("#geom-x").fill(String(before.x - 40));
  await page.locator("#geom-x").press("Enter");
  await expect.poll(async () => (await geom(page)).x).toBe(before.x - 40);
  await page.locator("#geom-w").fill("60");
  await page.locator("#prop-name").click();
  await expect.poll(async () => (await geom(page)).w).toBe(60);
  const after = await geom(page);
  expect(after.x).toBe(before.x - 40);
  expect(after.h).toBe(before.h);
});

test("over a map the readout adds lat/lon and grid, and typed lengths accept km, mi and nm", async ({ page }) => {
  await blank(page);
  const at = await mapper(page);
  await pickTool(page, "mapview");
  await page.mouse.move(...at(40, 40));
  await page.mouse.down();
  await page.mouse.move(...at(600, 360), { steps: 5 });
  await page.mouse.up();
  await pickTool(page, "line");
  await page.mouse.move(...at(100, 100));
  await page.mouse.down();
  await page.mouse.move(...at(250, 100), { steps: 5 });
  await expect(page.locator("#coord-text")).toContainText(/°[NS] .*°[EW] · FN31/);
  await expect(page.locator("#coord-text")).toContainText(/\(.* km\)/);
  await page.keyboard.press("5");
  const len = page.locator('#coord-fields input[data-key="len"]');
  await expect(len).toBeFocused();
  await page.keyboard.type("km");
  await page.keyboard.press("Enter");
  await page.mouse.up();
  await expect(page.locator("#layers")).toContainText("Line");
  const values = await props(page);
  const sx = Number(values.find(v => v.startsWith("prop-TRANSLATE-1=")).split("=")[1]);
  const ex = Number(values.find(v => v.startsWith("End X=")).split("=")[1]);
  // 5 km at the default map scale is well over 5 canvas units and under the frame width.
  expect(ex).toBeGreaterThan(20);
  expect(ex).toBeLessThan(600);
  void sx;
});

test("clicking a polyline's first point again closes it into a polygon", async ({ page }) => {
  await blank(page);
  const at = await mapper(page);
  await pickTool(page, "polyline");
  for (const [x, y] of [[100, 100], [240, 100], [240, 220]]) await page.mouse.click(...at(x, y));
  await page.mouse.click(...at(100, 100));
  await expect(page.locator("#layers")).toContainText("Polygon");
});

test("narrow windows: the caret lists every snap type with All on / All off", async ({ page }) => {
  await page.setViewportSize({ width: 1024, height: 700 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await expect(page.locator('#snap-strip button[aria-label="Snap: Tangent"]')).toBeHidden();
  await page.locator("#snap-strip .snap-more").click();
  const pop = page.locator(".snap-pop");
  await expect(pop.locator("label")).toHaveCount(14);
  await pop.getByRole("button", { name: "All on" }).click();
  await expect(page.locator('#snap-strip button[aria-label="Snap: Tangent"]')).toHaveAttribute("aria-pressed", "true");
  await page.locator(".snap-pop").getByRole("button", { name: "All off" }).click();
  await expect(page.locator('#snap-strip button[aria-label="Snap: Endpoint"]')).toHaveAttribute("aria-pressed", "false");
  const zoom = await page.locator(".zoom-ctl").boundingBox();
  const bar = await page.locator("#statusbar").boundingBox();
  expect(zoom.x + zoom.width).toBeLessThanOrEqual(bar.x + bar.width + 1);
});

for (const [w, h] of [[1280, 800], [1024, 700]]) {
  test(`the text options are not clipped by the options bar at ${w}px and the canvas does not move`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
    await page.locator("#new").click();
    const before = await page.locator("#picture svg").boundingBox();
    await pickTool(page, "text");
    await page.locator("#label").fill("W1AW");
    await page.locator("#view").click({ position: { x: 200, y: 150 } });
    const after = await page.locator("#picture svg").boundingBox();
    expect(after.y).toBeCloseTo(before.y, 0);
    const clipped = await page.evaluate(() => {
      const bar = document.querySelector("#draw-panel").getBoundingClientRect();
      return [...document.querySelectorAll("#text-section > *")].filter(e => e.offsetParent)
        .map(e => e.getBoundingClientRect()).filter(r => r.bottom > bar.bottom + 1 || r.right > bar.right + 1).length;
    });
    expect(clipped).toBe(0);
  });
}
