import { pickLook } from "./picker-helper.mjs";
import { test, expect } from "@playwright/test";
import { pickTool, openLibBranch, openFreehandStudy, openAdvanced } from "./tool-helper.mjs";
import * as core from "../dist/pkg/scribe_preview.js";
import { blankDoc } from "../model.js";
core.initSync({ module: readFileSync(new URL("../dist/pkg/scribe_preview_bg.wasm", import.meta.url)) });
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
const pressed = page => page.locator('#tools [data-tool][aria-pressed="true"]');
async function canvasPoint(page, fx, fy) {
  const box = await page.locator("#picture svg").boundingBox();
  return [box.x + box.width * fx, box.y + box.height * fy];
}

test("every drawing tool is on screen without scrolling at 1280×800 and on a phone", async ({ page }) => {
  await blank(page);
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  // Solo tools and flyout group faces are all on screen; each face shows its
  // current tool and a corner triangle opens the group.
  const faces = page.locator("#tools > [data-tool], #tools .tool-face");
  expect(await faces.count()).toBe(7);
  for (const face of await faces.all()) {
    await expect(face).toBeInViewport({ ratio: 1 });
    await expect(face).toHaveAttribute("title", /\(.\)/);
  }
  expect(await page.locator("#tools [data-tool]").count()).toBeGreaterThanOrEqual(18);
  for (const group of await page.locator("#tools .tool-group").all()) {
    await group.locator(".flyout-toggle").click();
    for (const tool of await group.locator(".flyout [data-tool]").all()) await expect(tool).toBeInViewport({ ratio: 1 });
    await page.keyboard.press("Escape");
    await expect(group.locator(".flyout")).toBeHidden();
  }
  // The face remembers the last tool used from its group.
  await pickTool(page, "ellipse");
  await expect(page.locator('#tools [data-group="shapes"] .tool-face')).toHaveAttribute("aria-label", "Shapes: Ellipse");
  await expect(page.locator("#stroke-section #stroke-chip")).toBeInViewport({ ratio: 1 });
  await expect(page.locator("#fill-section #fill-chip")).toBeInViewport({ ratio: 1 });
  await expect(page.locator("#menubar")).toBeInViewport();
  await expect(page.locator("#library-browser")).toBeInViewport();
  await blank(page, 420, 860);
  await expect(page.locator('#tools [data-tool="select"]')).toBeInViewport({ ratio: 1 });
  await page.mouse.wheel(0, 2000);
  await expect(page.locator('#tools [data-tool="select"]')).toBeInViewport({ ratio: 1 });
});

test("the Library browser is a collapsible tree with named categories and inserts symbols and art", async ({ page }) => {
  await blank(page);
  const library = page.locator("#libraries");
  await expect(library.locator(".lib-branch[data-lib-group='symbols'] > summary .lib-branch-name")).toContainText(["Ham radio", "Electronics", "Equipment marks", "Maps and outdoors", "Weather", "Astronomy"]);
  await expect(page.getByRole("button", { name: "Library section: map" })).toBeVisible();
  await expect(library.locator(".lib-branch[data-lib-group='map'] > summary .lib-branch-name").first()).toBeHidden();
  await expect(library).not.toContainText(/Library \d/);
  await openLibBranch(page, "Electronics");
  await expect(library.getByRole("button", { name: "Resistor, freehand body", exact: true }).locator(".thumb-box svg")).toHaveCount(1);
  await library.getByRole("button", { name: "Resistor, freehand body", exact: true }).click();
  await expect(page.locator('#tools [data-tool="icon"]')).toHaveAttribute("aria-pressed", "true");
  const [x, y] = await canvasPoint(page, 0.3, 0.4);
  await page.mouse.click(x, y);
  await expect(page.locator("#tree")).toContainText("USE");
  await page.locator("#symbol-search").fill("command post");
  await expect(library.getByRole("button", { name: "Command post", exact: true })).toHaveCount(1);
  await expect(library.locator('.lib-branch[data-lib-key="map-cat-ems-incident-command"]')).toHaveJSProperty("open", true);
  await page.getByRole("button", { name: "Library section: art" }).click();
  await page.locator("#art-library button", { hasText: "SCRIBE logo" }).click();
  await expect(page.locator("#status")).toContainText("Edited");
  await page.getByRole("button", { name: "Library section: templates" }).click();
  await expect(page.locator("#qso-library")).toHaveJSProperty("open", true);
  await expect(page.locator("#choose-look")).toBeVisible();
});

