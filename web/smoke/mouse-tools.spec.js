import { fileURLToPath } from "node:url";
import { test, expect } from "@playwright/test";
import { pickTool } from "./tool-helper.mjs";

// Mouse-first tools: tables, map views, the right-click menu and a steady options bar.
test.use({ serviceWorkers: "block" });

async function blank(page) {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}
const drag = (page, x1, y1, x2, y2) => page.locator("#view").dragTo(page.locator("#view"), { sourcePosition: { x: x1, y: y1 }, targetPosition: { x: x2, y: y2 } });

const qslCard = "../../samples/gallery/qsl_card/qsl_card.sbrd";

async function editFile(page, path) {
  await blank(page);
  const file = new URL(path, import.meta.url);
  await page.locator("#file").setInputFiles(fileURLToPath(file));
  await expect(page.locator("#name")).toHaveText(file.pathname.split("/").pop());
  await page.getByRole("button", { name: "Edit", exact: true }).first().click();
  await page.locator("#zoom-level").selectOption("1");
}

const selection = page => page.locator("#overlay rect.sel").evaluate(el => {
  const { x, y, width, height } = el.getBBox();
  return { x, y, width, height };
});

test("map label clicks select each W1QTH pin and frame its marker", async ({ page }) => {
  await editFile(page, "./fixtures/map-pins.sbrd");
  const pins = page.locator(".layer-row", { hasText: "Pin: W1QTH" });
  await expect(pins).toHaveCount(2);
  // Layers are front to back. Each label is east of its marker.
  for (const [index, x, y, markerX] of [[1, 166, 96, 128], [0, 322, 184, 272]]) {
    await page.locator("#picture svg.recv").click({ position: { x, y } });
    await expect(pins.nth(index)).toHaveAttribute("aria-selected", "true");
    const frame = await selection(page);
    expect(frame.x).toBeLessThan(markerX);
    expect(frame.x + frame.width).toBeGreaterThan(x);
    expect(frame.y).toBeLessThan(y);
    expect(frame.y + frame.height).toBeGreaterThan(y);
    await expect(page.locator("#overlay .handle")).toHaveCount(9);
  }
  await page.locator("#picture svg.recv").click({ position: { x: 128, y: 96 } });
  await expect(pins.nth(1)).toHaveAttribute("aria-selected", "true");
});

test("dragging a selected pin label moves its marker and undo restores it", async ({ page }) => {
  await editFile(page, "./fixtures/map-pins.sbrd");
  const snap = page.getByRole("button", { name: "Snap on/off", exact: true });
  if (await snap.getAttribute("aria-pressed") === "true") await snap.click();
  const svg = page.locator("#picture svg.recv");
  await svg.click({ position: { x: 166, y: 96 } });
  const before = await selection(page);
  const { x, y } = await svg.boundingBox();
  await page.mouse.move(x + 166, y + 96);
  await page.mouse.down();
  await page.mouse.move(x + 206, y + 128, { steps: 5 });
  await page.mouse.up();
  const after = await selection(page);
  expect(after.x - before.x).toBeCloseTo(40, 0);
  expect(after.y - before.y).toBeCloseTo(32, 0);
  await page.keyboard.press("Control+z");
  expect(await selection(page)).toEqual(before);
});

test("the globe's southeast handle resizes it over a table", async ({ page }) => {
  await editFile(page, qslCard);
  const snap = page.getByRole("button", { name: "Snap on/off", exact: true });
  if (await snap.getAttribute("aria-pressed") === "true") await snap.click();
  const table = page.locator(".layer-row", { hasText: "Table 2×6" });
  const globe = page.locator(".layer-row", { hasText: "Symbol: globe" });
  await table.locator(".layer-name").click();
  const tableBefore = await selection(page);
  await globe.locator(".layer-name").click();
  const picture = page.locator("#picture svg.recv");
  const move = async (x, y, dx, dy) => {
    const origin = await picture.boundingBox();
    await page.mouse.move(origin.x + x, origin.y + y);
    await page.mouse.down();
    await page.mouse.move(origin.x + x + dx, origin.y + y + dy, { steps: 4 });
    await page.mouse.up();
  };
  await move(590, 46, -110, 242);
  const before = await selection(page);
  expect(before).toMatchObject({ x: 444, y: 252, width: 72, height: 72 });
  await move(512, 320, 40, 30);
  await expect(globe).toHaveAttribute("aria-selected", "true");
  const after = await selection(page);
  expect(after.width).toBeGreaterThan(before.width);
  expect(after.height).toBeGreaterThan(before.height);
  await table.locator(".layer-name").click();
  expect(await selection(page)).toEqual(tableBefore);
});

