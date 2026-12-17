import { expect } from "@playwright/test";

// Exercise the file export entry point while keeping the download inside the page.
export async function expectAirSize(page) {
  await expect(page.locator("#export")).toBeEnabled();
  const size = await page.evaluate(() => new Promise(resolve => {
    addEventListener("scribe:save", event => {
      event.preventDefault();
      const bytes = event.detail.bytes.length;
      const compact = document.body.matches(".qso-mode, .reply-mode") && bytes >= 1024;
      resolve(compact ? (bytes / 1024).toFixed(1) + " KB" : bytes.toLocaleString("en-US") + " bytes");
    }, {once: true});
    document.querySelector("#export").click();
  }));
  await expect(page.locator("#bytes")).toContainText(size);
}
