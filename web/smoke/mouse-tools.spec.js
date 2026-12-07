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

test("table tool: grid picker, drag to size, type in cells, add rows and columns", async ({ page }) => {
  await blank(page);
  await pickTool(page, "table");
  await page.locator("#table-size-btn").click();
  await page.locator('#table-grid button[data-r="2"][data-c="3"]').click();
  await expect(page.locator("#table-size")).toHaveText("2 × 3");
  await drag(page, 100, 100, 400, 180);
  await expect(page.locator("#status")).toContainText("Edited");
  await expect(page.locator("#tree")).toContainText("TABLE");
  // Click a cell of the selected table and type; Tab moves to the next cell.
  await page.locator("#view").click({ position: { x: 140, y: 120 } });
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
