import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { decode } from "./shared-editor-fixtures.js";
import { pickTool } from "./tool-helper.mjs";

test.use({ serviceWorkers: "block" });

async function resize(page, side, dx, dy) {
  const handle = page.locator(`[data-handle="${side}"]`);
  await expect(handle).toBeVisible();
  const { x, y, width, height } = await handle.boundingBox();
  await page.mouse.move(x + width/2, y + height/2);
  await page.mouse.down();
  await page.mouse.move(x + width/2 + dx, y + height/2 + dy, { steps: 5 });
  await page.mouse.up();
}

async function exported(page) {
  const pending = page.waitForEvent("download");
  await page.locator("#export").click();
  const buffer = await readFile(await (await pending).path());
  const ops = decode(buffer).chunks.find(c => c.type === "D").ops;
  return { buffer, text: ops.filter(op => op[0] === "TEXT").map(op => op[2]),
    size: ops.find(op => op[0] === "TSIZE")[1] };
}

test("text reflows, undoes, reopens, edits and expands without losing spaces", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await pickTool(page, "text");
  const text = "West tower  portable station";
  await page.locator("#label").fill(text);
  await page.locator("#view").click({ position: { x: 370, y: 185 } });
  await page.keyboard.press("Escape");
  const layer = page.locator("#layers").getByText(/Text: West tower/).first();
  await layer.click();
  const width = async () => (await page.locator('[data-handle="e"]').boundingBox()).x
    - (await page.locator('[data-handle="w"]').boundingBox()).x;
  const initial = await width();
  await resize(page, "e", -initial * .56, 0);
  const wrapped = await exported(page);
  expect(wrapped.text.length).toBeGreaterThan(1);
  expect(wrapped.text.join("")).toBe(text);
  expect(await width()).toBeLessThan(initial * .6);
  await page.locator("#undo").click();
  expect((await exported(page)).text).toEqual([text]);
  await page.reload();
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#file").setInputFiles({ name: "wrapped.sbrd", mimeType: "application/octet-stream", buffer: wrapped.buffer });
  await expect(page.locator("#name")).toHaveText("wrapped.sbrd");
  await page.locator("#mode").click();
  await layer.click();
  await expect(page.locator("#label")).toHaveValue(text);
  const revised = "West tower  radio station";
  await page.locator("#label").fill(revised);
  await page.locator("#label").press("Enter");
  expect((await exported(page)).text.join("")).toBe(revised);
  await resize(page, "e", initial, 0);
  expect((await exported(page)).text).toEqual([revised]);
  await resize(page, "s", 0, 12);
  expect((await exported(page)).size).toBeGreaterThan(wrapped.size);
});
