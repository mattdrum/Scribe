import { test, expect } from "@playwright/test";
import { pickTool, openLibBranch } from "./tool-helper.mjs";
import { readFileSync } from "node:fs";

async function blank(page) {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
}

async function download(page, button) {
  const next = page.waitForEvent("download");
  await page.locator(button).click();
  return next;
}

test("find a deployed waypoint, replace it, save and reopen the named card", async ({ page }) => {
  await blank(page);
  await page.getByLabel("Find a symbol or part").fill("parking");
  const parking = page.locator("#libraries button");
  await expect(parking).toHaveCount(1);
  await expect(parking).toHaveAttribute("title", /^Parking · USE 552\b/);
  await parking.click();
  await page.locator("#view").click({ position: { x: 180, y: 140 } });
  await page.locator('#props select[aria-label="Symbol"]').selectOption("531");
  await page.getByLabel("Drawing filename").fill("Net map.sbrd");
  const saved = await download(page, "#save");
  expect(saved.suggestedFilename()).toBe("Net map.sbrd");
  const file = readFileSync(await saved.path());
  const doc = await page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.decode_json(Uint8Array.from(bytes)));
  }, [...file]);
  expect(doc.chunks.find(c => c.type === "D").ops.filter(op => op[0] === "USE")).toEqual([["USE", 531, [0, 0], 16]]);
  expect(doc.chunks.some(c => c.type === "S")).toBe(false);
  await page.locator("#file").setInputFiles({ name: "Net map.sbrd", mimeType: "application/octet-stream", buffer: file });
  await expect(page.locator("#inventory")).toContainText("police");
  expect((await download(page, "#export-png")).suggestedFilename()).toBe("Net map.png");
});

test("complete or cancel a multi-point tool with the on-screen controls", async ({ page }) => {
  await blank(page);
  const canvas = page.locator("#view");
  await pickTool(page, "polyline");
  const finish = page.getByRole("button", { name: "Finish", exact: true });
  await expect(finish).toBeDisabled();
  await canvas.click({ position: { x: 170, y: 120 } });
  await page.locator("#cancel-points").click();
  await expect(finish).toBeDisabled();
  await canvas.click({ position: { x: 140, y: 120 } });
  await canvas.click({ position: { x: 200, y: 170 } });
  await finish.click();
  await expect(page.locator("#tree")).toContainText("POLYLINE");
  // The tool stays active for the next shape; Finish waits for new points.
  await expect(page.locator('[data-tool="polyline"]')).toHaveAttribute("aria-pressed", "true");
  await expect(finish).toBeDisabled();
  await canvas.click({ position: { x: 300, y: 120 } });
  await canvas.click({ position: { x: 360, y: 170 } });
  await page.keyboard.press("Enter");
  await expect(page.locator("#tree .node-line", { hasText: "POLYLINE" })).toHaveCount(2);
  await pickTool(page, "arc");
  await canvas.click({ position: { x: 160, y: 140 } });
  await expect(page.locator("#cancel-points")).toBeEnabled();
  await page.locator("#cancel-points").click();
  await expect(page.locator("#cancel-points")).toBeDisabled();
});

test("successive taps select overlapping layers and a drag moves the chosen one", async ({ page }) => {
  await blank(page);
  const canvas = page.locator("#view");
  const at = { x: 190, y: 160 };
  await openLibBranch(page, "Antennas");
  for (const name of ["Tower", "Dipole antenna"]) {
    await page.locator("#libraries").getByRole("button", { name, exact: true }).click();
    await canvas.click({ position: at });
  }
  await pickTool(page, "select");
  await canvas.click({ position: at });
  await expect(page.locator('#props select[aria-label="Symbol"]')).toHaveValue("130");
  await canvas.click({ position: at });
  await expect(page.locator('#props select[aria-label="Symbol"]')).toHaveValue("128");
  const x = Number(await page.getByLabel("X", { exact: true }).inputValue());
  await canvas.dragTo(canvas, { sourcePosition: at, targetPosition: { x: 240, y: 160 } });
  await expect(page.locator('#props select[aria-label="Symbol"]')).toHaveValue("128");
  expect(Number(await page.getByLabel("X", { exact: true }).inputValue())).toBeGreaterThan(x);
});

test("explicit library headers declare a newly used library once", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async () => {
    const { appendOps, blankDoc } = await import("/model.js");
    const api = await (await import("/core.js")).loadCore();
    const doc = blankDoc();
    doc.libset = 0;
    doc.libs = [[2, 1, { $hex: "e9bc" }]];
    appendOps(doc, [["USE", 531, [1, 1], 16], ["USE", 552, [2, 2], 16]]);
    const bytes = api.encode(JSON.stringify(doc));
    return JSON.parse(api.decode_json(bytes)).libs;
  });
  expect(result).toEqual([[2, 1, { $hex: "e9bc" }], [10, 1, { $hex: "e76b" }]]);
});
