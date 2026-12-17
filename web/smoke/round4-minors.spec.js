import { pickLook } from "./picker-helper.mjs";
import { test, expect } from "@playwright/test";

test.use({ serviceWorkers: "block" });

async function ready(page) {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
}
const tool = page => page.locator('#tools [data-tool][aria-pressed="true"]').first().getAttribute("data-tool");

test("Insert > Animation is disabled until an object is selected (#179)", async ({ page }) => {
  await ready(page);
  const insert = page.locator("#menubar .mb-menu > summary", { hasText: /^Insert$/ });
  const animate = page.locator('#insert-menu button[data-insert="animate"]');
  await insert.click();
  await expect(animate).toBeDisabled();
  await expect(animate).toHaveAttribute("title", /Select an object first/);
  await page.keyboard.press("Escape");
  await page.locator("#view").hover();
  await page.keyboard.press("r");
  const box = await page.locator("#view").boundingBox();
  await page.mouse.move(box.x + 150, box.y + 150);
  await page.mouse.down();
  await page.mouse.move(box.x + 260, box.y + 230, { steps: 4 });
  await page.mouse.up();
  await insert.click();
  await expect(animate).toBeEnabled();
});

test("Place at grid position with blank grid fields puts the part at the visible centre (#183)", async ({ page }) => {
  await ready(page);
  await page.getByRole("button", { name: "Library section: schematic parts" }).click();
  const part = page.locator('.lib-item[title$="Library 9"]:visible').first();
  if (!(await part.count())) await page.locator("#parts-tree summary").first().click();
  await part.click();
  await page.locator("#circuit-tools").evaluate(d => { d.open = true; });
  await page.getByRole("button", { name: "Place at grid position" }).click();
  const centre = await page.evaluate(() => {
    const svg = document.querySelector("#picture svg"), sr = svg.getBoundingClientRect();
    const els = [...svg.querySelectorAll("path,line,polyline,circle,use")].map(e => e.getBoundingClientRect()).filter(r => r.width || r.height);
    const x = (Math.min(...els.map(r => r.left)) + Math.max(...els.map(r => r.right))) / 2;
    const y = (Math.min(...els.map(r => r.top)) + Math.max(...els.map(r => r.bottom))) / 2;
    return [((x - sr.left) / sr.width) * 800, ((y - sr.top) / sr.height) * 500];
  });
  expect(Math.abs(centre[0] - 400)).toBeLessThan(60);
  expect(Math.abs(centre[1] - 250)).toBeLessThan(60);
});

test("changing Card design keeps the matching field values (#188)", async ({ page }) => {
  await ready(page);
  await page.locator(".lib-tabs [data-lib-jump=templates]").click();
  await pickLook(page, { template: 1 });
  await page.getByLabel("Your callsign").fill("W1AW");
  await pickLook(page, { template: 5, change: true });
  await expect(page.getByLabel("Your callsign")).toHaveValue("W1AW");
});

test("a blank DATE cell shows the current UTC date (#202)", async ({ page }) => {
  await ready(page);
  await page.locator(".lib-tabs [data-lib-jump=templates]").click();
  await pickLook(page, { template: 1 });
  await page.getByLabel("Your callsign").fill("W1AW");
  const today = new Date().toISOString().slice(0, 10);
  const [d] = await Promise.all([page.waitForEvent("download"), page.locator("#save").click()]);
  const bytes = [...(await import("node:fs")).readFileSync(await d.path())];
  const slots = await page.evaluate(async arr => {
    const api = await (await import("/core.js")).loadCore();
    const ref = JSON.parse(api.decode_json(Uint8Array.from(arr))).chunks.find(c => c.type === "x");
    return JSON.parse(api.starter_read(ref.data.$hex)).slots;
  }, bytes);
  expect(slots.date).toBe(today);
  expect(slots.utc).toMatch(/^\d{4}$/);
});

test("keyframe diamonds have a larger hit area (#180)", async ({ page }) => {
  await ready(page);
  const hit = await page.evaluate(() => {
    const lane = document.createElement("div");
    lane.className = "tl-lane";
    lane.style.cssText = "position:fixed;left:200px;top:200px;width:300px";
    const d = document.createElement("button");
    d.className = "tl-key";
    d.style.left = "100px";
    lane.append(d);
    document.body.append(lane);
    const r = d.getBoundingClientRect();
    // 4 px above the diamond's top edge, on its centre line.
    const target = document.elementFromPoint(r.left + r.width / 2, r.top - 4);
    lane.remove();
    return target === d || d.contains(target);
  });
  expect(hit).toBe(true);
});

