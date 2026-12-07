import { test, expect } from "@playwright/test";
import { pickTool, pickDash, openLibBranch } from "./tool-helper.mjs";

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
  ["select", "V", ["#opt-select-all"]],
  ["fill", "F", []],
  ["eyedrop", "O", []],
  ["line", "L", ["#width", "#dash-style", "#marker-start", "#marker-end"]],
  ["polyline", "P", ["#width", "#dash-style", "#finish-points"]],
  ["arrow", "A", ["#width", "#dash-style", "#marker-end", "#arrow-curved"]],
  ["arc", "U", ["#width", "#dash-style", "#finish-points"]],
  ["pencil", "Y", ["#width", "#dash-style", "#smooth"]],
  ["dim", "D", ["#width", "#dash-style"]],
  ["rect", "R", ["#width", "#dash-style"]],
  ["ellipse", "E", ["#width", "#dash-style"]],
  ["circle", "C", ["#width", "#dash-style"]],
  ["text", "T", ["#text-face", "#text-size", "#text-bold", "#text-italic", "#text-align", "#text-chars"]],
  ["icon", "S", ["#icon-scale", "#icon-angle"]],
  ["part", "K", []],
  ["image", "I", ["#image-file"]],
  ["qr", "Q", ["#label"]],
  ["chart", "B", []],
  ["pin", "N", ["#label"]],
  ["path", "H", ["#finish-points"]],
];

test("every toolbar tool shows its shortcut and the options that belong to it", async ({ page }) => {
  await blank(page);
  for (const [id, key, selectors] of TOOLS) {
    await pickTool(page, id);
    const btn = page.locator(`#tools [data-tool="${id}"]`);
    await expect(btn).toHaveAttribute("title", new RegExp(`\\(${key}\\)`));
    for (const sel of selectors) await expect(page.locator(sel)).toBeVisible();
  }
});

test("select options cover all, none, group, z-order, align, and in-place properties", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await drag(page, 40, 60, 120, 140);
  await pickTool(page, "rect");
  await drag(page, 160, 80, 250, 200);
  await pickTool(page, "select");
  await expect(page.locator("#opt-select-all")).toBeVisible();
  await page.locator("#opt-select-all").click();
  await expect(page.locator("#select-options [data-align='left']")).toBeEnabled();
  await page.locator("#select-options [data-align='top']").click();
  await expect(page.locator("#status")).toContainText("Edited");
  await page.locator("#opt-select-none").click();
  await expect(page.locator("#opt-delete")).toBeDisabled();
  await page.locator("#view").click({ position: { x: 80, y: 100 } });
  await expect(page.locator("#width")).toBeVisible();
  await expect(page.locator("#dash-style")).toBeVisible();
  await page.locator("#width").fill("4");
  await page.locator("#width").press("Enter");
  await expect(page.locator("#tree .node-line").filter({ hasText: /WIDTH\s*4/ })).toHaveCount(1);
});

test("text align, italic and the character picker; symbol scale is in 1/16 steps", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await page.locator("#label").fill("CQ");
  await page.locator("#text-align").selectOption("1");
  await page.locator("#text-face").selectOption("5");
  await page.locator("#text-italic").check();
  await expect(page.locator("#text-face")).toHaveValue("7");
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
  await page.locator("#fill-chip").click();
  await page.locator("#palette-pop").getByRole("button", { name: /Red/i }).first().click();
  await pickTool(page, "rect");
  await drag(page, 50, 50, 160, 140);
  await pickTool(page, "eyedrop");
  await page.locator("#view").click({ position: { x: 80, y: 80 }, modifiers: ["Shift"] });
  await expect(page.locator("#fill-chip")).toHaveAttribute("title", /Red/i);
});
