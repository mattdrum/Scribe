import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import * as core from "../dist/pkg/scribe_preview.js";

core.initSync({ module: readFileSync(new URL("../dist/pkg/scribe_preview_bg.wasm", import.meta.url)) });

async function expectResponseFile(page, answer) {
  const [download] = await Promise.all([page.waitForEvent("download"), page.locator("#save").click()]);
  const bytes = readFileSync(await download.path());
  expect(bytes.subarray(0, 8)).toEqual(Buffer.from("89534352420d0a1a", "hex"));
  expect(bytes[8] & 7).toBe(2);
  const doc = JSON.parse(core.decode_json(bytes));
  expect(doc.grammar).toBe(2);
  expect(doc.chunks.flatMap(c => c.ops).filter(op => op[0] === "TEXT").map(op => op[2])).toContain(answer);
}

test.use({ serviceWorkers: "block" });

test("opens a staged custom form response as a card ready to send", async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ", send: "file" }));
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
  await expectResponseFile(page, "Pack spare batteries");
});


test("writes a response from a saved library form as grammar 2", async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ", send: "file" }));
  });
  await page.goto("/custom-forms.html");
  await page.getByRole("button", { name: "Edit sample design" }).click();
  await page.getByRole("button", { name: "Save to library" }).click();
  await expect(page.getByRole("status")).toContainText("Design saved");
  await page.reload();
  await page.getByRole("button", { name: /Lantern Ridge exercise survey ·/ }).click();
  await page.getByRole("button", { name: "Fill this form" }).click();
  await page.getByRole("radio", { name: "Yes", exact: true }).check();
  await page.getByRole("group", { name: "Exercise sector (required)" }).getByRole("combobox").selectOption("north");
  await page.getByRole("group", { name: "Exercise notes" }).getByRole("textbox").fill("Relay at FN31pr");
  await page.locator("#review-filled").click();
  await expect(page.locator("#picture svg")).toBeVisible();
  await expectResponseFile(page, "Relay at FN31pr");
});
