import {_android, expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import {writeCardBundle} from "../../app/web/card-bundle.mjs";
import {exerciseYagi} from "./animation-mode.mjs";
import {cardFiles, emptyFiles, expectEmptyCard} from "./empty-card-fixtures.mjs";
import {checkFormPaper} from "./form-readability.mjs";
import {exercisePackagedCards, openSiteExample} from "./card-controls.mjs";

// Save through the editor's Save button and capture the bytes from the
// editor's "scribe:save" event (on Android the Tauri invoke cannot be patched).
async function savedBytes(page) {
  await page.evaluate(() => {
    window.__scribeSaved = null;
    if (window.__scribeSaveHooked) return;
    window.__scribeSaveHooked = true;
    window.addEventListener("scribe:save", e => {
      if (!/\.sbrd$/i.test(e.detail?.name || "")) return;
      // Keep the bytes and skip the native document picker, which would cover the WebView.
      e.preventDefault();
      window.__scribeSaved = Array.from(e.detail.bytes);
    });
  });
  await page.locator("#save").click();
  await expect.poll(() => page.evaluate(() => window.__scribeSaved !== null)).toBe(true);
  return Buffer.from(await page.evaluate(() => window.__scribeSaved));
}

const [device] = await _android.devices({omitDriverInstall:true});
try {
  const webview = await device.webView({pkg:"org.scribe.viewer"}, {timeout:60000});
  const page = await webview.page();
  // The redesigned editor's New control is #new (the old Workspace app used #newdoc).
  await expect(page.locator("#new, #newdoc").first()).toBeEnabled({timeout:60000});
  await page.evaluate(() => {
    if (localStorage.getItem("scribe.station.v1") === null) localStorage.setItem("scribe.station.v1", "{}");
    document.querySelector(".station-dialog[open]")?.close();
  });
  const base = new URL("./", page.url()).href;
  // Open the Yagi from the editor's Examples list; a cold WebView may need a retry.
  const edit = page.getByRole("button", {name:"Edit", exact:true});
  for (let attempt = 1; ; attempt++) {
    await openSiteExample(page, "model_yagi").catch(() => {});
    if (await edit.isVisible({timeout:0}).catch(() => false)) break;
    try { await expect(edit).toBeVisible({timeout:20000}); break; }
    catch (err) { if (attempt >= 3) throw err; console.log(`Yagi example not shown yet (attempt ${attempt}); reopening.`); }
  }
  const original = readFileSync(new URL("../../app/web/examples/model_yagi/model_yagi.sbrd", import.meta.url));
  const save = () => savedBytes(page);
  const edited = await exerciseYagi(page, {surface:"#picture svg.recv", bytes:original, save});
  expect(edited).not.toEqual(original);
  await exercisePackagedCards(page, base, {site:true});
  await checkFormPaper(page);
  const {blank, template, ink, partial} = await cardFiles(page);
  async function openFile(name, bytes) {
    // Supply the result of the system picker to the app's file input.
    await page.locator("#file").evaluate((input, {name, bytes}) => {
      const selection = new DataTransfer();
      selection.items.add(new File([Uint8Array.from(bytes)], name, {type: "application/vnd.scribe"}));
      input.files = selection.files;
      input.dispatchEvent(new Event("change", {bubbles: true}));
    }, {name, bytes: [...bytes]});
  }
  for (const [name, bytes] of emptyFiles) {
    await openFile("drawing.sbrd", ink);
    await expect(page.locator("#name")).toHaveText("drawing.sbrd");
    await expect(page.locator("#send-card")).toBeEnabled();
    await openFile(name, bytes);
    await expectEmptyCard(page, expect);
  }
  for (const [name, bytes] of [["blank.sbrd", blank], ["template.sbrd", template]]) {
    await openFile(name, bytes);
    await expect(page.locator("#name")).toHaveText(name);
    await expect(page.locator("#send-card")).toBeEnabled();
  }
  const thumb = readFileSync(new URL("../../conformance/security/raster/tiny.png", import.meta.url));
  const bundle = writeCardBundle({card: ink, meta: {shared_by: "K2XYZ"}, thumb});
  const start = performance.now();
  await openFile("drawing.scribe-bundle", bundle);
  await expect(page.locator("#name")).toHaveText("drawing.scribe-bundle");
  await expect(page.locator("#shared-by")).toHaveText("Shared by K2XYZ");
  await expect(page.locator("#save-original")).toBeDisabled();
  await expect(page.locator("#send-card")).toBeEnabled();
  console.log("Android System WebView bundle open and checks (ms):", Math.round(performance.now() - start));

  await openFile("partial.sbrd", partial);
  await expect(page.locator("#name")).toHaveText("partial.sbrd");
  await expect(page.locator("#picture svg.recv path")).not.toHaveCount(0);
  await expect(page.locator("#send-card")).toBeDisabled();
  console.log("Android System WebView passed Yagi interpolation, editing, receipt identity, playback, form readability and empty card opens.");
} finally {
  await device.close();
}