test("the description label never covers a selected symbol's handles and the corner handle resizes", async ({ page }) => {
  await blank(page);
  await page.locator("#libraries").getByRole("button", { name: "Tower", exact: true }).click();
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

test("placement tools stay active and keep placing until Escape or another tool", async ({ page }) => {
  await blank(page);
  const view = page.locator("#view");
  await pickTool(page, "text");
  await page.locator("#label").fill("W1AW");
  await view.click({ position: { x: 120, y: 90 } });
  await expect(pressed(page)).toHaveAttribute("data-tool", "text");
  await view.click({ position: { x: 300, y: 200 } });
  await expect(pressed(page)).toHaveAttribute("data-tool", "text");
  await expect(page.locator("#tree .node-line", { hasText: "TEXT" })).toHaveCount(2);
  await pickTool(page, "qr");
  await view.click({ position: { x: 100, y: 240 } });
  await view.click({ position: { x: 400, y: 240 } });
  await expect(pressed(page)).toHaveAttribute("data-tool", "qr");
  await expect(page.locator("#tree .node-line", { hasText: "QR" })).toHaveCount(2);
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
  await page.getByRole("tab", { name: "Solid" }).click();
  await page.locator("#palette-pop button[title^='Colour 5 ']").click();
  await expect(paint(page, "FILL")).toHaveText(["5"]);
  await page.locator("#stroke-chip").click();
  await page.locator("#palette-pop button[title^='Colour 13 ']").click();
  await expect(paint(page, "STROKE")).toHaveText(["13"]);
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await page.keyboard.press("f");
  await page.locator("#fill-chip").click();
  await page.getByRole("tab", { name: "Solid" }).click();
  await expect(page.locator("#palette-pop")).toContainText("Recent");
  await page.locator("#palette-pop button[title^='Colour 10 ']").click();
  await view.click({ position: { x: 140, y: 120 } });
  await expect(paint(page, "FILL")).toHaveText(["10"]);
});

test("a card built only through the UI uses every V1 drawing-command class", async ({ page }) => {
  test.setTimeout(180000);
  const png = join(tmpdir(), "ui-dot.png");
  writeFileSync(png, Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64"));
  await blank(page);
  const view = page.locator("#view");
  const tool = name => pickTool(page, name);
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
  await page.locator("#libraries").getByRole("button", { name: "Tower", exact: true }).click();
  await view.click({ position: { x: 420, y: 140 } });
  await tool("pin"); await page.locator("#label").fill("FN31pr"); await view.click({ position: { x: 300, y: 260 } });
  await tool("path");
  for (const [x, y] of [[260, 300], [320, 320]]) await view.click({ position: { x, y } });
  await page.keyboard.press("Enter");
  await page.keyboard.press("Escape");
  // Every remaining V1 drawing command through "Add any command".
  await openAdvanced(page);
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
  const expected = ["MOVE", "LINE", "POLYLINE", "POLYGON", "RECT", "RRECT", "CIRCLE", "ELLIPSE", "ARC", "PIE", "CLIPRECT",
    "P_MOVE", "P_LINE", "P_LINES", "P_CUBIC", "P_CUBICS", "P_SCUBIC", "P_SCUBICS", "P_QUAD", "P_QUADS", "P_TQUAD", "P_TQUADS",
    "P_CATMULL", "P_CATMULL_CL", "P_BSPLINE", "P_BSPLINE_CL", "P_CLOSE", "P_END", "TEXT", "FIELD", "TABLE", "TEXTPATH", "QR", "CHART",
    "MAPVIEW", "GEOPATH", "GEOMARK", "PUSH", "POP", "TRANSLATE", "SCALE", "ROTATE", "MATRIX", "USE", "REPEAT", "OBJ", "OBJ_END",
    "LINK", "IMAGE", "FILL", "STROKE", "WIDTH", "FONT", "TSIZE", "TALIGN", "TCOLOR", "CAPJOIN", "DASH", "SHIFT", "ALPHA",
    "MARKERS", "DASHOFF", "COLOR", "COLORA", "LINGRAD", "RADGRAD", "HATCH", "PATTERN"];
  // Plus every audio, animation, record, map-overlay and 3D command the inserter lists.
  for (const label of labels) expected.push(label.split(" ")[0]);
  // META is library metadata: it lives in the companion file and is never saved in the card.
  expect(expected.filter(name => name !== "META" && !names.has(name))).toEqual([]);
});

test("view mode keeps the palette on screen and one click starts editing", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await expect(page.locator("#mode")).toHaveText("Edit");
  await expect(page.locator('#tools [data-group="shapes"] .tool-face')).toBeInViewport();
  await expect(page.locator('#tools [data-group="shapes"] .tool-face')).toBeDisabled();
  await page.locator("#palette-edit").click();
  await expect(page.locator("#mode")).toHaveText("Done");
  await expect(page.locator('#tools [data-group="shapes"] .tool-face')).toBeEnabled();
  await expect(page.locator("#palette-edit")).toBeHidden();
});

test("at 800×800 the canvas, tools and Library are all on screen", async ({ page }) => {
  await blank(page, 800, 800);
  await expect(page.locator("#picture svg")).toBeInViewport();
  await expect(page.locator('#tools [data-tool="select"]')).toBeInViewport();
  await expect(page.locator("#symbol-search")).toBeInViewport();
  await expect(page.locator('.dock-tabs [data-dock="library-browser"]')).toHaveAttribute("aria-selected", "true");
  await expect(page.locator('.dock-tabs [data-dock="tree-panel"]')).toBeVisible();
  await expect(page.locator("#libraries .lib-item").first()).toBeInViewport();
});

test("map symbols live on their own Map tab, grouped by kind, and search still finds them from Symbols", async ({ page }) => {
  await blank(page);
  const tabs = page.locator(".lib-tabs [data-lib-jump]");
  await expect(tabs).toHaveText(["Symbols", "Map", "Parts", "Art", "Templates", "Samples"]);
  await page.getByRole("button", { name: "Library section: map" }).click();
  await expect(page.locator("#library-browser")).toHaveAttribute("data-lib", "map");
  const lib = page.locator("#libraries");
  await expect(lib.locator(".lib-branch[data-lib-group='map'] > summary .lib-branch-name")).toContainText([
    "Ham radio", "Emergency and medical", "Maps and outdoors", "Weather",
  ]);
  await expect(lib.locator(".lib-branch[data-lib-group='symbols'] > summary .lib-branch-name").first()).toBeHidden();
  await openLibBranch(page, "Emergency and medical");
  await openLibBranch(page, "Incident command");
  for (const name of ["Command post", "Emergency operations center"]) await expect(lib.getByRole("button", { name, exact: true })).toBeVisible();
  await openLibBranch(page, "Medical pictograms");
  await expect(lib.getByRole("button", { name: "Aid station", exact: true })).toBeVisible();
  await openLibBranch(page, "Facilities and infrastructure");
  await expect(lib.getByRole("button", { name: "Hospital", exact: true })).toBeVisible();
  await openLibBranch(page, "Fire, rescue and law enforcement");
  await expect(lib.getByRole("button", { name: "Fire truck", exact: true })).toBeVisible();
  await openLibBranch(page, "Ham radio");
  await openLibBranch(page, "Station and operating");
  await expect(lib.getByRole("button", { name: "Digipeater", exact: true })).toBeVisible();
  await lib.getByRole("button", { name: "Command post", exact: true }).click();
  await page.locator("#view").click({ position: { x: 200, y: 150 } });
  await expect(page.locator("#tree")).toContainText("USE");
  await page.getByRole("button", { name: "Library section: symbols" }).click();
  await expect(lib.getByRole("button", { name: "Command post", exact: true })).toBeHidden();
  await page.locator("#symbol-search").fill("digipeater");
  await expect(lib.getByRole("button", { name: "Digipeater", exact: true })).toBeVisible();
});

test("a MAPVIEW on the page surfaces the Map library tab first", async ({ page }) => {
  await blank(page);
  await openAdvanced(page);
  await page.locator("#op-inserter > summary").click();
  await page.locator("#op-choice").selectOption("MAPVIEW · map frame");
  await page.locator("#op-insert").click();
  await expect(page.locator("#status")).toHaveText(/^Edited/);
  const tabs = page.locator(".lib-tabs [data-lib-jump]");
  await expect(tabs.first()).toHaveAttribute("data-lib-jump", "map");
  await expect(page.locator('.lib-tabs [data-lib-jump="map"]')).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#library-browser")).toHaveAttribute("data-lib", "map");
});

test("Share hands over the .sbrd file, saving it when the browser cannot share files", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await page.locator("#view").dragTo(page.locator("#view"), { sourcePosition: { x: 100, y: 100 }, targetPosition: { x: 200, y: 160 } });
  await expect(page.locator("#share")).toBeEnabled();
  const shared = await page.evaluate(() => typeof navigator.canShare === "function");
  if (shared) await page.evaluate(() => { navigator.canShare = () => false; });
  const saved = page.waitForEvent("download");
  await page.locator("#share").click();
  expect((await saved).suggestedFilename()).toMatch(/\.sbrd$/);
  await expect(page.locator("#status")).toContainText("cannot share files directly");
  await page.locator("#menubar summary", { hasText: "File" }).click();
  await expect(page.locator("#menubar").getByRole("button", { name: "Share…" })).toBeVisible();
});

test("choosing a QSL template opens the card's own fields", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 850 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await pickLook(page, { template: 1 });
  await expect(page.getByRole("dialog", { name: "Form data entry" })).toHaveCount(0);
  await expect(page.locator("#qso-form")).toBeInViewport();
  await expect(page.locator("#qso-form :focus")).toHaveCount(1);
  await expect(page.locator("#qso-form")).toContainText(/callsign|RST|QTH|grid/i);
});

