import { test, expect } from "@playwright/test";

test.use({ serviceWorkers: "block" });

test("Send silently marks missing card fields and plays a complete card without review", async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K4TST" }));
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
  const design = page.getByLabel("Card design");
  await expect(design.locator('option[value="5"]')).toBeAttached();
  await page.getByRole("button", { name: "Library section: templates" }).click();
  await design.selectOption("5");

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