test("the K2XYZ frame encloses the painted glyphs at both zoom levels", async ({ page }) => {
  await editFile(page, qslCard);
  await page.locator(".layer-row", { hasText: "Text: K2XYZ" }).first().locator(".layer-name").click();
  // The front run has WIDTH 16, which paints an 8-unit round stroke.
  const glyphs = page.locator('#picture svg.recv path[stroke-width="8"][stroke-linecap="round"]');
  await expect(glyphs).toHaveCount(1);
  for (const zoom of ["1", "2"]) {
    await page.locator("#zoom-level").selectOption(zoom);
    const ink = await glyphs.evaluate(el => {
      const r = el.getBoundingClientRect(), scale = el.getScreenCTM().a;
      const pen = Number(el.getAttribute("stroke-width")) * scale / 2;
      return { left: r.left - pen, top: r.top - pen, right: r.right + pen, bottom: r.bottom + pen, scale };
    });
    expect(ink.scale).toBeCloseTo(Number(zoom));
    const frame = await page.locator("#overlay rect.sel").evaluate(el => el.getBoundingClientRect().toJSON());
    for (const edge of ["left", "top", "right", "bottom"]) expect(frame[edge]).toBeCloseTo(ink[edge], 1);
  }
});

test("dragging the centre of a small QSL label moves it at 100% zoom", async ({ page }) => {
  await editFile(page, qslCard);
  const snap = page.getByRole("button", { name: "Snap on/off", exact: true });
  if (await snap.getAttribute("aria-pressed") === "true") await snap.click();
  const label = page.locator(".layer-row", { hasText: "Text: SCRIBE" });
  await label.locator(".layer-name").click();
  const before = await selection(page);
  const frame = await page.locator("#overlay rect.sel").boundingBox();
  expect(frame.height).toBeLessThan(22);
  const x = frame.x + frame.width / 2, y = frame.y + frame.height / 2;
  const dx = 32, dy = 24;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + dx, y + dy, { steps: 4 });
  await page.mouse.up();
  await expect(label).toHaveAttribute("aria-selected", "true");
  const after = await selection(page);
  expect(after.x).toBeCloseTo(before.x + dx);
  expect(after.y).toBeCloseTo(before.y + dy);
  expect(after.width).toBeCloseTo(before.width);
  expect(after.height).toBeCloseTo(before.height);
});

test("table tool: grid picker, drag to size, type in cells, add rows and columns", async ({ page }) => {
  await blank(page);
  await pickTool(page, "table");
  await page.locator("#table-size-btn").click();
  await page.locator('#table-grid button[data-r="2"][data-c="3"]').click();
  await expect(page.locator("#table-size")).toHaveText("2 × 3");
  await drag(page, 100, 100, 400, 180);
  await expect(page.locator("#status")).toContainText("Edited");
  await expect(page.locator("#tree")).toContainText("TABLE");
  // Double-click a cell of the selected table to edit it (a single click now selects or cycles layers); Tab moves to the next cell.
  await page.locator("#view").dblclick({ position: { x: 140, y: 120 } });
  const cell = page.locator("#cell-editor");
  await expect(cell).toBeVisible();
  await cell.fill("W1AW");
  await cell.press("Tab");
  await expect(page.locator("#cell-editor")).toBeVisible();
  await page.locator("#cell-editor").fill("K2XYZ");
  await page.locator("#cell-editor").press("Enter");
  await page.keyboard.press("Escape");
  await expect(page.locator("#cell-editor")).toHaveCount(0);
  await expect(page.locator("#status")).not.toContainText("failed");
  await expect(page.locator("#table-section")).toHaveClass(/has-table/);
  await page.locator("#table-add-row").click();
  await expect(page.locator("#table-size")).toHaveText("3 × 3");
  // Right-click a cell for row and column commands.
  await page.locator("#view").click({ button: "right", position: { x: 140, y: 120 } });
  await page.locator("#context-menu button", { hasText: "Insert column right" }).click();
  await expect(page.locator("#table-size")).toHaveText("3 × 4");
  await page.locator("#bar-undo").click();
  await expect(page.locator("#table-size")).toHaveText("3 × 3");
});

