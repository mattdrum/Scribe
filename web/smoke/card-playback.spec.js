import {test, expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import {exercisePackagedCards, exercisePlayback} from "./card-controls.mjs";
const radar = readFileSync(new URL("../../app/web/examples/anim_radar/anim_radar.sbrd", import.meta.url));
test.use({serviceWorkers: "block"});

for (const desktop of [false,true]) {
  test((desktop ? "desktop workspace" : "packaged web viewer") + " follows playback and reset rules", async ({page}) => {
    if (desktop) await page.addInitScript(() => {window.__TAURI_INTERNALS__ = {invoke: async cmd => cmd === "desktop_workspace"};});
    await exercisePackagedCards(page, "http://127.0.0.1:4187/");
  });
}
test("Pages viewer and editor open playable cards according to the saved setting", async ({page}) => {
  await page.goto("/viewer.html");
  const picture = page.locator("#picture svg.recv"), play = page.locator("#play"), stop = page.locator("#playback [data-stop]");
  await expect(picture).toBeVisible();
  await expect(play).toBeHidden();
  const file = {name: "radar.sbrd", mimeType:"application/octet-stream", buffer:radar};
  await page.locator("#file").setInputFiles(file);
  await exercisePlayback(picture, play, stop);
  const first = await picture.innerHTML();
  await page.locator(".menu summary").click();
  await page.getByRole("button", {name:"Appearance"}).click();
  await page.getByLabel("Autoplay playable cards").uncheck();
  await page.getByRole("button", {name:"Done"}).click();
  await page.reload();
  await page.locator("#file").setInputFiles(file);
  await expect(play).toBeVisible();
  await expect(play).toHaveText("Play");
  await expect(page.locator("#scrub")).toHaveValue("0");
  await page.waitForTimeout(250);
  expect(await picture.innerHTML()).toBe(first);
});
test("QUILL received cards play the receipt's own timeline and release it on close", async ({page}) => {
  await page.goto("/");
  await page.getByRole("button", {name:"Try QUILL"}).click();
  const open = page.getByRole("button", {name:"Open Station QSL card"});
  await open.click();
  const receipt = page.getByRole("dialog", {name:"Received card"});
  const play = receipt.locator("[data-play]"), stop = receipt.locator("[data-stop]");
  await expect(receipt.locator("svg")).toBeVisible();
  await expect(play).toBeHidden();
  await receipt.getByRole("button", {name:"Close receipt"}).click();
  await page.route("**/examples/qsl_card/qsl_card.sbrd", route => route.fulfill({body:radar}));
  await open.click();
  const picture = receipt.locator(".receipt-picture svg");
  await exercisePlayback(picture, play, stop);
  const first = await picture.innerHTML();
  await play.click();
  await receipt.getByRole("button", {name:"Close receipt"}).click();
  await page.locator(".menu summary").click();
  await page.getByRole("button", {name:"Appearance"}).click();
  await page.getByLabel("Autoplay playable cards").uncheck();
  await page.getByRole("button", {name:"Done"}).click();
  await open.click();
  await expect(play).toHaveText("Play");
  expect(await picture.innerHTML()).toBe(first);
  await expect(stop).toBeHidden();
});