const selBox = page => page.locator("#overlay rect.sel");
async function strokeOn(page, pts) {
  const box = await page.locator("#picture svg").boundingBox();
  const at = ([fx, fy]) => [box.x + box.width * fx, box.y + box.height * fy];
  await page.mouse.move(...at(pts[0]));
  await page.mouse.down();
  for (const p of pts.slice(1)) await page.mouse.move(...at(p), { steps: 4 });
  await page.mouse.up();
}
async function clickAt(page, fx, fy, options) {
  const [x, y] = await canvasPoint(page, fx, fy);
  await page.mouse.click(x, y, options);
}

test("the pencil draws a freehand stroke you can select, move and undo", async ({ page }) => {
  await blank(page);
  await pickTool(page, "pencil");
  await expect(page.locator("#smooth")).toBeVisible();
  await strokeOn(page, [[0.2, 0.3], [0.3, 0.4], [0.4, 0.35], [0.5, 0.5], [0.6, 0.45]]);
  await expect(page.locator("#status")).toContainText(/Freehand stroke: \d+ points → \d+ bytes/);
  await page.keyboard.press("Escape");
  await expect(pressed(page)).toHaveAttribute("data-tool", "select");
  await page.keyboard.press("Escape");
  await expect(selBox(page)).toHaveCount(0);
  await clickAt(page, 0.4, 0.36);
  await expect(selBox(page)).toHaveCount(1);
  await expect(page.locator('#tree [aria-selected="true"]').first()).toContainText("PUSH");
  const before = await selBox(page).boundingBox();
  const [x, y] = await canvasPoint(page, 0.4, 0.36);
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 60, y + 30, { steps: 5 });
  await page.mouse.up();
  const moved = await selBox(page).boundingBox();
  expect(moved.x - before.x).toBeGreaterThan(30);
  // The corner handle resizes the stroke.
  const se = await page.locator('#overlay circle.handle[data-handle="se"]').boundingBox();
  await page.mouse.move(se.x + se.width / 2, se.y + se.height / 2);
  await page.mouse.down();
  await page.mouse.move(se.x + 60, se.y + 40, { steps: 5 });
  await page.mouse.up();
  await expect(page.locator("#status")).toHaveText(/^Edited/);
  expect((await selBox(page).boundingBox()).width).toBeGreaterThan(moved.width + 20);
  await page.keyboard.press("Control+z");
  await page.keyboard.press("Control+z");
  await clickAt(page, 0.4, 0.36);
  const back = await selBox(page).boundingBox();
  expect(Math.abs(back.x - before.x)).toBeLessThan(4);
});

