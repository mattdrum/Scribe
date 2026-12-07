import { test, expect } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

// The editor workspace: tool palette, options bar, unified Library browser,
// selection handles, one-shot placement, clipboard, colour and the command inserter.
test.use({ serviceWorkers: "block" });

async function blank(page, width = 1280, height = 800) {
  await page.setViewportSize({ width, height });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}
const paint = (page, name) => page.locator("#tree .node-line").filter({ has: page.locator(".op", { hasText: new RegExp("^" + name + "$") }) }).locator(".args");
const pressed = page => page.locator('#tools button[aria-pressed="true"]');
async function canvasPoint(page, fx, fy) {
  const box = await page.locator("#picture svg").boundingBox();
  return [box.x + box.width * fx, box.y + box.height * fy];
}

test("every drawing tool is on screen without scrolling at 1280×800 and on a phone", async ({ page }) => {
  await blank(page);
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  const tools = page.locator("#tools button");
  expect(await tools.count()).toBeGreaterThanOrEqual(17);
  for (const tool of await tools.all()) {
    await expect(tool).toBeInViewport({ ratio: 1 });
    await expect(tool).toHaveAttribute("title", /\(.\)/);
  }
  await expect(page.locator("#stroke-chip")).toBeInViewport({ ratio: 1 });
  await expect(page.locator("#fill-chip")).toBeInViewport({ ratio: 1 });
  await expect(page.locator("#menubar")).toBeInViewport();
  await expect(page.locator("#library-browser")).toBeInViewport();
  await blank(page, 420, 860);
  await expect(page.locator('#tools [data-tool="select"]')).toBeInViewport({ ratio: 1 });
  await page.mouse.wheel(0, 2000);
  await expect(page.locator('#tools [data-tool="select"]')).toBeInViewport({ ratio: 1 });
});

test("the Library browser filters by category, shows drawn thumbnails and inserts symbols and art", async ({ page }) => {
  await blank(page);
  const library = page.locator("#libraries");
  await page.locator("#lib-cats button", { hasText: "Circuit symbols" }).click();
  await expect(library.locator("h4")).toHaveCount(1);
  await expect(library.getByRole("button", { name: "resistor", exact: true }).locator(".thumb-box svg")).toHaveCount(1);
  await library.getByRole("button", { name: "resistor", exact: true }).click();
  await expect(page.locator('#tools [data-tool="icon"]')).toHaveAttribute("aria-pressed", "true");
  const [x, y] = await canvasPoint(page, 0.3, 0.4);
  await page.mouse.click(x, y);
  await expect(page.locator("#tree")).toContainText("USE");
  await page.locator("#lib-cats button", { hasText: "All" }).click();
  expect(await library.locator("h4").count()).toBeGreaterThan(4);
  await page.getByRole("button", { name: "Library section: art" }).click();
  await page.locator("#art-library button", { hasText: "SCRIBE logo" }).click();
  await expect(page.locator("#status")).toContainText("Edited");
  await page.getByRole("button", { name: "Library section: templates" }).click();
  await expect(page.locator("#qso-library")).toHaveJSProperty("open", true);
  await expect(page.locator("#qso-layout")).toBeVisible();
});

test("the description label never covers a selected symbol's handles and the corner handle resizes", async ({ page }) => {
  await blank(page);
  await page.locator("#libraries").getByRole("button", { name: "tower", exact: true }).click();
  const [x, y] = await canvasPoint(page, 0.45, 0.45);
  await page.mouse.click(x, y);
  const popover = page.locator("#popover");
  await expect(popover).toBeVisible();
  await expect(popover).toContainText("tower");
  const label = await popover.boundingBox();
  const handles = page.locator("#overlay .handle");
  await expect(handles).toHaveCount(9);
  for (const handle of await handles.all()) {
    const b = await handle.boundingBox();
    expect(b.width).toBeGreaterThanOrEqual(9);
    const overlaps = b.x < label.x + label.width && b.x + b.width > label.x && b.y < label.y + label.height && b.y + b.height > label.y;
    expect(overlaps).toBe(false);
  }
  const se = await page.locator('#overlay .handle[data-handle="se"]').boundingBox();
  const size = page.getByLabel("Symbol size (%)", { exact: true });
  const before = Number(await size.inputValue());
  await page.mouse.move(se.x + se.width / 2, se.y + se.height / 2);
  await page.mouse.down();
  await page.mouse.move(se.x + 60, se.y + 60, { steps: 4 });
  await page.mouse.up();
  await expect.poll(async () => Number(await size.inputValue())).toBeGreaterThan(before);
});