test("map view tool: drag a frame, find a place, enter a grid, pan by dragging", async ({ page }) => {
  await blank(page);
  await pickTool(page, "mapview");
  await drag(page, 100, 80, 460, 300);
  await expect(page.locator("#tree")).toContainText("MAPVIEW");
  await expect(page.locator("#map-grid")).toHaveValue("FN31pr");
  await expect(page.locator("#map-centre")).toContainText("°N");
  await page.locator("#map-search").fill("Hartford");
  await page.locator("#map-results button").first().click();
  await expect(page.locator("#status")).toContainText("Hartford");
  await page.locator("#map-grid").fill("FN42");
  await page.locator("#map-grid").press("Enter");
  await expect(page.locator("#map-grid")).toHaveValue(/^FN42/);
  const before = await page.locator("#map-centre").textContent();
  await drag(page, 300, 200, 220, 160);
  await expect(page.locator("#map-centre")).not.toHaveText(before);
  await page.locator("#map-zoom-in").click();
  await expect(page.locator("#status")).toContainText("Zoomed in");
});

test("right-click Select below reaches an object under another", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await drag(page, 100, 100, 260, 220);
  await page.keyboard.press("Escape"); await page.keyboard.press("Escape");
  await pickTool(page, "rect");
  await drag(page, 150, 140, 320, 260);
  await page.keyboard.press("Escape"); await page.keyboard.press("Escape");
  await page.locator("#view").click({ button: "right", position: { x: 200, y: 180 } });
  const below = page.locator("#context-menu button", { hasText: "Select below" });
  await expect(below).toContainText("of 2");
  await below.click();
  await expect(page.locator("#status")).toContainText("Layer 2 of 2");
  await expect(page.locator("#context-menu")).toBeHidden();
});

test("the options bar keeps one height for every tool", async ({ page }) => {
  await blank(page);
  const heights = new Set();
  for (const tool of ["select", "rect", "line", "text", "table", "mapview", "pencil", "icon"]) {
    await pickTool(page, tool);
    heights.add(Math.round((await page.locator("#draw-panel").boundingBox()).height));
  }
  expect([...heights]).toHaveLength(1);
});

test("layers panel: one named row per object, front on top, eye, lock, rename, reorder", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await drag(page, 100, 100, 220, 200);
  await page.keyboard.press("Escape"); await page.keyboard.press("Escape");
  await pickTool(page, "text");
  await page.locator("#label").fill("W1AW");
  await page.locator("#view").click({ position: { x: 400, y: 150 } });
  await page.keyboard.press("Escape"); await page.keyboard.press("Escape");
  const tab = page.locator('.dock-tabs [data-dock="tree-panel"]');
  if (await tab.isVisible()) await tab.click();
  const rows = page.locator("#layers .layer-row");
  await expect(rows).toHaveCount(2);
  await expect(rows.nth(0)).toContainText("Text: W1AW");
  await expect(rows.nth(1)).toContainText("Rectangle");
  await expect(page.locator("#advanced-tree")).not.toHaveAttribute("open", "");
  await expect(page.locator("#tree")).toBeHidden();
  // Row selection syncs with the canvas.
  await rows.nth(1).click();
  await expect(rows.nth(1)).toHaveAttribute("aria-selected", "true");
  await page.locator("#view").click({ position: { x: 400, y: 150 } });
  await expect(rows.nth(0)).toHaveAttribute("aria-selected", "true");
  // Lock stops canvas picks; the eye hides the object.
  await page.locator("#view").click({ position: { x: 600, y: 400 } });
  await rows.nth(1).locator(".layer-lock").click();
  await page.locator("#view").click({ position: { x: 102, y: 150 } });
  await expect(rows.nth(1)).toHaveAttribute("aria-selected", "false");
  await rows.nth(1).locator(".layer-lock").click();
  await rows.nth(0).locator(".layer-eye").click();
  await expect(rows.nth(0)).toHaveClass(/is-hidden/);
  await rows.nth(0).locator(".layer-eye").click();
  // Double-click renames.
  await rows.nth(1).dblclick();
  await page.locator(".layer-rename").fill("Frame");
  await page.locator(".layer-rename").press("Enter");
  await expect(rows.nth(1)).toContainText("Frame");
  // Drag the rectangle above the text: it moves to the front.
  await rows.nth(1).dragTo(rows.nth(0), { targetPosition: { x: 40, y: 3 } });
  await expect(rows.nth(0)).toContainText("Frame");
  // Right-click a row for object commands.
  await rows.nth(0).click({ button: "right" });
  await expect(page.locator("#context-menu")).toContainText("Send back");
  await page.locator("#context-menu button", { hasText: "Duplicate" }).click();
  await expect(rows).toHaveCount(3);
});

