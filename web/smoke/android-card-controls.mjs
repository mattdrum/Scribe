import {chromium, expect} from "@playwright/test";
import {checkFormPaper} from "./form-readability.mjs";
import {exercisePackagedCards} from "./card-controls.mjs";

const browser = await chromium.connectOverCDP("http://127.0.0.1:9222");
try {
  const [page] = browser.contexts()[0].pages();
  await expect(page.locator("#newdoc")).toBeEnabled({timeout: 60000});
  await exercisePackagedCards(page, new URL("./", page.url()).href);
  await checkFormPaper(page);
  console.log("Android System WebView passed card playback, persisted Autoplay and receipt reset.");
} finally {
  await browser.close();
}