test("placement tools place once, Shift-click or the lock keeps them, and Escape returns to Select", async ({ page }) => {
  await blank(page);
  const view = page.locator("#view");
  await page.locator('#tools [data-tool="text"]').click();
  await page.locator("#label").fill("W1AW");
  await view.click({ position: { x: 120, y: 90 } });
  await expect(pressed(page)).toHaveAttribute("data-tool", "select");
  await view.click({ position: { x: 300, y: 200 } });
  await expect(page.locator("#tree .node-line", { hasText: "TEXT" })).toHaveCount(1);
  await page.locator('#tools [data-tool="text"]').click();
  await view.click({ position: { x: 150, y: 160 }, modifiers: ["Shift"] });
  await expect(pressed(page)).toHaveAttribute("data-tool", "text");
  await view.click({ position: { x: 220, y: 160 } });
  await expect(pressed(page)).toHaveAttribute("data-tool", "select");
  await expect(page.locator("#tree .node-line", { hasText: "TEXT" })).toHaveCount(3);
  await page.locator('#tools [data-tool="qr"]').click();
  await page.locator("#repeat-place").check();
  await view.click({ position: { x: 100, y: 240 } });
  await expect(pressed(page)).toHaveAttribute("data-tool", "qr");
  await page.locator("#view").focus();
  await page.keyboard.press("Escape");
  await expect(pressed(page)).toHaveAttribute("data-tool", "select");
  await page.keyboard.press("r");
  await expect(pressed(page)).toHaveAttribute("data-tool", "rect");
  await page.keyboard.press("Escape");
  await expect(pressed(page)).toHaveAttribute("data-tool", "select");
});

test("cut, copy, paste, select all and undo work from shortcuts and the Edit menu", async ({ page }) => {
  await blank(page);
  const view = page.locator("#view");
  await page.keyboard.press("r");
  await view.dragTo(view, { sourcePosition: { x: 80, y: 80 }, targetPosition: { x: 180, y: 150 } });
  const rects = page.locator("#tree .node-line", { hasText: "RECT" });
  await expect(rects).toHaveCount(1);
  await page.keyboard.press("Escape");
  await view.click({ position: { x: 130, y: 115 } });
  await page.keyboard.press("Control+c");
  await page.keyboard.press("Control+v");
  await expect(rects).toHaveCount(2);
  await page.locator("#menubar summary", { hasText: "Edit" }).click();
  await page.locator("#menubar button", { hasText: "Paste" }).click();
  await expect(rects).toHaveCount(3);
  await page.keyboard.press("Control+z");
  await expect(rects).toHaveCount(2);
  await page.keyboard.press("Control+a");
  await expect(page.locator("#status")).toContainText("2 selected");
  await page.keyboard.press("Control+x");
  await expect(rects).toHaveCount(0);
  await page.keyboard.press("Control+v");
  await expect(rects).toHaveCount(2);
  await page.keyboard.press("Control+Shift+z").catch(() => {});
});

test("fill and stroke colours apply to the selection and the fill bucket paints a shape", async ({ page }) => {
  await blank(page);
  const view = page.locator("#view");
  await page.keyboard.press("e");
  await view.dragTo(view, { sourcePosition: { x: 80, y: 80 }, targetPosition: { x: 200, y: 160 } });
  await page.keyboard.press("Escape");
  await view.click({ position: { x: 140, y: 120 } });
  await page.locator("#fill-chip").click();
  await page.locator("#palette-pop button[title^='Colour 5 ']").click();
  await expect(paint(page, "FILL")).toHaveText(["5"]);
  await page.locator("#stroke-chip").click();
  await page.locator("#palette-pop button[title^='Colour 13 ']").click();
  await expect(paint(page, "STROKE")).toHaveText(["13"]);
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await page.locator("#fill").locator("button[title^='Colour 10 ']").click();
  await page.keyboard.press("f");
  await view.click({ position: { x: 140, y: 120 } });
  await expect(paint(page, "FILL")).toHaveText(["10"]);
});

