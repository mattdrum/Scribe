import { expectAirSize } from "./air-size.mjs";
import { test, expect } from "@playwright/test";
import { pickTool } from "./tool-helper.mjs";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

async function blank(page) {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}

test("clicking a text object opens its specs", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await page.locator("#label").fill("REFDES");
  await page.locator("#view").click({ position: { x: 120, y: 80 } });
  await pickTool(page, "select");
  await page.locator("#view").click({ position: { x: 120, y: 80 } });
  await expect(page.locator("#popover")).toContainText("REFDES");
  await expect(page.locator("#verify")).toBeHidden();
  await expect(page.locator("#picture svg")).toBeVisible();
});

test("screen-only moves do not change the exported file", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await page.locator("#label").fill("PIN");
  await page.locator("#view").click({ position: { x: 100, y: 90 } });
  const before = await page.locator("#bytes").innerText();
  await page.locator("#viewonly").check();
  await pickTool(page, "select");
  await page.locator("#view").dragTo(page.locator("#view"), {
    sourcePosition: { x: 100, y: 90 },
    targetPosition: { x: 180, y: 140 },
  });
  await expect(page.locator("#status")).toContainText(/screen/i);
  await expect(page.locator("#bytes")).toHaveText(before);
});

test("a static chart shows its data without playback controls", async ({ page }) => {
  await blank(page);
  await pickTool(page, "chart");
  await page.locator("#view").click({ position: { x: 160, y: 120 } });
  await pickTool(page, "select");
  await page.locator("#view").click({ position: { x: 160, y: 120 } });
  await expect(page.locator("#popover")).toContainText(/S1: \d/);
  await expect(page.locator("#play")).toBeHidden();
  await expect(page.locator("#scrub")).toBeHidden();
});

test("reset clears a map zoom and keeps the received file", async ({ page }) => {
  await page.goto("/");
  await page.locator('#samples button[data-id="ham"]').click();
  // The startup sample may still be showing; wait until the ham sample is the open document.
  await expect(page.locator('#samples button[data-id="ham"]')).toHaveAttribute("aria-pressed", "true");
  await expectAirSize(page);
  await expect(page.locator("#picture svg")).toBeVisible();
  const box = await page.locator("#picture svg").boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.wheel(0, -400);
  await expect.poll(() => page.locator("#picture svg").evaluate(el => el.querySelector(".map-view")?.getAttribute("transform") || "")).toContain("scale");
  await page.keyboard.down("Alt");
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 48, box.y + box.height / 2 + 24);
  await page.mouse.up();
  await page.keyboard.up("Alt");
  await expect.poll(() => page.locator("#picture svg").evaluate(el => el.querySelector(".map-view")?.getAttribute("transform") || "")).toContain("translate");
  await expect(page.locator("#reset-view")).toBeHidden();
  await page.locator("#clear-adjustments").click();
  await expect(page.locator("#status")).toContainText("View adjustments cleared");
  await expectAirSize(page);
  await expect.poll(() => page.locator("#picture svg").evaluate(el => el.querySelector(".map-view")?.getAttribute("transform") || "")).toBe("");
});

test("save as new file keeps the edit without a stamp and the sidecar leaves the original", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await page.locator("#label").fill("NOTE");
  await page.locator("#view").click({ position: { x: 80, y: 70 } });
  await page.locator("#save-new").click();
  const [edited] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Save copy" }).click(),
  ]);
  expect(edited.suggestedFilename()).toMatch(/^NOTE-\d{4}-\d{2}-\d{2}-edited\.sbrd$/);
  const editedBytes = readFileSync(await edited.path());
  expect(editedBytes.subarray(1, 5).toString()).toBe("SCRB");
  const ops = await page.evaluate(async bytes => {
    const core = await (await import("/core.js")).loadCore();
    return JSON.parse(core.decode_json(Uint8Array.from(bytes))).chunks.flatMap(c => c.ops || []);
  }, [...editedBytes]);
  expect(ops.some(op => op[0] === "META")).toBe(false);
  await expect(page.locator("#status")).toContainText("received file is unchanged");
  const [side] = await Promise.all([
    page.waitForEvent("download"),
    page.locator("#save-view").click(),
  ]);
  expect(side.suggestedFilename()).toBe(edited.suggestedFilename().replace("-edited.sbrd", ".view.json"));
  const view = JSON.parse(readFileSync(await side.path(), "utf8"));
  expect(view).toHaveProperty("orbit");
  expect(view).toHaveProperty("mapZoom");
  await page.locator("#file").setInputFiles(await edited.path());
  await expect(page.locator("#tree")).toContainText("NOTE");
  await expect(page.locator("#tree")).not.toContainText("locally edited");
});