test("selection: a thin line, a text run, a Freehand study drawing, marquee and a visible selected state", async ({ page }) => {
  await blank(page);
  const view = page.locator("#view");
  await pickTool(page, "line");
  await view.dragTo(view, { sourcePosition: { x: 60, y: 60 }, targetPosition: { x: 260, y: 60 } });
  await pickTool(page, "text");
  await page.locator("#label").fill("CQ CQ");
  await view.click({ position: { x: 80, y: 200 } });
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  // A Freehand study curve becomes one selectable group.
  await openFreehandStudy(page);
  await page.locator('[data-k="example"]').selectOption("4");
  await page.locator('[data-k="keep"]').click();
  await expect(page.locator('[data-k="metrics"]')).toContainText("Accepted");
  await page.locator('[data-k="close"]').click();
  await page.keyboard.press("Escape");
  // Hover outline, then a 1px line selects from a few pixels away.
  await view.hover({ position: { x: 160, y: 64 } });
  await expect(page.locator("#overlay rect.hover")).toHaveCount(1);
  await view.click({ position: { x: 160, y: 64 } });
  await expect(selBox(page)).toHaveCount(1);
  await expect(page.locator('#tree [aria-selected="true"]')).toHaveCount(1);
  // Clicking the letters of a text run selects it.
  await view.click({ position: { x: 90, y: 194 } });
  await expect(page.locator("#popover")).toContainText("CQ CQ");
  // The study's drawing: Tab cycles to it like any object.
  const study = await page.locator("#tree .node-line").filter({ hasText: "P_" }).count();
  expect(study).toBeGreaterThan(0);
  // Tab steps through all three objects (line, text, study drawing) and wraps.
  await view.click({ position: { x: 5, y: 5 } });
  const seen = new Set();
  for (let i = 0; i < 3; i++) { await page.keyboard.press("Tab"); const b = await selBox(page).boundingBox(); seen.add(`${Math.round(b.x)},${Math.round(b.y)}`); }
  expect(seen.size).toBe(3);
  await expect(selBox(page)).toHaveCount(1);
  // Marquee across the line and the text selects both; Shift-click removes one.
  await page.keyboard.press("Escape");
  await view.dragTo(view, { sourcePosition: { x: 40, y: 40 }, targetPosition: { x: 300, y: 215 } });
  // (the study curve spans the page, so the box may catch it too)
  const caught = await selBox(page).count();
  expect(caught).toBeGreaterThanOrEqual(2);
  await view.click({ position: { x: 90, y: 194 }, modifiers: ["Shift"] });
  await expect(selBox(page)).toHaveCount(caught - 1);
  // The selected frame is drawn in the accent colour with a tint.
  await expect(selBox(page).first()).toHaveCSS("stroke", "rgb(240, 168, 48)");
});

