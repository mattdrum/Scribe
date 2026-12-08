import {_android, expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import {exerciseYagi} from "./animation-mode.mjs";
import {checkFormPaper} from "./form-readability.mjs";
import {exercisePackagedCards, openSiteExample} from "./card-controls.mjs";

// Save through the editor's Save button: on Android the Tauri shell receives the
// bytes through save_android_document; otherwise the browser downloads the file.
async function savedBytes(page) {
  const native = await page.evaluate(() => Boolean(window.__TAURI_INTERNALS__?.invoke || window.__TAURI__?.core?.invoke));
  if (native) {
    await page.evaluate(() => {
      if (window.__scribeSaveHooked) return;
      window.__scribeSaveHooked = true;
      for (const host of [window.__TAURI_INTERNALS__, window.__TAURI__?.core]) {
        if (!host?.invoke) continue;
        const orig = host.invoke.bind(host);
        host.invoke = (cmd, args) => {
          if (cmd === "save_android_document" && /\.sbrd$/i.test(args?.name || "")) window.__scribeSaved = args.bytes;
          return orig(cmd, args);
        };
      }
    });
    await page.evaluate(() => { window.__scribeSaved = null; });
    await page.locator("#save").click();
    await expect.poll(() => page.evaluate(() => window.__scribeSaved)).not.toBeNull();
    return Buffer.from(await page.evaluate(() => window.__scribeSaved), "base64");
  }
  const pending = page.waitForEvent("download");
  await page.locator("#save").click();
  return readFileSync(await (await pending).path());
}

const [device] = await _android.devices({omitDriverInstall:true});
try {
  const webview = await device.webView({pkg:"org.scribe.viewer"}, {timeout:60000});
  const page = await webview.page();
  // The redesigned editor's New control is #new (the old Workspace app used #newdoc).
  await expect(page.locator("#new, #newdoc").first()).toBeEnabled({timeout:60000});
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
  console.log("Android System WebView passed Yagi interpolation, editing, receipt identity, playback and form readability.");
} finally {
  await device.close();
}