test("a card built only through the UI uses every V1 drawing-command class", async ({ page }) => {
  test.setTimeout(180000);
  const png = join(tmpdir(), "ui-dot.png");
  writeFileSync(png, Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64"));
  await blank(page);
  const view = page.locator("#view");
  const tool = name => page.locator(`#tools [data-tool="${name}"]`).click();
  const drag = async (name, a, b) => { await tool(name); await view.dragTo(view, { sourcePosition: a, targetPosition: b }); };
  await drag("line", { x: 40, y: 40 }, { x: 140, y: 60 });
  await drag("arrow", { x: 40, y: 80 }, { x: 140, y: 80 });
  await drag("rect", { x: 160, y: 40 }, { x: 220, y: 90 });
  await drag("ellipse", { x: 240, y: 40 }, { x: 300, y: 90 });
  await drag("circle", { x: 340, y: 60 }, { x: 360, y: 80 });
  await drag("dim", { x: 40, y: 120 }, { x: 160, y: 120 });
  await tool("polyline");
  for (const [x, y] of [[40, 160], [80, 190], [120, 160]]) await view.click({ position: { x, y } });
  await page.keyboard.press("Enter");
  await tool("arc");
  for (const [x, y] of [[200, 170], [230, 170], [200, 140]]) await view.click({ position: { x, y } });
  await tool("text"); await page.locator("#label").fill("K2XYZ"); await view.click({ position: { x: 260, y: 150 } });
  await tool("qr"); await page.locator("#label").fill("W1AW"); await view.click({ position: { x: 330, y: 160 } });
  await tool("chart"); await view.click({ position: { x: 120, y: 260 } });
  await page.locator("#image-file").setInputFiles(png);
  await tool("image"); await view.click({ position: { x: 400, y: 60 } });
  await page.locator("#libraries").getByRole("button", { name: "tower", exact: true }).click();
  await view.click({ position: { x: 420, y: 140 } });
  await tool("pin"); await page.locator("#label").fill("FN31pr"); await view.click({ position: { x: 300, y: 260 } });
  await tool("path");
  for (const [x, y] of [[260, 300], [320, 320]]) await view.click({ position: { x, y } });
  await page.keyboard.press("Enter");
  await page.keyboard.press("Escape");
  // Every remaining V1 drawing command through "Add any command".
  await page.locator("#op-inserter > summary").click();
  const labels = await page.locator("#op-choice option").evaluateAll(options => options.map(o => o.value));
  expect(labels.length).toBeGreaterThan(50);
  for (const label of labels) {
    await page.keyboard.press("Escape");
    await page.locator("#op-choice").selectOption(label);
    await page.locator("#op-insert").click();
    await expect(page.locator("#status"), label).toHaveText(/^Edited/);
  }
  // Groups, z-order and a reusable symbol from the command panel.
  await page.keyboard.press("Control+a");
  await page.locator("#group").click();
  await expect(page.locator("#status")).toHaveText(/^Edited/);
  const saved = page.waitForEvent("download");
  await page.locator("#save").click();
  const file = readFileSync(await (await saved).path());
  const doc = await page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.decode_json(Uint8Array.from(bytes)));
  }, [...file]);
  const names = new Set();
  const walk = ops => { for (const op of ops || []) { names.add(op[0]); for (const arg of op.slice(1)) if (Array.isArray(arg) && Array.isArray(arg[0]) && typeof arg[0][0] === "string") walk(arg); } };
  for (const chunk of doc.chunks) walk(chunk.ops);
  const expected = ["MOVE", "LINE", "POLYLINE", "POLYGON", "RECT", "RRECT", "CIRCLE", "ELLIPSE", "ARC", "PIE", "CLIP", "CLIPRECT",
    "P_MOVE", "P_LINE", "P_LINES", "P_CUBIC", "P_CUBICS", "P_SCUBIC", "P_SCUBICS", "P_QUAD", "P_QUADS", "P_TQUAD", "P_TQUADS",
    "P_CATMULL", "P_CATMULL_CL", "P_BSPLINE", "P_BSPLINE_CL", "P_CLOSE", "P_END", "TEXT", "FIELD", "TABLE", "TEXTPATH", "QR", "CHART",
    "MAPVIEW", "GEOPATH", "GEOMARK", "PUSH", "POP", "TRANSLATE", "SCALE", "ROTATE", "MATRIX", "USE", "REPEAT", "OBJ", "OBJ_END",
    "LINK", "IMAGE", "XOP", "FILL", "STROKE", "WIDTH", "FONT", "TSIZE", "TALIGN", "TCOLOR", "CAPJOIN", "DASH", "SHIFT", "ALPHA",
    "MARKERS", "DASHOFF", "COLOR", "COLORA", "LINGRAD", "RADGRAD", "HATCH", "PATTERN"];
  expect(expected.filter(name => !names.has(name))).toEqual([]);
});