test("insert menu lists every object type and opens a real tool or picker", async ({ page }) => {
  await blank(page);
  const menu = page.locator("#menubar details.mb-menu", { has: page.locator("summary", { hasText: "Insert" }) });
  await menu.locator("summary").click();
  const items = await menu.locator(".mb-list button").allTextContents();
  for (const want of ["Table", "Chart or graph", "Shape", "Line or arrow", "Path or curve", "Text on a path", "Map view", "Map path",
    "Schematic (new circuit)", "Link or hot region", "Form field", "Audio or CW clip…", "Animation", "New page", "Any command…"])
    expect(items).toContain(want);
  expect(items.at(-1)).toBe("Any command…");
  expect(items.join("|")).not.toMatch(/Gauge/);
  await menu.locator(".mb-list button", { hasText: "Shape" }).click();
  await expect(page.locator('[data-tool="rect"]')).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator('#tools .tool-group[data-group="shapes"] .flyout')).toBeVisible();
});

test("curve, polygon, text on a path, link and form field are mouse tools", async ({ page }) => {
  await blank(page);
  const view = page.locator("#view");
  await pickTool(page, "curve");
  for (const [x, y] of [[80, 300], [160, 240], [240, 320], [320, 250]]) await view.click({ position: { x, y } });
  await page.getByRole("button", { name: "Finish", exact: true }).click();
  await expect(page.locator("#tree")).toContainText("P_CATMULL");
  await pickTool(page, "polygon");
  await page.locator("#poly-star").check();
  await drag(page, 450, 120, 500, 120);
  await expect(page.locator("#tree")).toContainText("POLYGON");
  await expect(page.locator("#layers")).toContainText("Polygon");
  await pickTool(page, "textpath");
  await page.locator("#label").fill("W1AW NEWINGTON");
  for (const [x, y] of [[80, 420], [200, 380], [320, 420]]) await view.click({ position: { x, y } });
  await page.getByRole("button", { name: "Finish", exact: true }).click();
  await expect(page.locator("#tree")).toContainText("TEXTPATH");
  await expect(page.locator("#layers")).toContainText("Text path: W1AW NEWINGTON");
  await pickTool(page, "link");
  await page.locator("#link-action").selectOption("1");
  await page.locator("#link-target").fill("1");
  await drag(page, 560, 300, 680, 340);
  await expect(page.locator("#tree")).toContainText("LINK");
  await expect(page.locator("#overlay .link-zone")).toHaveCount(1);
  await pickTool(page, "field");
  await page.locator("#label").fill("Call sign");
  await drag(page, 560, 400, 720, 430);
  await expect(page.locator("#layers")).toContainText("Call sign");
  await expect(page.locator("#status")).not.toContainText("failed");
});

test("chart data previews a typed value and pastes a labelled table as one edit", async ({ page }) => {
  await blank(page);
  await pickTool(page, "chart");
  await drag(page, 100, 100, 340, 260);
  await page.locator("#chart-data-btn").click();
  const grid = page.locator("#chart-grid-table");
  const first = grid.locator('[data-r="0"][data-s="0"]');
  const picture = page.locator("#picture svg.recv");
  const before = await picture.innerHTML();
  await first.fill("23");
  await expect.poll(() => picture.innerHTML()).not.toBe(before);
  await first.press("Tab");
  await page.locator("#chart-x").fill("Day");
  await page.locator("#chart-y").fill("Volts");
  const paste = page.locator("#chart-paste");
  await paste.focus();
  const insert = text => paste.evaluate((el, text) => {
    const data = new DataTransfer();
    data.setData("text/plain", text);
    el.dispatchEvent(new ClipboardEvent("paste", { clipboardData: data, bubbles: true, cancelable: true }));
  }, text);
  await insert('East,"West, hill"\n1.125,-3\n2,4');
  await expect(grid.locator("tbody tr")).toHaveCount(2);
  const cell = page.getByRole("textbox", { name: "West, hill, Day 1, Volts" });
  await expect(cell).toHaveValue("-3");
  await cell.click();
  await cell.press("ArrowUp");
  await paste.focus();
  await expect(cell).toHaveValue("-3");
  await insert("1\t2\n3");
  await expect(page.locator("#chart-error")).toContainText("same number");
  await expect(first).toHaveValue("1.125");
  await page.locator("#chart-data-close").click();
  await page.keyboard.press("Control+z");
  await expect(page.locator("#status")).toContainText("Undone");
  await page.locator("#chart-data-btn").click();
  await expect(first).toHaveValue("23");
  await expect(grid.locator("tbody tr")).toHaveCount(5);
});