test("workflow: Menu floats over a stationary toolbar and the Library scrolls locally", async ({ page }) => {
  await ready(page);
  const bar = page.locator("#menubar");
  const before = await bar.boundingBox();
  await page.locator(".menu summary").click();
  expect(await bar.boundingBox()).toEqual(before);
  await page.locator(".menu a").first().click({ trial: true });
  await page.keyboard.press("Escape");
  await expect(page.locator(".menu a").first()).toBeHidden();
  await page.getByRole("button", { name: "Library section: schematic parts" }).click();
  await expect(page.locator("#circuit-tools > summary")).toBeInViewport();
  await page.locator(".lib-tabs [data-lib-jump=samples]").click();
  const library = page.locator("#library-browser");
  const top = await page.evaluate(() => scrollY);
  await library.hover();
  await page.mouse.wheel(0, 180);
  await expect.poll(() => library.evaluate(el => el.scrollTop)).toBeGreaterThan(0);
  expect(await page.evaluate(() => scrollY)).toBe(top);
  await page.locator("#samples button").first().click();
  await expect(page.locator("#mode")).toHaveClass(/primary/);
  await expect(page.locator("#mode")).toHaveText("Edit");
});

test("workflow: a shape selected through Insert places once, then Select is active", async ({ page }) => {
  await ready(page);
  await page.locator("#menubar summary", { hasText: "Insert" }).click();
  await page.locator('#insert-menu [data-use-tool="rect"]').click();
  await page.locator('#tools .flyout [data-tool="rect"]').click();
  const view = page.locator("#view");
  await view.dragTo(view, { sourcePosition: { x: 100, y: 100 }, targetPosition: { x: 220, y: 190 } });
  expect(await tool(page)).toBe("select");
  await view.dragTo(view, { sourcePosition: { x: 270, y: 200 }, targetPosition: { x: 310, y: 250 } });
  await expect(page.locator("#layers .layer-row")).toHaveCount(1);
});

test("workflow: a template date can be typed or picked and saves its ISO value", async ({ page }) => {
  await ready(page);
  await pickLook(page, { template: 1 });
  await page.getByLabel("Your callsign").fill("W1AW");
  const text = page.locator('#qso-form [data-slot="date"]');
  const calendar = page.getByLabel("Pick date", { exact: true });
  await text.fill("2026-11-01");
  await expect(calendar).toHaveValue("2026-11-01");
  await calendar.fill("2026-11-02");
  await expect(text).toHaveValue("2026-11-02");
  await text.fill("2026-11-03");
  const [file] = await Promise.all([page.waitForEvent("download"), page.locator("#save").click()]);
  const bytes = [...(await import("node:fs")).readFileSync(await file.path())];
  const slots = await page.evaluate(async arr => {
    const api = await (await import("/core.js")).loadCore();
    const ref = JSON.parse(api.decode_json(Uint8Array.from(arr))).chunks.find(c => c.type === "x");
    return JSON.parse(api.starter_read(ref.data.$hex)).slots;
  }, bytes);
  expect(slots.date).toBe("2026-11-03");
});

test("workflow: Fit drawing and toolbar zoom centre the ink while Fit page restores the card", async ({ page }) => {
  await ready(page);
  await page.locator("#menubar summary", { hasText: "Insert" }).click();
  await page.locator('#insert-menu [data-use-tool="rect"]').click();
  await page.locator('#tools .flyout [data-tool="rect"]').click();
  const view = page.locator("#view"), svg = page.locator("#picture svg.recv");
  await view.dragTo(view, { sourcePosition: { x: 180, y: 110 }, targetPosition: { x: 300, y: 190 } });
  const frame = page.locator("#overlay rect.sel");
  const centre = async () => {
    const box = await frame.boundingBox(), stage = await view.boundingBox();
    expect(Math.abs(box.x + box.width / 2 - stage.x - stage.width / 2)).toBeLessThan(18);
    expect(Math.abs(box.y + box.height / 2 - stage.y - stage.height / 2)).toBeLessThan(18);
  };
  await page.locator("#zoom-level").selectOption("drawing");
  await centre();
  await page.locator("#zoom-in-btn").click();
  await centre();
  await page.locator("#zoom-fit").click();
  expect((await svg.boundingBox()).width).toBeLessThanOrEqual((await view.boundingBox()).width);
});