test("zoom to 400% around the pointer, edit there, then fit", async ({ page }) => {
  await blank(page);
  const view = page.locator("#view");
  await pickTool(page, "rect");
  await view.dragTo(view, { sourcePosition: { x: 100, y: 100 }, targetPosition: { x: 180, y: 150 } });
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  const width = Number(await page.locator("#picture svg").getAttribute("width"));
  await page.locator("#zoom-level").selectOption("4");
  await expect(page.locator("#zoom-level")).toHaveValue("4");
  expect((await page.locator("#picture svg").boundingBox()).width).toBeCloseTo(width * 4, -1);
  // Handles keep their on-screen size at 400%.
  await page.locator("#layers .layer-row").filter({ hasText: "Rectangle" }).first().click();
  await expect(selBox(page)).toHaveCount(1);
  const handle = await page.locator('#overlay circle.handle[data-handle="se"]').boundingBox();
  expect(handle.width).toBeLessThan(16);
  // Drag the rectangle at 400%: the edit lands in drawing units.
  await page.locator("#overlay rect.sel").scrollIntoViewIfNeeded();
  const startBox = await selBox(page).boundingBox();
  const box = await selBox(page).boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 80, box.y + box.height / 2, { steps: 4 });
  await page.mouse.up();
  // 80 screen px at 400% is 20 drawing units; the frame follows the pointer.
  await expect.poll(async () => (await selBox(page).boundingBox()).x - startBox.x).toBeGreaterThan(60);
  // Shortcuts: Ctrl+0 fits, Ctrl+1 is actual size, Ctrl+= and Ctrl+- step.
  await view.click({ position: { x: 5, y: 5 } });
  await page.keyboard.press("Control+0");
  await expect(page.locator("#zoom-level")).toHaveValue("fit");
  await page.keyboard.press("Control+1");
  await expect(page.locator("#zoom-level")).toHaveValue("1");
  await page.keyboard.press("Control+=");
  await expect(page.locator("#zoom-level")).toHaveValue("1.5");
  await page.keyboard.press("Control+-");
  await expect(page.locator("#zoom-level")).toHaveValue("1");
  // Ctrl+wheel zooms; the Fit button returns to the whole page.
  await view.hover({ position: { x: 120, y: 120 } });
  await page.keyboard.down("Control");
  await page.mouse.wheel(0, -300);
  await page.keyboard.up("Control");
  expect(Number(await page.locator("#zoom-level").inputValue())).toBeGreaterThan(1);
  await page.locator("#zoom-fit").click();
  await expect(page.locator("#zoom-level")).toHaveValue("fit");
  const fitted = await page.locator("#picture svg").boundingBox();
  const stage = await view.boundingBox();
  expect(fitted.width).toBeLessThanOrEqual(stage.width);
});

