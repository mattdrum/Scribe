import {expect} from "@playwright/test";

export async function openSiteExample(page, id) {
  const item = page.locator(`#examples-list button[data-id="${id}"]`);
  // The Insert menu is taller than a phone screen, so dispatch the click directly.
  // Right after a reload the editor can still switch the library back to Symbols,
  // so repeat the jump until the Examples list is actually shown.
  for (let attempt = 0; ; attempt++) {
    if ((await page.locator("#library-browser").getAttribute("data-lib")) !== "examples")
      await page.locator('#insert-menu button[data-lib-jump="examples"]').dispatchEvent("click", {bubbles: true});
    try { await expect(item).toBeVisible({timeout: 2000}); break; }
    catch (err) { if (attempt >= 9) throw err; }
  }
  const name = (await item.evaluate(el => el.childNodes[0].textContent)).trim().toLowerCase();
  await item.evaluate(el => el.click());
  const replace = page.locator("#replace-dialog");
  if (await replace.isVisible().catch(() => false)) await replace.locator("#replace-discard").click();
  await expect(page.locator("#name")).toHaveText(new RegExp(`^\\s*${name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\s*$`, "i"));
}

// Used unchanged on Chromium desktop and on the installed Android debug APK.
// site: the redesigned editor the Tauri apps now ship (examples opened from its
// Examples list, picture in #picture, an edit via select all + Duplicate).
export async function exercisePackagedCards(page, base, {site = false} = {}) {
  const open = site ? id => openSiteExample(page, id) : id => page.goto(base + "?example=" + id);
  const picture = page.locator(site ? "#picture svg.recv" : "#viewport svg").first();
  const play = page.locator("#play"), stop = page.locator("#playback [data-stop]");
  const reset = page.locator("#reset-view");
  await open("chart_bars");
  await expect(picture).toBeVisible();
  await expect(play).toBeHidden();
  await expect(reset).toBeHidden();
  await page.locator("#mode").click();
  if (site) {
    await page.keyboard.press("Control+a");
    await page.keyboard.press("Control+d");
  } else await page.locator("#add-layer").click();
  await expect(reset).toBeVisible();
  await page.locator(site ? "#bar-undo" : "#undo").click();
  await expect(reset).toBeHidden();
  await page.locator(site ? "#bar-redo" : "#redo").click();
  await reset.click();
  await expect(reset).toBeHidden();

  await open("anim_radar");
  await exercisePlayback(picture, play, stop);
  const appearance = page.getByRole("button", {name:"Appearance"});
  if (!await appearance.isVisible()) await page.locator("details.menu > summary").click();
  await appearance.click();
  await page.getByLabel("Autoplay playable cards").uncheck();
  await page.getByRole("button", {name:"Done", exact:true}).click();
  const firstFrame = await picture.innerHTML();
  await page.reload();
  // The site editor starts on its sample after a reload; reopen the same example.
  if (site) await openSiteExample(page, "anim_radar");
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