test("convert a chart to editable shapes and undo without removing its dataset", async ({ page }) => {
  await blank(page);
  await pickTool(page, "chart");
  await drag(page, 100, 100, 340, 260);
  await page.locator("#chart-data-btn").click();
  await page.locator("#chart-convert").click();
  await expect(page.locator("#status")).toContainText("Converted chart");
  await expect(page.locator("#tree")).not.toContainText("CHART");
  await expect(page.locator("#tree")).toContainText("DATASET");
  await expect(page.locator("#tree")).toContainText("POLYLINE");
  const title = page.locator(".layer-row", { hasText: "Text: Signal" });
  await title.locator(".layer-name").click();
  const before = await selection(page);
  await page.keyboard.press("ArrowRight");
  expect((await selection(page)).x).toBeGreaterThan(before.x);
  await page.keyboard.press("Control+z");
  await page.keyboard.press("Control+z");
  await expect(page.locator("#tree")).toContainText("CHART");
  await expect(page.locator("#tree")).not.toContainText("POLYLINE");
});

test("chart: pick a type, drag to size, edit numbers in the data grid", async ({ page }) => {
  await blank(page);
  await pickTool(page, "chart");
  await page.locator('[data-chart-style="1"]').click();
  await drag(page, 100, 100, 340, 260);
  await expect(page.locator("#tree")).toContainText("CHART");
  await expect(page.locator("#chart-section")).toHaveClass(/has-chart/);
  await expect(page.locator('[data-chart-style="1"]')).toHaveAttribute("aria-pressed", "true");
  await page.locator("#chart-data-btn").click();
  await page.locator('#chart-grid-table input[data-r="0"][data-s="0"]').fill("7.5");
  await page.locator('#chart-grid-table input[data-r="0"][data-s="0"]').press("Tab");
  await expect(page.locator("#status")).toContainText("Chart updated");
  await page.locator("#chart-add-series").click();
  await expect(page.locator("#chart-grid-table th input")).toHaveCount(2);
  await page.locator("#chart-add-row").click();
  await expect(page.locator('#chart-grid-table input[data-s="0"]')).toHaveCount(6);
  await page.locator("#chart-data-close").click();
  await page.locator('[data-chart-style="2"]').click();
  await expect(page.locator('[data-chart-style="2"]')).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#status")).not.toContainText("failed");
});

test("animation: dragging a selection records every object in one undo step", async ({ page }) => {
  await blank(page);
  for (const x of [100, 250]) {
    await pickTool(page, "rect");
    await drag(page, x, 200, x + 60, 250);
    await page.keyboard.press("Escape");
  }
  await drag(page, 60, 160, 360, 300);
  await expect(page.locator("#overlay rect.sel")).toHaveCount(2);
  const menu = page.locator("#menubar details.mb-menu", { has: page.locator("summary", { hasText: "Insert" }) });
  await menu.locator("summary").click();
  await menu.locator(".mb-list button", { hasText: "Animation" }).click();
  const ruler = await page.locator("#tl-ruler").boundingBox();
  await page.mouse.click(ruler.x + ruler.width / 2, ruler.y + ruler.height / 2);
  await drag(page, 130, 225, 210, 265);
  await expect(page.locator("#status")).toContainText("Key at 1.50 s");
  await expect(page.locator(".tl-row")).toHaveCount(2);
  for (const row of await page.locator(".tl-row").all()) await expect(row.locator(".tl-key")).toHaveCount(2);
  await page.keyboard.press("Control+z");
  await expect(page.locator(".tl-row")).toHaveCount(0);
});

test("animation: record a move at the playhead, drag a key, play and loop", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await drag(page, 100, 200, 160, 250);
  await page.keyboard.press("Escape");
  await page.locator("#view").click({ position: { x: 102, y: 225 } });
  const menu = page.locator("#menubar details.mb-menu", { has: page.locator("summary", { hasText: "Insert" }) });
  await menu.locator("summary").click();
  await menu.locator(".mb-list button", { hasText: "Animation" }).click();
  await expect(page.locator("#timeline")).toBeVisible();
  await expect(page.locator("#tl-record")).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#tree")).toContainText("TIMELINE");
  await expect(page.locator("#tree")).toContainText("OBJ");
  // Scrub to the middle, then drag the object: a key lands at the playhead.
  const ruler = await page.locator("#tl-ruler").boundingBox();
  await page.mouse.click(ruler.x + ruler.width * 0.5, ruler.y + ruler.height / 2);
  await expect(page.locator("#tl-time")).toHaveText("1.50 s");
  await drag(page, 130, 225, 330, 225);
  await expect(page.locator("#status")).toContainText("Key at 1.50 s");
  await expect(page.locator(".tl-row .tl-key")).toHaveCount(2);
  // Drag the second key to the end of the track.
  const key = page.locator(".tl-row .tl-key").nth(1);
  const kb = await key.boundingBox();
  const lane = await page.locator(".tl-row .tl-lane").first().boundingBox();
  await page.mouse.move(kb.x + kb.width / 2, kb.y + kb.height / 2);
  await page.mouse.down();
  await page.mouse.move(lane.x + lane.width - 1, kb.y + kb.height / 2, { steps: 5 });
  await page.mouse.up();
  await expect(page.locator("#status")).toContainText("Key moved to 3.00 s");
  await page.locator("#tl-ease").selectOption("0");
  await expect(page.locator("#status")).toContainText("Easing changed");
  await page.locator("#tl-loop").check();
  await page.locator("#tl-play").click();
  await expect(page.locator("#tl-play")).toHaveText("❚❚");
  await page.locator("#tl-play").click();
  await expect(page.locator("#tl-play")).toHaveText("▶");
  await expect(page.locator("#status")).not.toContainText("failed");
});