test("Dim on a blank 2D card draws a measured dimension, not XOP 64", async ({ page }) => {
  await blank(page);
  await pickTool(page, "dim");
  await page.locator("#view").dragTo(page.locator("#view"), { sourcePosition: { x: 80, y: 120 }, targetPosition: { x: 260, y: 120 } });
  await expect(page.locator("#status")).toHaveText(/^Edited/);
  await expect(page.locator("#tree")).toContainText("TEXT");
  await expect(page.locator("#tree")).not.toContainText("XOP");
  for (const loc of ["#verify", "#picture", "#status", "#tree"]) {
    await expect(page.locator(loc)).not.toContainText("DIMS_NO_CONTEXT");
  }
  expect(await page.locator("#picture svg").innerHTML()).toMatch(/<(path|line|polyline)/);
});

test("hover outline, Alt-click cycling and a 6px hit tolerance", async ({ page }) => {
  await blank(page);
  const view = page.locator("#view");
  await pickTool(page, "line");
  await view.dragTo(view, { sourcePosition: { x: 80, y: 80 }, targetPosition: { x: 280, y: 80 } });
  await pickTool(page, "rect");
  await view.dragTo(view, { sourcePosition: { x: 140, y: 60 }, targetPosition: { x: 220, y: 140 } });
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  // Hover a few pixels off the 1px line, away from the overlapping rectangle.
  await view.hover({ position: { x: 100, y: 86 } });
  await expect(page.locator("#overlay rect.hover")).toHaveCount(1);
  // 6 screen-pixel tolerance selects the thin line.
  await view.click({ position: { x: 100, y: 86 } });
  await expect(selBox(page)).toHaveCount(1);
  await expect(page.locator("#popover")).toBeVisible();
  // Alt-click on the overlap cycles to the other object.
  const first = await page.locator('#tree [aria-selected="true"]').textContent();
  await view.click({ position: { x: 180, y: 80 }, modifiers: ["Alt"] });
  await expect(selBox(page)).toHaveCount(1);
  const second = await page.locator('#tree [aria-selected="true"]').textContent();
  expect(second).not.toEqual(first);
});