test("an untouched save retains the verified receipt and image exports respect the mark option", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  const packaged = new URL("../../app/web/examples/signed_message/signed_message.sbrd", import.meta.url);
  await page.locator("#file").setInputFiles(fileURLToPath(packaged));
  await expect(page.locator("#verify")).toBeVisible();
  await expect(page.locator("#include-verify")).not.toBeChecked();
  const [plain] = await Promise.all([
    page.waitForEvent("download"),
    page.locator("#export-svg").click(),
  ]);
  await page.locator("#include-verify").check();
  const [marked] = await Promise.all([
    page.waitForEvent("download"),
    page.locator("#export-svg").click(),
  ]);
  const plainSvg = readFileSync(await plain.path());
  const markedSvg = readFileSync(await marked.path());
  expect(markedSvg.length).toBeGreaterThan(plainSvg.length);
  const shown = await page.locator("#bytes").innerText();
  await page.locator("#save-new").click();
  const [edited] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Save copy" }).click(),
  ]);
  await expect(page.locator("#bytes")).toHaveText(shown);
  await expect(page.locator("#verify")).toBeVisible();
  await expect(page.locator("#tree .op", { hasText: /^SIG$/ })).toHaveCount(1);
  expect(readFileSync(await edited.path())).toEqual(readFileSync(new URL("../../samples/gallery/signed_message/signed_message.sbrd", import.meta.url)));
  await page.locator("#file").setInputFiles(await edited.path());
  await expect(page.locator("#verify")).toHaveText(/^Demo key · /);
});

test("frame export writes png, jpeg, svg and pdf", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await page.locator("#label").fill("FRAME");
  await page.locator("#view").click({ position: { x: 90, y: 80 } });
  await page.locator("#scrub").evaluate((el) => { el.value = "0"; el.dispatchEvent(new Event("input")); });
  const kinds = [
    ["#export-png", "frame.png", (b) => b[0] === 0x89 && b[1] === 0x50],
    ["#export-jpeg", "frame.jpg", (b) => b[0] === 0xff && b[1] === 0xd8],
    ["#export-svg", "frame.svg", (b) => Buffer.from(b).includes(Buffer.from("<svg"))],
    ["#export-pdf", "frame.pdf", (b) => Buffer.from(b.subarray(0, 5)).toString() === "%PDF-"],
  ];
  for (const [button, name, check] of kinds) {
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.locator(button).click(),
    ]);
    expect(download.suggestedFilename()).toBe(name);
    const bytes = readFileSync(await download.path());
    expect(check(bytes)).toBe(true);
    await expect(page.locator("#status")).toHaveText("Exported the current page and frame, not the whole document.");
  }
});

test("a map wheel zoom leaves the verification chip in the page", async ({ page }) => {
  await page.goto("/");
  await page.locator('#samples button[data-id="ham"]').click();
  // The startup sample may still be showing; wait until the ham sample is the open document.
  await expect(page.locator('#samples button[data-id="ham"]')).toHaveAttribute("aria-pressed", "true");
  await expectAirSize(page);
  const view = page.locator("#view");
  const box = await view.boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + 80);
  await page.mouse.wheel(0, -200);
  await expect(page.locator("#picture svg")).toBeVisible();
  await expect(page.locator("#verify")).toBeAttached();
});