test("CW clip picker and new page", async ({ page }) => {
  await blank(page);
  const menu = page.locator("#menubar details.mb-menu", { has: page.locator("summary", { hasText: "Insert" }) });
  await menu.locator("summary").click();
  await menu.locator(".mb-list button", { hasText: "Audio or CW clip…" }).click();
  await expect(page.locator("#cw-dialog")).toBeVisible();
  await page.locator("#cw-insert").click();
  await expect(page.locator("#tree")).toContainText("CW");
  await expect(page.locator("#layers")).toContainText("▶ CQ DE W1AW");
  await menu.locator("summary").click();
  await menu.locator(".mb-list button", { hasText: "New page" }).click();
  await expect(page.locator("#status")).toContainText("Page 2 added");
  await expect(page.locator("#page-count")).toContainText("Page 2 of 2");
});

test("Library tabs and subgroups come from the symbol catalog, drawable rows only", async ({ page }) => {
  await blank(page);
  const cat = await page.evaluate(() => fetch("library-catalog.json").then(r => r.json()));
  expect(cat.showPlanned).toBe(false);
  const ids = cat.tabs.flatMap(t => t.groups.flatMap(g => g.items.map(i => i[0])));
  expect(ids.length).toBe(89);
  const lib = page.locator("#libraries");
  await expect(lib.locator('.lib-item[title*="· USE"]')).toHaveCount(ids.length);
  for (const tab of cat.tabs) await expect(lib.locator(".lib-branch > summary .lib-branch-name", { hasText: tab.name }).first()).toBeAttached();
  await expect(lib).not.toContainText(/planned|IEC|library \d/i);
});

test("rectangle corner radius and object opacity live in the options bar and edit a selection", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rounded-rect");
  await expect(page.locator("#rect-corner")).toHaveValue("8");
  await pickTool(page, "rect");
  await expect(page.locator("#rect-corner")).toHaveValue("0");
  await page.locator("#rect-corner").fill("10");
  await page.locator("#rect-corner").dispatchEvent("change");
  await drag(page, 100, 100, 260, 200);
  await expect(page.locator("#tree")).toContainText("RRECT");
  await pickTool(page, "select");
  await page.locator("#view").click({ position: { x: 101, y: 150 } });
  await expect(page.locator("#rect-corner")).toBeVisible();
  await page.locator("#obj-opacity").fill("50");
  await page.locator("#obj-opacity").dispatchEvent("change");
  await expect(page.locator("#tree")).toContainText("ALPHA");
  await page.locator("#rect-corner").fill("0");
  await page.locator("#rect-corner").dispatchEvent("change");
  await expect(page.locator("#tree")).not.toContainText("RRECT");
  await expect(page.locator("#obj-opacity")).toHaveValue("50");
});

test("the Layers panel is on screen beside the Library, and a chart's popover reads as plain numbers", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await pickTool(page, "chart");
  await drag(page, 120, 120, 380, 300);
  await expect(page.locator("#layers .layer-row, #layers [data-layer]").first()).toBeInViewport();
  await expect(page.getByRole("heading", { name: "Layers" })).toBeInViewport();
  await pickTool(page, "select");
  await page.locator("#view").click({ position: { x: 250, y: 210 } });
  const pop = page.locator("#popover");
  await expect(pop).toBeVisible();
  await expect(pop).not.toContainText(/\[\[|\]\]|"S1"/);
  await expect(pop).toContainText(/S1: \d/);
});

