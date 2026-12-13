import { test, expect } from "@playwright/test";
import { cardFiles, emptyFiles, expectEmptyCard } from "./empty-card-fixtures.mjs";

test.use({ serviceWorkers: "block" });

async function openFile(page, name, buffer) {
  await page.locator("#file").setInputFiles({ name, buffer, mimeType: "application/vnd.scribe" });
}

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ", grid: "FN31pr", send: "file" }));
  });
});

test("Pages clears the prior card and its send actions after each empty open", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#picture svg.recv")).toBeVisible();
  const {blank, template, ink, partial} = await cardFiles(page);
  for (const [name, bytes] of emptyFiles) {
    await openFile(page, "drawing.sbrd", ink);
    await expect(page.locator("#name")).toHaveText("drawing.sbrd");
    await expect(page.locator("#picture svg.recv path")).not.toHaveCount(0);
    await expect(page.locator("#send-card")).toBeEnabled();
    await openFile(page, name, bytes);
    await expectEmptyCard(page, expect);
  }
  for (const [name, bytes] of [["blank.sbrd", blank], ["template.sbrd", template]]) {
    await openFile(page, name, bytes);
    await expect(page.locator("#name")).toHaveText(name);
    await expect(page.locator("#send-card")).toBeEnabled();
    await page.locator("#send-as").click();
    await page.locator('#send-menu [data-send="qr"]').click();
    await expect(page.locator("#qr-dialog")).toBeVisible();
    await page.keyboard.press("Escape");
  }
  await openFile(page, "partial.sbrd", partial);
  await expect(page.locator("#name")).toHaveText("partial.sbrd");
  await expect(page.locator("#picture svg.recv path")).not.toHaveCount(0);
  await expect(page.locator("#send-card")).toBeDisabled();
});

for (const [name, arg] of [["absent", null], ...emptyFiles.map(([name, bytes]) => [name, bytes.toString("base64")])]) {
  test(`desktop native open distinguishes ${name}`, async ({ page }) => {
    await page.addInitScript(arg => {
      window.__TAURI_INTERNALS__ = { invoke: async command => command === "opened_file" ? arg : null };
    }, arg);
    await page.goto("/");
    if (arg === null) {
      await expect(page.locator("#picture svg.recv path")).not.toHaveCount(0);
      await expect(page.locator("#name")).not.toHaveText("empty card");
    } else {
      await expectEmptyCard(page, expect);
    }
  });
}

test.describe("Android file picker", () => {
  test.use({
    userAgent: "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36",
    viewport: { width: 390, height: 844 },
  });

  test("replaces a drawn card with an empty card and can reopen a valid blank", async ({ page }) => {
    await page.addInitScript(() => {
      window.__TAURI_INTERNALS__ = { invoke: async () => null };
    });
    await page.goto("/");
    await expect(page.locator("#picture svg.recv path")).not.toHaveCount(0);
    const {blank} = await cardFiles(page);
    await openFile(page, "zero.sbrd", Buffer.alloc(0));
    await expectEmptyCard(page, expect);
    await openFile(page, "blank.sbrd", blank);
    await expect(page.locator("#name")).toHaveText("blank.sbrd");
    await expect(page.locator("#send-card")).toBeEnabled();
  });
});

test("bundled desktop viewer replaces a startup example with an empty native open", async ({ page }) => {
  await page.addInitScript(() => {
    window.__TAURI_INTERNALS__ = { invoke: async command => command === "opened_file" ? "" : null };
  });
  await page.goto("http://127.0.0.1:4187/?example=chart_bars");
  await expect(page.locator("#document-title")).toHaveText("empty card");
  await expect(page.locator("#viewport > svg")).toBeVisible();
  await expect(page.locator("#viewport > svg > :not(rect):not(defs)")).toHaveCount(0);
  await expect(page.locator("#app-error")).toBeHidden();
  await expect(page.locator("#notices")).toBeEmpty();
  await expect(page.locator("#send-current")).toBeHidden();
  for (const id of ["share", "fm-send", "quill-submit"]) await expect(page.locator("#" + id)).toBeDisabled();
  await expect(page.locator("dialog[open]")).toHaveCount(0);
});
