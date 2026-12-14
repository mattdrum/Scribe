import { test, expect } from "@playwright/test";
import { pickTool } from "./tool-helper.mjs";

// The colour chips and options bar show and edit the selected object's style;
// with nothing selected they hold the defaults for the next object.
test.use({ serviceWorkers: "block" });

async function blank(page) {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}
const drag = (page, x1, y1, x2, y2) => page.locator("#view").dragTo(page.locator("#view"), { sourcePosition: { x: x1, y: y1 }, targetPosition: { x: x2, y: y2 } });
async function pick(page, chip, name) {
  await page.locator(chip).click();
  const pop = page.locator("#palette-pop");
  await pop.waitFor();
  if (chip === "#fill-chip") await pop.getByRole("tab", { name: name === "none" ? "None" : "Solid" }).click();
  else await expect(pop.getByRole("tablist")).toHaveCount(0);
  if (name === "none") await pop.locator("button.none-swatch").click();
  else await pop.locator(`.swatches button[title$="· ${name}"]`).first().click();
  await expect(pop).toHaveCount(0);
}
const chipTitle = (page, id) => page.locator(id).getAttribute("title");

test("selected objects show and edit their own fill, stroke and width; defaults return on deselect", async ({ page }) => {
  await blank(page);
  // Defaults: red stroke, yellow fill, width 3 for the first rectangle.
  await pickTool(page, "rect");
  await pick(page, "#stroke-chip", "Red");
  await pick(page, "#fill-chip", "Yellow");
  await page.locator("#width").fill("3");
  await page.locator("#width").press("Enter");
  await drag(page, 80, 80, 200, 160);
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  // Second rectangle: blue stroke, no fill, width 1.
  await pickTool(page, "rect");
  await pick(page, "#stroke-chip", "Blue");
  await pick(page, "#fill-chip", "none");
  await page.locator("#width").fill("1");
  await page.locator("#width").press("Enter");
  await drag(page, 300, 80, 420, 160);
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");

  // Selecting the first rectangle shows its colours and width.
  await page.locator("#view").click({ position: { x: 82, y: 120 } });
  await expect.poll(() => chipTitle(page, "#stroke-chip")).toMatch(/Red/);
  await expect.poll(() => chipTitle(page, "#fill-chip")).toMatch(/Yellow/);
  await expect(page.locator("#width")).toHaveValue("3");
  // Selecting the second one shows none for fill.
  await page.locator("#view").click({ position: { x: 302, y: 120 } });
  await expect.poll(() => chipTitle(page, "#fill-chip")).toMatch(/None/);
  await expect.poll(() => chipTitle(page, "#stroke-chip")).toMatch(/Blue/);

  // Editing the selection changes the object immediately and undoes.
  await pick(page, "#fill-chip", "Lime");
  await expect(page.locator("#tree")).toContainText(/FILL\s*9/);
  await page.keyboard.press("Control+z");
  await expect.poll(() => chipTitle(page, "#fill-chip")).toMatch(/None/);

  // Mixed selection shows a mixed chip.
  await page.keyboard.press("Control+a");
  await expect(page.locator("#fill-chip")).toHaveClass(/mixed/);
  await expect.poll(() => chipTitle(page, "#fill-chip")).toMatch(/Mixed/);
  await pick(page, "#stroke-chip", "Green");
  await expect(page.locator("#stroke-chip")).not.toHaveClass(/mixed/);

  // Deselecting restores the defaults for the next object (blue, none, width 1).
  await page.keyboard.press("Escape");
  await expect.poll(() => chipTitle(page, "#stroke-chip")).toMatch(/Blue/);
  await expect.poll(() => chipTitle(page, "#fill-chip")).toMatch(/None/);
});

test("text objects show their text colour on the stroke chip", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await pick(page, "#stroke-chip", "Maroon");
  await page.locator("#label").fill("CQ");
  await page.locator("#view").click({ position: { x: 150, y: 120 } });
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await pickTool(page, "text");
  await pick(page, "#stroke-chip", "Navy");
  await pickTool(page, "select");
  await page.locator("#view").click({ position: { x: 154, y: 114 } });
  await expect.poll(() => chipTitle(page, "#stroke-chip")).toMatch(/Maroon/);
});