test("tester round 2: property edits commit on blur, text beats the shape under it, Forward reorders Layers", async ({ page }) => {
  await blank(page);
  const view = page.locator("#view");
  await pickTool(page, "ellipse");
  await drag(page, 120, 120, 460, 360);
  await pickTool(page, "text");
  await page.locator("#label").fill("W1AW");
  await page.locator("#text-size").fill("48").catch(() => {});
  await view.click({ position: { x: 230, y: 250 } });
  await pickTool(page, "select");
  // The big text sits over the ellipse: clicking its letters selects the text.
  await view.click({ position: { x: 640, y: 440 } });
  await view.click({ position: { x: 245, y: 245 } });
  await expect(page.locator('#layers .layer-row[aria-selected="true"]').first()).toContainText("Text");
  // Property edit: type a name, then click the picture without pressing Return.
  await page.locator("#prop-name").fill("Callsign");
  await view.click({ position: { x: 640, y: 440 } });
  await expect(page.locator("#layers")).toContainText("Callsign");
  // Forward and Back change the Layers order.
  const names = () => page.locator("#layers .layer-row .layer-name").allTextContents();
  const before = await names();
  await view.click({ position: { x: 150, y: 240 } });
  await page.locator("#forward").click();
  const after = await names();
  expect(after).not.toEqual(before);
});

test("tester round 2: New asks before dropping unsaved edits and closes the animation bar", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await drag(page, 100, 100, 260, 200);
  await page.locator("#new").click();
  const dlg = page.locator("#replace-dialog");
  await expect(dlg).toBeVisible();
  await dlg.getByRole("button", { name: "Cancel" }).click();
  await expect(page.locator("#layers")).toContainText("Rectangle");
  await page.getByRole("button", { name: "Insert" }).or(page.locator(".mb-menu > summary", { hasText: "Insert" })).first().click();
  await page.locator('[data-insert="animate"]').click();
  await expect(page.locator("#timeline")).toBeVisible();
  await page.locator("#new").click();
  await dlg.getByRole("button", { name: "Don’t save" }).click();
  await expect(page.locator("#timeline")).toBeHidden();
  await expect(page.locator("#layers .layer-row")).toHaveCount(0);
});

test("tester round 2: chart grid keeps every edit and shows exact values", async ({ page }) => {
  await blank(page);
  await pickTool(page, "chart");
  await drag(page, 100, 100, 380, 300);
  await page.locator("#chart-data-btn").click();
  const cell = r => page.locator(`#chart-grid-table input[data-r="${r}"][data-s="0"]`);
  await cell(0).fill("1.5");
  await cell(1).click();
  await cell(1).fill("2.5");
  await cell(2).click();
  await expect(cell(0)).toHaveValue("1.5");
  await expect(cell(1)).toHaveValue("2.5");
  await expect(cell(3)).toHaveValue("6");
});

test("opening a sample over unsaved edits asks first; Save as new file counts as saved", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await drag(page, 100, 100, 260, 200);
  await page.locator(".lib-tabs button", { hasText: "Samples" }).click();
  const dlg = page.locator("#replace-dialog");
  await page.locator("#samples button").first().click();
  await expect(dlg).toBeVisible();
  await dlg.getByRole("button", { name: "Cancel" }).click();
  await expect(page.locator("#layers")).toContainText("Rectangle");
  await page.locator("#save-new").click();
  await page.locator("#copy-cancel").click();
  await expect(page.locator("#status")).toContainText("Save cancelled");
  await page.locator("#samples button").first().click();
  await expect(dlg).toBeVisible();
  await dlg.getByRole("button", { name: "Cancel" }).click();
  await page.locator("#save-new").click();
  await page.locator("#copy-filename").fill("Field sketch");
  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Save copy" }).click()]);
  expect(download.suggestedFilename()).toBe("Field sketch.sbrd");
  await page.locator("#samples button").first().click();
  await expect(dlg).toBeHidden();
  await expect(page.locator("#layers")).toContainText("Text:");
});

test("the Pin tool stays on with unique labels", async ({ page }) => {
  await blank(page);
  await pickTool(page, "mapview");
  await drag(page, 60, 60, 600, 380);
  await pickTool(page, "pin");
  await page.locator("#view").click({ position: { x: 200, y: 200 } });
  await page.locator("#view").click({ position: { x: 320, y: 240 } });
  await expect(page.locator('[data-tool="pin"]')).toHaveAttribute("aria-pressed", "true");
  const labels = await page.locator("#layers").innerText();
  expect(labels).toMatch(/W1QTH 2/);
});