test("custom colours allocate a slot from 48, show the cost, and undo", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await page.locator("#fill-chip").click();
  const pop = page.locator("#palette-pop");
  await expect(pop).toBeVisible();
  await pop.getByRole("tab", { name: "Solid" }).click();
  await pop.locator("#palette-custom").click();
  await pop.locator("#custom-hex").fill("#336699");
  await expect(pop.locator("#custom-cost")).toHaveText(/^\d+ B$/);
  await pop.getByRole("button", { name: "Use colour" }).click();
  await page.locator("#fill-chip").click();
  await expect(page.locator("#palette-pop")).toContainText("Document colours");
  await page.keyboard.press("Escape");
  await page.locator("#undo").click();
  await expect(page.locator("#tree")).not.toContainText("COLOR");
});

test("Bold on the text tool is a heavier pen on futural, not a multi-stroke face", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await page.locator("#label").fill("CQ");
  await page.locator("#text-style").selectOption("title");
  await expect(page.locator('#font-tool select[aria-label="Hershey face"]')).toHaveValue("0");
  expect(Number(await page.locator("#text-width").inputValue())).toBeGreaterThanOrEqual(3);
  await page.locator("#view").click({ position: { x: 120, y: 90 } });
  await expect(page.locator("#tree .node-line").filter({ hasText: /^FONT/ })).toHaveText(/FONT\s*0/);
  await expect(page.locator("#tree .node-line").filter({ hasText: /^WIDTH/ })).toHaveText(/WIDTH\s*[3-9]/);
  await pickTool(page, "text");
  await page.locator("#text-style").selectOption("body");
  await page.locator('#font-tool select[aria-label="Font family"]').selectOption("hershey");
  await page.locator('#font-tool select[aria-label="Hershey face"]').selectOption("1");
  await page.locator("#text-width").fill("3");
  await page.locator("#text-width").dispatchEvent("change");
});

function boxesOverlap(a, b) {
  return a && b && a.x < b.x + b.width && a.x + a.width > b.x && a.y < b.y + b.height && a.y + a.height > b.y;
}

test("the text tool shows no multi-stroke warning note", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await page.locator('#font-tool select[aria-label="Hershey face"]').selectOption("3");
  await page.locator("#text-width").fill("3");
  await page.locator("#text-width").dispatchEvent("change");
  await expect(page.locator("#text-face-warn")).toHaveCount(0);
  // The Hershey face list itself names "futuram (hollow bold)"; only a note counts.
  const notes = await page.locator("#draw-panel").evaluate(el => [...el.querySelectorAll("*")]
    .filter(n => !n.closest("select") && n.children.length === 0 && n.checkVisibility())
    .map(n => n.textContent).join(" "));
  expect(notes).not.toMatch(/hollow|already drawn with several strokes/i);
});

