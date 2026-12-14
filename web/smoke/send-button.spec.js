import { pickLook } from "./picker-helper.mjs";
import { test, expect } from "@playwright/test";

test.use({ serviceWorkers: "block" });

test("Send silently marks missing card fields and plays a complete card without review", async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ" }));
    window.bulletinStarts = 0;
    const start = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function (...args) {
      if (this.buffer?.sampleRate === 8000) {
        window.bulletinStarts++;
        return;
      }
      return start.apply(this, args);
    };
  });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await pickLook(page, { template: 5 });

  const contact = page.getByLabel("Contact callsign");
  await contact.fill("W1AW");
  await contact.clear();
  const status = page.locator("#rx-status, [role=status]:visible");
  const before = await status.allTextContents();
  const send = page.locator("#send-card");
  const review = page.getByRole("region", { name: "Review before sending" });
  await send.click();
  await expect(contact).toHaveAttribute("aria-invalid", "true");
  await expect(contact).toBeFocused();
  expect(await status.allTextContents()).toEqual(before);
  expect(await page.evaluate(() => window.bulletinStarts)).toBe(0);
  await expect(review).toBeHidden();

  await contact.fill("W1AW");
  await expect(contact).not.toHaveAttribute("aria-invalid");
  await page.getByLabel("Your callsign", { exact: true }).fill("K2XYZ");
  await send.click();
  await expect(page.locator("#rx-status")).toContainText("Playing bulletin");
  expect(await page.evaluate(() => window.bulletinStarts)).toBe(1);
  await expect(review).toBeHidden();
});

test("a reply card keeps its reply link in the card form and Send outlines its empty contact callsign", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ" })));
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  const bytes = await page.evaluate(async () => {
    const api = await import("/pkg/scribe_preview.js");
    await api.default();
    const { buildReply } = await import("/reply-builder.mjs");
    const parent = api.encode(api.blank(320, 240));
    const { bytes } = buildReply(api, parent, JSON.parse(api.reply_info(parent)), { call: "K2XYZ" });
    return [...bytes];
  });
  await page.locator("#file").setInputFiles({ name: "reply.sbrd", mimeType: "application/octet-stream", buffer: Buffer.from(bytes) });
  const contact = page.getByLabel("Contact callsign");
  await expect(page.getByLabel("Your callsign", { exact: true })).toHaveValue("K2XYZ");
  await expect(contact).toHaveValue("");
  await page.locator("#send-card").click();
  await expect(contact).toHaveAttribute("aria-invalid", "true");
  await expect(contact).toBeFocused();
  await contact.fill("W1AW");
  const chunks = await page.evaluate(async () => {
    const api = await import("/pkg/scribe_preview.js");
    await api.default();
    const save = new Promise(resolve => addEventListener("scribe:save", e => { e.preventDefault(); resolve([...e.detail.bytes]); }, { once: true }));
    document.querySelector("#save").click();
    return JSON.parse(api.decode_json(Uint8Array.from(await save))).chunks.map(c => c.type);
  });
  expect(chunks).toContain("p");
});
