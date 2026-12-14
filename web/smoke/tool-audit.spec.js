import { test, expect } from "@playwright/test";
import { pickTool, openLibBranch } from "./tool-helper.mjs";

test.use({ serviceWorkers: "block" });

async function blank(page) {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}

async function drag(page, x1, y1, x2, y2) {
  await page.locator("#view").dragTo(page.locator("#view"), {
    sourcePosition: { x: x1, y: y1 },
    targetPosition: { x: x2, y: y2 },
  });
}

const TOOLS = [
  ["select", "V", []],
  ["line", "L", ["#width", "#line-style", "#stroke-section"]],
  ["polyline", "P", ["#width", "#line-style", "#finish-points"]],
  ["arrow", "A", ["#width", "#line-style", "#arrow-curved"]],
  ["arc", "U", ["#width", "#line-style", "#finish-points"]],
  ["pencil", "Y", ["#width", "#line-style", "#smooth"]],
  ["dim", "D", ["#width", "#line-style"]],
  ["rect", "R", ["#width", "#line-style"]],
  ["fill", "F", ["#fill-section #fill-chip"]],
  ["eyedrop", "O", ["#fill-section #fill-chip"]],
  ["ellipse", "E", ["#width", "#line-style"]],
  ["circle", "C", ["#width", "#line-style"]],
  ["text", "T", ['#font-tool select[aria-label="Font family"]', "#text-size", "#text-section [data-halign='1']", "#text-section [data-valign='0']", "#text-chars"]],
  ["icon", "S", ["#icon-scale", "#icon-angle"]],
  ["part", "K", []],
  ["image", "I", ["#image-file"]],
  ["qr", "Q", ["#label"]],
  ["chart", "B", []],
  ["pin", "N", ["#label"]],
  ["path", "H", ["#finish-points", "#line-style"]],
];

test("every toolbar tool shows its shortcut and the options that belong to it", async ({ page }) => {
  await blank(page);
  await expect(page.locator("#opt-select-all")).toHaveCount(0);
  await expect(page.locator("#arrange-section")).toBeHidden();
  await expect(page.locator("#edit-section")).toBeHidden();
  for (const [id, key, selectors] of TOOLS) {
    await pickTool(page, id);
    const btn = page.locator(`[data-tool="${id}"]`);
    await expect(btn).toHaveAttribute("title", new RegExp(`\\(${key}\\)`));
    for (const sel of selectors) await expect(page.locator(sel)).toBeVisible();
  }
  await pickTool(page, "rect");
  await expect(page.locator("#art-panel > summary")).toHaveText(/^Art$/);
  await expect(page.locator("#library-browser")).not.toContainText("app-bundled");
  await expect(page.locator("#library-browser")).not.toContainText("ordinary drawing commands");
});

test("Arrange and Edit appear only with a selection, use icons, and hide what does not apply", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await drag(page, 40, 60, 120, 140);
  await pickTool(page, "rect");
  await drag(page, 160, 80, 250, 200);
  await expect(page.locator("#edit-section")).toBeVisible();
  await expect(page.locator("#align-set")).toBeHidden();
  // Tools are sticky: the first Escape returns to Select, the second clears the selection.
  await page.keyboard.press("Escape");
  await expect(page.locator('[data-tool="select"]')).toHaveAttribute("aria-pressed", "true");
  await page.keyboard.press("Escape");
  await expect(page.locator("#arrange-section")).toBeHidden();
  await expect(page.locator("#edit-section")).toBeHidden();
  await page.keyboard.press("Control+A");
  await expect(page.locator("#arrange-section")).toBeVisible();
  await expect(page.locator("#edit-section")).toBeVisible();
  await expect(page.locator("#align-set")).toBeVisible();
  await expect(page.locator("#dist-set")).toBeHidden();
  await expect(page.locator("#opt-group")).toBeVisible();
  await expect(page.locator("#opt-ungroup")).toBeHidden();
  await expect(page.locator("#opt-dup")).toHaveAttribute("title", /Ctrl\+D/);
  await expect(page.locator("#opt-delete")).toHaveAttribute("title", /Del/);
  await page.locator("#align-set [data-align='top']").click();
  await expect(page.locator("#status")).toContainText("Edited");
  await page.keyboard.press("Escape");
  await expect(page.locator("#arrange-section")).toBeHidden();
  await expect(page.locator("#edit-section")).toBeHidden();
  await page.locator("#view").click({ position: { x: 80, y: 100 } });
  await expect(page.locator("#width")).toBeVisible();
  await expect(page.locator("#line-style")).toBeVisible();
  await expect(page.locator("#align-set")).toBeHidden();
  await expect(page.locator("#edit-section")).toBeVisible();
  await page.locator("#width").fill("4");
  await page.locator("#width").press("Enter");
  await expect(page.locator("#tree .node-line").filter({ hasText: /WIDTH\s*4/ })).toHaveCount(1);
});

