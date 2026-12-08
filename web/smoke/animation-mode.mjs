import {expect} from "@playwright/test";

// An 8 fps stepped player can emit at most two authored poses in any window
// shorter than 250 ms. Sample interpolated geometry at three known times
// inside one 125 ms authored frame, instead of counting display refreshes.
async function interpolates(page, surface) {
  const play = page.locator("#play");
  const wasPlaying = (await play.textContent()) === "Pause";
  const paneScrub = page.getByLabel("Animation time");
  const viewScrub = page.locator("#scrub");
  const usePane = await paneScrub.isVisible().catch(() => false);
  const useViewScrub = !usePane && await viewScrub.count() > 0;
  const restoreMs = usePane ? await paneScrub.inputValue()
    : useViewScrub ? await viewScrub.inputValue()
    : null;
  const poses = await page.evaluate(async ({selector, usePane, useViewScrub}) => {
    const times = [1.0, 1.04, 1.08];
    const paint = async seconds => {
      const ms = String(Math.round(seconds * 1000));
      const fire = el => { el.value = ms; el.dispatchEvent(new Event("input", {bubbles: true})); };
      if (usePane) {
        const pane = document.getElementById("anim-time");
        if (!pane) return false;
        fire(pane);
        return true;
      }
      if (useViewScrub) {
        const scrub = document.getElementById("scrub");
        if (!scrub) return false;
        fire(scrub);
        return true;
      }
      // Bundled app/web View has no #scrub; import only when that hook is needed.
      const editor = await import("./editor.js").catch(() => null);
      if (!editor?.seekPlayback) return false;
      editor.seekPlayback(seconds);
      return true;
    };
    const out = [];
    for (const seconds of times) {
      if (!await paint(seconds)) return null;
      out.push(document.querySelector(selector)?.innerHTML ?? "");
    }
    return out;
  }, {selector: surface, usePane, useViewScrub});
  expect(poses, "Playback seek is available for interpolation sampling").not.toBeNull();
  expect(new Set(poses).size, "Three distinct projected poses inside one authored 125 ms frame interval").toBe(3);
  if (restoreMs != null) {
    const control = usePane ? paneScrub : viewScrub;
    await control.evaluate((el, value) => {
      el.value = value;
      el.dispatchEvent(new Event("input", {bubbles: true}));
    }, restoreMs);
  }
  // Preview hides the player controls; only resume where the player is shown.
  if (wasPlaying && await play.isVisible() && (await play.textContent()) !== "Pause") await play.click();
}

export async function exerciseYagi(page, {surface, bytes, save}) {
  const picture = page.locator(surface), pane = page.locator("#animation-pane");
  const edit = page.getByRole("button", {name:"Edit", exact:true});
  await expect(edit).toBeVisible();
  await expect(pane).toBeHidden();
  await expect(page.locator("#play")).toHaveText("Pause");
  await interpolates(page, surface);
  await page.locator("#play").click();
  await picture.scrollIntoViewIfNeeded();
  const bounds = await picture.boundingBox();
  const x = bounds.x + bounds.width/2, y = bounds.y + bounds.height/2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 32, y + 18, {steps:3});
  await page.mouse.up();
  await expect(page.locator("#editing-banner")).toBeHidden();
  expect(await save()).toEqual(bytes);

  // Stop explicitly so the first pose can be compared with the pose on Edit.
  // Stop is hidden while paused at time 0 (a looping card can pause right on the loop point),
  // so resume playback first; Stop shows whenever playback is running.
  const stop = page.locator("#playback [data-stop]");
  if (!await stop.isVisible() && (await page.locator("#play").textContent()) !== "Pause") await page.locator("#play").click();
  await stop.click();
  const first = await picture.innerHTML();
  await page.locator("#play").click();
  await edit.click();
  await expect(page.locator("#editing-banner")).toBeVisible();
  await expect(page.locator("#playback")).toBeHidden();
  await expect(pane).toBeVisible();
  expect(await picture.innerHTML()).toBe(first);
  const steps = pane.getByLabel("Animation steps");
  await expect(steps.locator("option:checked")).toHaveText(/Rotation Y · object 1/);
  await expect(pane.getByLabel("Duration (ms)")).toHaveValue("4000");
  await expect(pane.getByLabel("Rotation angle")).toHaveValue("360");
  await expect(pane.getByLabel("Rotation direction")).toHaveValue("1");
  await expect(pane.getByLabel("Track easing")).toHaveValue("0");
  const highlighted = await picture.evaluate(svg => ({
    marked: svg.getAnimations({subtree:true}).filter(a => a.id === "animation-selection").length,
    shapes: svg.querySelectorAll("path,line,rect,polyline,polygon,circle,ellipse,text,image,use").length,
  }));
  expect(highlighted.marked).toBeGreaterThan(0);
  expect(highlighted.marked).toBeLessThan(highlighted.shapes);
  const scrub = pane.getByLabel("Animation time");
  await scrub.evaluate(el => { el.value = 800; el.dispatchEvent(new Event("input", {bubbles:true})); });
  const pose = await picture.innerHTML();
  expect(pose).not.toBe(first);
  await pane.getByRole("button", {name:"Preview", exact:true}).click();
  await expect(pane.getByLabel("Rotation angle")).toBeDisabled();
  await expect(page.locator("#mode")).toBeDisabled();
  await page.keyboard.press("Delete");
  await interpolates(page, surface);
  await page.keyboard.press("Escape");
  await expect(scrub).toHaveValue("800");
  await expect(steps.locator("option:checked")).toHaveText(/Rotation Y/);
  expect(await picture.innerHTML()).toEqual(pose);
  expect(await save()).toEqual(bytes);
  await pane.getByRole("button", {name:"Add key at playhead"}).click();
  await expect(pane.getByLabel("Keyframe").locator("option")).toHaveCount(3);
  for (const [label,value] of [["Rotation angle","720"],["Duration (ms)","6000"]]) {
    const input = pane.getByLabel(label);
    await input.fill(value); await input.press("Tab");
  }
  await pane.getByLabel("Rotation direction").selectOption("-1");
  await pane.getByLabel("Track easing").selectOption("2");
  await page.locator("#mode").click();
  await expect(edit).toBeVisible();
  await expect(pane).toBeHidden();
  await expect(page.locator("#playback")).toBeVisible();
  return save();
}
