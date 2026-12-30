import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { pickLook } from "./picker-helper.mjs";

test.use({ serviceWorkers: "block", viewport: { width: 1366, height: 850 } });
test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
});

async function openCard(page, name, buffer) {
  await page.locator("#file").setInputFiles({ name, mimeType: "application/octet-stream", buffer });
  await expect(page.locator("#name")).toHaveText(name);
  await page.locator("#mode").click();
}

async function labels(page, names, grouped = false) {
  const bytes = await page.evaluate(async ({ names, grouped }) => {
    const api = await (await import("/core.js")).loadCore();
    const m = await import("/model.js");
    const doc = m.blankDoc();
    const ids = names.map((name, i) => m.appendOps(doc, m.objectOps(100 + 200 * i, 150, 0,
      [["TSIZE", 24], ["TCOLOR", 1], ["TEXT", [0, 0], name]])));
    if (grouped) m.groupIds(doc, ids);
    return [...api.encode(JSON.stringify(doc))];
  }, { names, grouped });
  await openCard(page, "labels.sbrd", Buffer.from(bytes));
}

async function saveLabels(page, expected) {
  const next = page.waitForEvent("download");
  await page.locator("#save").click();
  const bytes = readFileSync(await (await next).path());
  const labels = await page.evaluate(async raw => {
    const api = await (await import("/core.js")).loadCore();
    const doc = JSON.parse(api.decode_json(Uint8Array.from(raw)));
    return doc.chunks.flatMap(c => c.ops || []).filter(op => op[0] === "TEXT").map(op => op[2]);
  }, [...bytes]);
  expect(labels).toEqual(expected);
  return bytes;
}

const row = (page, name) => page.locator("#layers .layer-row").filter({ hasText: name });

test("deletion keeps the same label hidden across history, save and reopen", async ({ page }) => {
  await labels(page, ["FIRST", "HIDDEN", "LAST"]);
  await row(page, "HIDDEN").locator(".layer-eye").click();
  await row(page, "FIRST").click();
  await page.keyboard.press("Delete");
  await saveLabels(page, ["LAST"]);
  await page.locator("#bar-undo").click();
  await saveLabels(page, ["FIRST", "LAST"]);
  await page.locator("#bar-redo").click();
  const bytes = await saveLabels(page, ["LAST"]);
  await openCard(page, "reopened.sbrd", bytes);
  await expect(page.locator("#layers .layer-row")).toHaveCount(1);
  await expect(page.locator("#layers")).toContainText("LAST");
});

test("a hidden group child stays out of the file when its parent is ungrouped", async ({ page }) => {
  await labels(page, ["HIDDEN", "VISIBLE"], true);
  const group = row(page, "Group (2)");
  await group.locator(".layer-caret").click();
  await row(page, "HIDDEN").locator(".layer-eye").click();
  await saveLabels(page, ["VISIBLE"]);
  await group.click();
  await page.keyboard.press("Control+Shift+g");
  await expect(group).toHaveCount(0);
  await saveLabels(page, ["VISIBLE"]);
});

test("Select All and Delete preserve a lock through reindexing and undo", async ({ page }) => {
  await labels(page, ["FIRST", "LOCKED", "LAST"]);
  await row(page, "LOCKED").locator(".layer-lock").click();
  await page.keyboard.press("Control+a");
  await expect(row(page, "LOCKED")).toHaveAttribute("aria-selected", "false");
  await page.keyboard.press("Delete");
  await saveLabels(page, ["LOCKED"]);
  await expect(row(page, "LOCKED").locator(".layer-lock")).toHaveAttribute("aria-pressed", "true");
  await page.locator("#bar-undo").click();
  await expect(row(page, "LOCKED").locator(".layer-lock")).toHaveAttribute("aria-pressed", "true");
  await page.locator("#new").click();
  await page.locator("#replace-discard").click();
  await labels(page, ["NEW", "OTHER"]);
  await expect(row(page, "OTHER").locator(".layer-lock")).toHaveAttribute("aria-pressed", "false");
});

test("double-clicking the second grouped label edits only that label", async ({ page }) => {
  await labels(page, ["FIRST", "SECOND"], true);
  const box = await page.locator("#picture svg").first().boundingBox();
  await page.mouse.dblclick(box.x + box.width * 324 / 800, box.y + box.height * 140 / 500);
  const input = page.locator("#text-editor");
  await expect(input).toHaveValue("SECOND");
  await input.fill("UPDATED");
  await input.press("Enter");
  await saveLabels(page, ["FIRST", "UPDATED"]);
});

test("replacement checks the saved history position after undo and redo", async ({ page }) => {
  await labels(page, ["FIRST", "SECOND", "LAST"]);
  for (const name of ["LAST", "SECOND"]) {
    await row(page, name).click();
    await page.keyboard.press("Delete");
  }
  await saveLabels(page, ["FIRST"]);
  await page.locator("#bar-undo").click();
  await page.locator("#new").click();
  await page.locator("#replace-cancel").click();
  await expect(row(page, "SECOND")).toHaveCount(1);
  await page.locator("#bar-redo").click();
  await page.locator("#new").click();
  await expect(page.locator("#replace-dialog")).toBeHidden();
  await expect(page.locator("#name")).toHaveText("new drawing");
});

test("a late Save as completion cannot mark a newer edit as saved", async ({ page }) => {
  await labels(page, ["FIRST", "SECOND", "LAST"]);
  await page.evaluate(() => {
    window.showSaveFilePicker = async () => ({
      name: "saved.sbrd",
      createWritable: async () => ({
        write: async () => {},
        close: () => new Promise(resolve => { window.finishSave = resolve; }),
      }),
    });
  });
  await row(page, "LAST").click();
  await page.keyboard.press("Delete");
  await page.locator("#save-new").click();
  await page.waitForFunction(() => !!window.finishSave);
  await row(page, "SECOND").click();
  await page.keyboard.press("Delete");
  await page.evaluate(async () => {
    window.finishSave();
    await new Promise(resolve => setTimeout(resolve, 0));
  });
  await page.locator("#new").click();
  await expect(page.locator("#replace-dialog")).toBeVisible();
});

test("cancel keeps the QSO design and fields, including invalid draft values", async ({ page }) => {
  await pickLook(page, { template: 5 });
  const design = await page.locator("#name").textContent();
  const call = page.getByLabel("Your callsign", { exact: true });
  await call.fill("K2XYZ");
  await pickLook(page, { template: 3 });
  await page.locator("#replace-cancel").click();
  await expect(page.locator("#name")).toHaveText(design);
  await expect(call).toHaveValue("K2XYZ");
  const report = page.getByLabel("Signal report sent");
  await report.fill("5X");
  await pickLook(page, { template: 3 });
  await expect(page.locator("#replace-save")).toBeDisabled();
  await page.locator("#replace-cancel").click();
  await expect(report).toHaveValue("5X");
  await report.fill("599");
  await pickLook(page, { template: 3 });
  await page.locator("#replace-discard").click();
  await expect(page.locator("#name")).not.toHaveText(design);
  await expect(call).toHaveValue("");
});
