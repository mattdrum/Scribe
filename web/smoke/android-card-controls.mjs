import {_android, expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import {exerciseYagi} from "./animation-mode.mjs";
import {checkFormPaper} from "./form-readability.mjs";
import {exercisePackagedCards} from "./card-controls.mjs";

const [device] = await _android.devices({omitDriverInstall:true});
try {
  const webview = await device.webView({pkg:"org.scribe.viewer"}, {timeout:60000});
  const page = await webview.page();
  // The redesigned editor's New control is #new (the old Workspace app used #newdoc).
  await expect(page.locator("#new, #newdoc").first()).toBeEnabled({timeout:60000});
  const base = new URL("./", page.url()).href;
  // A cold WebView can settle on the Workspace home before the example opens.
  // Retry the deep link until the card view (with its Edit button) is shown.
  const edit = page.getByRole("button", {name:"Edit", exact:true});
  for (let attempt = 1; ; attempt++) {
    await page.goto(base + "?example=model_yagi");
    if (await edit.isVisible({timeout:0}).catch(() => false)) break;
    try { await expect(edit).toBeVisible({timeout:20000}); break; }
    catch (err) { if (attempt >= 3) throw err; console.log(`Yagi example not shown yet (attempt ${attempt}); reopening.`); }
  }
  const original = readFileSync(new URL("../../app/web/examples/model_yagi/model_yagi.sbrd", import.meta.url));
  const save = async () => Buffer.from(await page.evaluate(async () => Array.from((await import("./editor.js")).fileBytes())));
  const edited = await exerciseYagi(page, {surface:"#viewport svg", bytes:original, save});
  expect(edited).not.toEqual(original);
  await exercisePackagedCards(page, base);
  await checkFormPaper(page);
  console.log("Android System WebView passed Yagi interpolation, editing, receipt identity, playback and form readability.");
} finally {
  await device.close();
}