test("text align includes vertical, the bar wraps at 1280×800, and symbols keep 1/16 scale", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await expect(page.locator("#text-chars")).toBeVisible();
  const fits = await page.locator("#draw-panel").evaluate(el => el.scrollWidth <= el.clientWidth + 1);
  expect(fits).toBe(true);
  await page.locator("#label").fill("CQ");
  await page.locator("#text-section [data-halign='1']").click();
  await page.locator("#text-section [data-valign='2']").click();
  await page.locator('#font-tool select[aria-label="Font family"]').selectOption("hershey");
  await page.locator('#font-tool select[aria-label="Hershey face"]').selectOption("5");
  await page.locator('#font-tool select[aria-label="Hershey face"]').selectOption("7");
  await expect(page.locator('#font-tool select[aria-label="Hershey face"]')).toHaveValue("7");
  await page.locator("#text-chars").click();
  await page.locator("#char-pop").getByRole("button", { name: "°", exact: true }).click();
  await expect(page.locator("#label")).toHaveValue("CQ°");
  await page.locator("#view").click({ position: { x: 140, y: 90 } });
  await expect(page.locator("#tree")).toContainText("TALIGN");
  await expect(page.locator("#tree")).toContainText("FONT");

  await pickTool(page, "icon");
  await expect(page.locator("#icon-scale")).toHaveValue("16");
  await page.locator("#icon-scale").fill("32");
  await page.locator("#icon-angle").fill("90");
  const symbols = page.locator("#libraries .lib-item").first();
  if (await symbols.count()) await symbols.click();
  await page.locator("#view").click({ position: { x: 200, y: 160 } });
  await expect(page.locator("#tree")).toContainText("USE");
  await expect(page.locator("#tree")).toContainText("ROTATE");
});

test("eyedropper samples a fill into the fill chip", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await page.locator("#fill-chip").click();
  await page.getByRole("tab", { name: "Solid" }).click();
  await page.locator("#palette-standard-5").click();
  await drag(page, 50, 50, 160, 140);
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await page.keyboard.press("o");
  await expect(page.locator("#tool-eyedrop")).toHaveAttribute("aria-pressed", "true");
  await page.locator("#fill-chip").click();
  await page.getByRole("tab", { name: "None" }).click();
  await page.getByRole("tab", { name: "None" }).press("Escape");
  await expect(page.locator("#fill-chip")).toHaveAttribute("title", /None/);
  await page.locator("#view").click({ position: { x: 80, y: 80 } });
  await expect(page.locator("#fill-chip")).toHaveAttribute("title", /Red/i);
});

test("the selection chip uses a plain-English name, not a raw opcode", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await drag(page, 80, 80, 200, 160);
  const chip = page.locator("#popover");
  await expect(chip).toBeVisible();
  await expect(chip).toHaveText(/Rectangle/);
  await expect(chip).not.toContainText("PUSH");
  await expect(chip).not.toContainText("TRANSLATE");
  await page.locator("#libraries").getByRole("button", { name: "Tower", exact: true }).click();
  await page.locator("#view").click({ position: { x: 240, y: 180 } });
  await expect(chip).toContainText(/Symbol:\s*tower|tower/);
  await expect(chip).not.toContainText("PUSH");
  await expect(chip).not.toContainText("USE");
});