test("changing the selection between two shapes moves no toolbar group and not the canvas", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await drag(page, 100, 100, 200, 180);
  await drag(page, 300, 100, 400, 180);
  await page.keyboard.press("Escape");
  const pos = () => page.evaluate(() => [...document.querySelectorAll("#draw-panel > :not([hidden])")]
    .map(e => { const r = e.getBoundingClientRect(); return `${e.id || e.className}@${Math.round(r.x)},${Math.round(r.y)}`; }).join("|"));
  const view = page.locator("#view");
  await view.click({ position: { x: 150, y: 140 } });
  const a = await pos(), ya = (await page.locator("#picture svg").boundingBox()).y;
  await view.click({ position: { x: 350, y: 140 } });
  expect(await pos()).toBe(a);
  expect((await page.locator("#picture svg").boundingBox()).y).toBe(ya);
});

test("parts drag from the Library onto the page; LED and Zener draw differently, in dark ink", async ({ page }) => {
  await blank(page);
  await page.getByRole("button", { name: "Library section: schematic parts" }).click();
  await page.getByText("Semiconductors", { exact: true }).click();
  const view = page.locator("#view");
  const dropPart = async name => {
    await page.locator(`.lib-item[title="${name} · Library 9"]:visible`).first().dragTo(view, { targetPosition: { x: 200, y: 200 } });
    await expect(page.locator("#layer-list, #layers").first()).toContainText("Schematic");
  };
  const ink = () => page.evaluate(() => {
    const svg = document.querySelector("#picture svg");
    const cols = [...svg.querySelectorAll("[stroke],[fill]")].flatMap(e => [e.getAttribute("stroke"), e.getAttribute("fill")])
      .filter(c => c && /^#[0-9a-f]{6}$/i.test(c)).map(c => parseInt(c.slice(1, 3), 16) + parseInt(c.slice(3, 5), 16) + parseInt(c.slice(5, 7), 16));
    return { markup: svg.innerHTML, darkest: Math.min(...cols) };
  });
  await dropPart("led");
  const led = await ink();
  expect(led.darkest).toBeLessThan(3 * 0x60);
  await page.keyboard.press("Control+z");
  await dropPart("zener");
  const zener = await ink();
  expect(zener.markup).not.toBe(led.markup);
});

test("a label edit commits on blur to the object it was typed for, even after the selection moves", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await page.locator("#label").fill("W1AW");
  await page.locator("#view").click({ position: { x: 120, y: 120 } });
  await page.keyboard.press("Escape");
  await page.locator("#view").click({ position: { x: 125, y: 118 } });
  const label = page.locator("#label");
  await label.fill("K2XYZ");
  await label.blur();
  await expect(page.locator("#layer-list, #layers").first()).toContainText("K2XYZ");
  await label.fill("WA4XAB");
  await page.locator("#view").click({ position: { x: 500, y: 300 } });
  await expect(page.locator("#layer-list, #layers").first()).toContainText("WA4XAB");
});

test("audio picker filters tunes and inserts an independent, undoable tone", async ({page}) => {
  await blank(page);
  const menu = page.locator("#menubar details.mb-menu", {has: page.locator("summary", {hasText: "Insert"})});
  async function choose(kind) {
    await menu.locator("summary").click();
    await menu.locator('[data-insert="cw"]').click();
    await page.locator("#clip-kind").selectOption(kind);
  }
  await choose("tune");
  await expect(page.locator("#tune-choice option")).toHaveCount(100);
  await page.locator("#tune-search").fill("zzz-no-match");
  await expect(page.locator("#cw-insert")).toBeDisabled();
  await page.locator("#tune-search").fill("birthday");
  await expect(page.locator("#tune-choice option:checked")).toContainText("Happy Birthday");
  await page.locator("#tune-tempo").fill("90");
  await page.locator("#cw-insert").click();
  await expect(page.locator("#tree")).toContainText("NOTES");
  await choose("tone");
  await page.locator("#tone-ms").fill("0");
  await expect(page.locator("#cw-insert")).toBeDisabled();
  await page.locator("#tone-ms").fill("750");
  await page.locator("#cw-insert").click();
  await expect(page.locator("#tree")).toContainText("TONE");
  await page.locator("#undo").click();
  await expect(page.locator("#tree")).not.toContainText("TONE");
  await expect(page.locator("#tree")).toContainText("NOTES");
  await page.locator("#redo").click();
  await expect(page.locator("#tree")).toContainText("TONE");
  await choose("tone");
  await page.keyboard.press("Escape");
  await expect(page.locator("#cw-dialog")).toBeHidden();
  await page.locator("#undo").click();
  await expect(page.locator("#tree")).not.toContainText("TONE");
});
