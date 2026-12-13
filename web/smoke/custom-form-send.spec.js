import { test, expect } from "@playwright/test";

test.use({ serviceWorkers: "block" });

test("opens a staged custom form response as a card ready to send", async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K4TST", send: "file" }));
  });
  await page.goto("/custom-forms.html");
  const token = await page.evaluate(async () => {
    const { demo, makeForm } = await import("/custom-form-model.mjs");
    const { stageResponse } = await import("/form-bulletin.mjs");
    return stageResponse(await makeForm(demo, { ready: true, sector: "north", notes: "Pack spare batteries" }));
  });
  await page.goto("/index.html?response=" + token);
  await expect(page.locator("#name")).toHaveText("Lantern Ridge exercise survey");
  await expect(page.locator("#picture svg")).toBeVisible();
  const send = page.getByRole("button", { name: "Send", exact: true });
  await expect(send).toBeVisible();
  await expect(send).toBeEnabled();
  await expect(page.getByRole("region", { name: "Review before sending" })).toBeHidden();
});
