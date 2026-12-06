import {_android, expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import {exerciseYagi} from "./animation-mode.mjs";
import {checkFormPaper} from "./form-readability.mjs";
import {exercisePackagedCards} from "./card-controls.mjs";

const [device] = await _android.devices({omitDriverInstall:true});
try {
  const webview = await device.webView({pkg:"org.scribe.viewer"}, {timeout:60000});
  const page = await webview.page();
  await expect(page.locator("#newdoc")).toBeEnabled({timeout:60000});
  const base = new URL("./", page.url()).href;
  await page.goto(base + "?example=model_yagi");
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