test("the Parts tab shows a named parts tree, not Art or Templates", async ({ page }) => {
  await blank(page);
  await page.getByRole("button", { name: "Library section: schematic parts" }).click();
  const tree = page.locator("#parts-tree");
  await expect(tree).toBeInViewport();
  await expect(tree.locator(".lib-branch > summary .lib-branch-name").first()).toHaveText("Passive components");
  await expect(tree.locator(".lib-branch > summary .lib-branch-name")).toContainText(["Passive components", "Semiconductors", "Logic and digital"]);
  await expect(tree.locator(".lib-branch > summary .lib-branch-icon svg").first()).toBeVisible();
  await expect(tree).not.toContainText(/^(passive|diode|ic)$/m);
  const art = await page.locator("#art-library").boundingBox();
  const treeBox = await tree.boundingBox();
  expect(treeBox.width).toBeGreaterThan(80);
  // Art and Templates stay out of the way of the Parts tree.
  if (art) expect(art.y).toBeGreaterThan(treeBox.y + treeBox.height - 1);
  await expect(page.locator("#library-browser")).toHaveAttribute("data-lib", "parts");
});

test("the selection description sits off the selected object", async ({ page }) => {
  await blank(page);
  const view = page.locator("#view");
  await pickTool(page, "rect");
  await view.dragTo(view, { sourcePosition: { x: 140, y: 100 }, targetPosition: { x: 280, y: 200 } });
  await page.keyboard.press("Escape");
  await view.click({ position: { x: 200, y: 140 } });
  const chip = page.locator("#popover");
  await expect(chip).toBeVisible();
  const sel = await selBox(page).boundingBox();
  const pop = await chip.boundingBox();
  expect(boxesOverlap(sel, pop)).toBeFalsy();
});

test("Classic QSL shows the preview beside the first field", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 850 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await pickLook(page, { template: 1 });
  const call = page.locator("#qso-form input").first();
  const preview = page.locator("#picture svg.recv");
  await expect(preview).toBeInViewport();
  const field = await call.boundingBox();
  expect((await preview.boundingBox()).x).toBeGreaterThanOrEqual(field.x + field.width);
  await expect(call).toBeFocused();
  await expect(call).toBeInViewport();
});

test("a hidden object after the map stays hidden when a map add-on is inserted", async ({ page }) => {
  const doc = blankDoc(380, 240);
  doc.chunks[1].ops = [
    ["MAPVIEW", [10, 10], 360, 220, 3600000, -8300000, 3520000, -8200000, 0, 0],
    ["GEOMARK", 3559500, -8255100, 0, "Field net"],
    ["LINE", [5, 5], [30, 30]],
  ];
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#file").setInputFiles({ name: "map.sbrd", mimeType: "application/octet-stream", buffer: Buffer.from(core.encode(JSON.stringify(doc))) });
  await expect(page.locator("#name")).toHaveText("map.sbrd");
  await page.getByRole("button", { name: "Edit", exact: true }).click();
  await openAdvanced(page);
  const node = text => page.locator("#tree .node-line").filter({ hasText: text }).first();
  const eye = text => node(text).locator("..").locator(".eye");
  await expect(node("Field net")).toBeVisible();
  await eye("Field net").click();
  await expect(eye("Field net")).toHaveText("show");
  await node(/^MAPVIEW|^Map/).click();
  await page.locator("#map-addon-picker").selectOption("MSCALE");
  await expect(node("MSCALE")).toBeVisible();
  await expect(eye("Field net")).toHaveText("show");
});
