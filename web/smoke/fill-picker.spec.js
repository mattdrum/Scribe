import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { pickTool } from "./tool-helper.mjs";
import { decode } from "./shared-editor-fixtures.js";

test.use({ serviceWorkers: "block", viewport: { width: 1280, height: 800 } });

async function blank(page) {
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  if (await page.locator("#replace-dialog").isVisible()) await page.locator("#replace-discard").click();
  await expect(page.locator("#status")).toContainText("New drawing");
  await pickTool(page, "rect");
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await blank(page);
});

async function drag(page) {
  const view = page.locator("#view");
  await view.dragTo(view, { sourcePosition: { x: 60, y: 80 }, targetPosition: { x: 240, y: 160 } });
}

async function exportCard(page) {
  const pending = page.waitForEvent("download");
  await page.locator("#export").click();
  const bytes = await readFile(await (await pending).path());
  const doc = decode(bytes);
  return { bytes, ops: [...doc.canvas.ops, ...doc.chunks.flatMap(c => c.ops || [])] };
}

const named = (ops, name) => ops.filter(op => op[0] === name);

test("Solid opacity uses a COLORA fill and returns to the opaque palette slot", async ({ page }) => {
  const chip = page.locator("#fill-chip");
  await chip.click();
  await expect(page.locator("#fill-tabs").getByRole("tab", { selected: true })).toHaveText("None");
  await page.getByRole("tab", { name: "Solid" }).click();
  const opacity = page.locator("#fill-solid-opacity");
  await expect(opacity).toBeDisabled();
  await page.locator("#palette-standard-5").click();
  await drag(page);

  await chip.click();
  await expect(page.locator("#fill-tabs").getByRole("tab", { selected: true })).toHaveText("Solid");
  await expect(opacity).toHaveValue("100");
  await opacity.press("ArrowLeft");
  await expect(opacity).toHaveValue("99");
  await opacity.press("Escape");
  const translucent = await exportCard(page);
  const colors = named(translucent.ops, "COLORA");
  expect(colors).toEqual([["COLORA", expect.any(Number), 255, 0, 0, 252]]);
  expect(named(translucent.ops, "FILL")).toEqual([["FILL", colors[0][1] + 1]]);

  await chip.click();
  await opacity.press("End");
  await expect(opacity).toHaveValue("100");
  await opacity.press("Escape");
  const opaque = await exportCard(page);
  expect(named(opaque.ops, "FILL")).toEqual([["FILL", 5]]);
  expect(named(opaque.ops, "COLORA")).toEqual([]);
  expect(named(opaque.ops, "COLOR")).toEqual([]);
});

test("Straight with End None previews and round-trips on a rectangle", async ({ page }) => {
  const chip = page.locator("#fill-chip");
  await chip.click();
  const tabs = page.getByRole("tablist", { name: "Fill" });
  await expect(tabs.getByRole("tab")).toHaveText(["None", "Solid", "Gradient", "Texture"]);
  await tabs.getByRole("tab", { name: "Gradient" }).click();
  const preview = page.locator("#gradient-preview"), angle = page.locator("#gradient-angle");
  await page.locator("#gradient-round").click();
  await expect(angle).toBeDisabled();
  await expect(preview).toHaveCSS("background-image", /^radial-gradient/);
  await page.locator("#gradient-sweep").click();
  await expect(angle).toBeEnabled();
  await angle.press("ArrowRight");
  await angle.press("Escape");
  await chip.click();
  await expect(page.locator("#gradient-sweep")).toHaveAttribute("aria-pressed", "true");
  await expect(angle).toHaveValue("91");
  await expect(preview).toHaveCSS("background-image", /^conic-gradient/);
  await page.locator("#gradient-straight").click();
  await angle.press("ArrowLeft");
  const start = page.locator("#gradient-start-color"), none = page.locator("#gradient-end-none");
  await start.fill("#2454bf");
  await none.click();
  await expect(none).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#gradient-end-opacity")).toHaveValue("0");
  await expect(preview).toHaveCSS("background-image", /linear-gradient.*repeating-conic-gradient/);
  expect((await preview.boundingBox()).height).toBeGreaterThanOrEqual(30);
  if (process.env.PICKER_SHOTS) await page.screenshot({ path: join(process.env.PICKER_SHOTS, "fill-gradient.png") });
  await none.press("Escape");
  await drag(page);

  // The newly selected shape exposes its gradient and can be edited in place.
  await chip.click();
  await expect(tabs.getByRole("tab", { selected: true })).toHaveText("Gradient");
  await expect(none).toHaveAttribute("aria-pressed", "true");
  await expect(start).toHaveValue("#2454bf");
  const opacity = page.locator("#gradient-start-opacity");
  await opacity.press("ArrowLeft");
  await expect(opacity).toHaveValue("99");
  await opacity.press("Escape");

  const { bytes, ops } = await exportCard(page);
  const fill = named(ops, "FILL").at(-1);
  const gradient = named(ops, "LINGRAD").find(op => op[1] + 1 === fill[1]);
  expect(gradient).toBeDefined();
  const [[startAt, startRef], [endAt, endRef]] = gradient.at(-1);
  expect([startAt, endAt]).toEqual([0, 255]);
  expect(ops).toContainEqual(["COLORA", startRef - 1, 36, 84, 191, 252]);
  expect(ops).toContainEqual(["COLORA", endRef - 1, 36, 84, 191, 0]);
  expect(named(ops, "RECT")).toHaveLength(1);

  await blank(page);
  await page.locator("#file").setInputFiles({ name: "gradient.sbrd", mimeType: "application/octet-stream", buffer: bytes });
  await expect(page.locator("#name")).toHaveText("gradient.sbrd");
  expect((await exportCard(page)).ops).toEqual(ops);
});
