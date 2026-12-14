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

async function openPicker(page) {
  await page.locator("#fill-chip").click();
  const tab = page.getByRole("tab", { name: "Texture" });
  if (await tab.getAttribute("aria-selected") !== "true") await tab.click();
}

async function drag(page) {
  const view = page.locator("#view");
  await view.dragTo(view, { sourcePosition: { x: 60, y: 80 }, targetPosition: { x: 240, y: 160 } });
}

async function exportCard(page) {
  const summary = page.locator("#texture-group-0-toggle");
  if (await summary.isVisible()) await summary.press("Escape");
  const pending = page.waitForEvent("download");
  await page.locator("#export").click();
  const bytes = await readFile(await (await pending).path());
  const doc = decode(bytes);
  return { bytes, ops: [...doc.canvas.ops, ...doc.chunks.flatMap(c => c.ops || [])] };
}

async function roundTrip(page, { bytes, ops }) {
  await blank(page);
  await page.locator("#file").setInputFiles({ name: "fill.sbrd", mimeType: "application/octet-stream", buffer: bytes });
  await expect(page.locator("#name")).toHaveText("fill.sbrd");
  expect((await exportCard(page)).ops).toEqual(ops);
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

test("oak adds five bytes and scaling adds one removable PFX", async ({ page }) => {
  await page.locator("#fill-chip").click();
  await page.getByRole("tab", { name: "Solid" }).click();
  await page.locator("#palette-standard-7").click();
  await drag(page);
  const plain = await exportCard(page);
  await blank(page);
  await openPicker(page);
  await page.locator("#texture-preset-1").click();
  await expect(page.locator("#texture-recent-0")).toHaveAttribute("title", "oak");
  await page.locator("#texture-group-0-toggle").press("Escape");
  await drag(page);
  const oak = await exportCard(page);
  const textures = named(oak.ops, "TEXTURE");
  expect(textures).toEqual([["TEXTURE", expect.any(Number), 1, {}]]);
  const slot = textures[0][1];
  expect(named(oak.ops, "FILL")).toContainEqual(["FILL", slot + 1]);
  expect(named(oak.ops, "RECT")).toEqual(named(plain.ops, "RECT"));
  expect(named(oak.ops, "RECT")).toHaveLength(1);
  expect(named(oak.ops, "PFX")).toEqual([]);
  expect(oak.bytes.length - plain.bytes.length).toBe(5);

  await openPicker(page);
  await expect(page.locator("#fill-chip span")).toHaveCSS("background-image", /data:image\/svg/);
  await page.locator("#texture-scale").press("ArrowRight");
  const scaled = await exportCard(page);
  expect(named(scaled.ops, "PFX")).toEqual([["PFX", slot, 20, 259]]);
  expect(scaled.ops.findIndex(op => op[0] === "PFX")).toBeLessThan(scaled.ops.findIndex(op => op[0] === "RECT"));

  await openPicker(page);
  await page.locator("#texture-scale").press("ArrowLeft");
  const restored = await exportCard(page);
  expect(restored.ops).toEqual(oak.ops);
  expect(restored.bytes.length).toBe(oak.bytes.length);
  await roundTrip(page, restored);
});

for (const [group, id, op] of [["Hatch", "hatch-1", "HATCH"], ["Gradients", "linear", "LINGRAD"]]) {
  test(`${group} fill round-trips on a rectangle`, async ({ page }) => {
    await openPicker(page);
    await page.locator("#texture-picker").getByText(group, { exact: true }).click();
    await page.locator("#texture-" + id).click();
    await expect(page.locator("#texture-recent-0")).toHaveAttribute("data-paint", id);
    await page.locator("#texture-group-0-toggle").press("Escape");
    await drag(page);
    const { bytes, ops } = await exportCard(page);
    const definitions = named(ops, op);
    expect(definitions).toHaveLength(1);
    expect(named(ops, "FILL")).toContainEqual(["FILL", definitions[0][1] + 1]);
    expect(named(ops, "RECT")).toHaveLength(1);

    await page.locator("#fill-chip").click();
    const tab = page.locator("#fill-tabs").getByRole("tab", { selected: true });
    await expect(tab).toHaveText(group === "Gradients" ? "Gradient" : "Texture");
    await tab.press("Escape");
    await roundTrip(page, { bytes, ops });
  });
}

test("Recent keeps oak after reload", async ({ page }) => {
  await openPicker(page);
  await page.locator("#texture-preset-1").click();
  await expect(page.locator("#texture-recent-0")).toHaveAttribute("title", "oak");
  await page.reload();
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("scribe.picker.recent.texture.v1"))?.[0]?.preset)).toBe(1);
  await blank(page);
  await openPicker(page);
  await expect(page.locator("#texture-recent-0")).toHaveAttribute("title", "oak");
  await page.locator("#texture-group-1-toggle").click();
  await page.locator("#texture-picker summary").last().scrollIntoViewIfNeeded();
  const groups = page.locator("#texture-picker .picker-groups");
  expect(await groups.evaluate(el => el.scrollTop)).toBeGreaterThan(0);
  for (const id of ["palette-pop", "fill-tabs", "texture-offset-x", "texture-offset-y", "texture-rotation", "texture-scale"])
    await expect(page.locator("#" + id)).toBeInViewport({ ratio: 1 });
  if (process.env.PICKER_SHOTS) {
    await groups.evaluate(el => { el.scrollTop = 0; });
    await page.locator("#texture-recent-0").click();
    await expect(page.locator("#texture-scale")).toBeEnabled();
    for (const i of [0, 1]) {
      const previews = page.locator(`#texture-group-${i} button img`);
      await expect(previews.first()).toBeVisible();
      await previews.evaluateAll(images => Promise.all(images.map(image => image.decode())));
    }
    await page.screenshot({ path: join(process.env.PICKER_SHOTS, "texture-picker.png") });
  }
});
