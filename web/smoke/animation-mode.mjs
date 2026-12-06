import {expect} from "@playwright/test";

// An 8 fps player can draw at most two distinct poses in any 124 ms window.
// Sample the actual projected geometry after paint, on the host's display clock.
async function interpolates(page, surface) {
  const result = await page.evaluate(selector => new Promise(resolve => {
    const recent = [];
    let start;
    function sample(time) {
      start ??= time;
      const svg = document.querySelector(selector);
      const pose = svg?.innerHTML;
      if (pose && pose !== recent.at(-1)?.pose) recent.push({time, pose});
      while (recent.length && recent[0].time <= time - 124) recent.shift();
      if (recent.length >= 3 || time - start >= 2200) resolve(recent.length >= 3);
      else requestAnimationFrame(sample);
    }
    requestAnimationFrame(sample);
  }), surface);
  expect(result, "Three distinct projected poses inside one authored 125 ms frame interval").toBe(true);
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
  await page.locator("#playback [data-stop]").click();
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
