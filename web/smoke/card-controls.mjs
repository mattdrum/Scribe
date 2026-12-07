import {expect} from "@playwright/test";

// Used unchanged on Chromium desktop and on the installed Android debug APK.
export async function exercisePackagedCards(page, base) {
  const open = id => page.goto(base + "?example=" + id);
  const picture = page.locator("#viewport svg").first();
  const play = page.locator("#play"), stop = page.locator("#playback [data-stop]");
  const reset = page.locator("#reset-view");
  await open("chart_bars");
  await expect(picture).toBeVisible();
  await expect(play).toBeHidden();
  await expect(reset).toBeHidden();
  await page.locator("#mode").click();
  await page.locator("#add-layer").click();
  await expect(reset).toBeVisible();
  await page.locator("#undo").click();
  await expect(reset).toBeHidden();
  await page.locator("#redo").click();
  await reset.click();
  await expect(reset).toBeHidden();

  await open("anim_radar");
  await exercisePlayback(picture, play, stop);
  await page.getByRole("button", {name:"Appearance"}).click();
  await page.getByLabel("Autoplay playable cards").uncheck();
  await page.getByRole("button", {name:"Done", exact:true}).click();
  const firstFrame = await picture.innerHTML();
  await page.reload();
  await expect(play).toHaveText("Play");
  await expect(picture).toBeVisible();
  await page.waitForTimeout(250);
  expect(await picture.innerHTML()).toEqual(firstFrame);
  await expect(stop).toBeHidden();
}

export async function exercisePlayback(picture, play, stop) {
  await expect(play).toHaveText("Pause");
  await expect(stop).toBeVisible();
  const initial = await picture.innerHTML();
  await expect.poll(() => picture.innerHTML()).not.toEqual(initial);
  await play.click();
  await expect(play).toHaveText("Play");
  const held = await picture.innerHTML();
  await picture.page().waitForTimeout(250);
  expect(await picture.innerHTML()).toBe(held);
  await play.click();
  await expect(play).toHaveText("Pause");
  await expect.poll(() => picture.innerHTML()).not.toEqual(held);
  await stop.click();
  await expect(play).toHaveText("Play");
  await expect(stop).toBeHidden();
}
