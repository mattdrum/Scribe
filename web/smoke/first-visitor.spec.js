import { expectAirSize } from "./air-size.mjs";
import { pickLook } from "./picker-helper.mjs";
import {test, expect} from "@playwright/test";
import { openAdvanced } from "./tool-helper.mjs";
import {readFileSync} from "node:fs";

const hero = readFileSync(new URL("../samples/landing-qsl.sbrd", import.meta.url));
test.use({serviceWorkers: "block"});
async function visit(page, width, height) {
  await page.setViewportSize({width, height});
  await page.goto("/");
  await expect(page.locator("#name")).toHaveText("QSL card");
  await expectAirSize(page);
}
async function saved(page) {
  const event = page.waitForEvent("download");
  await page.locator("#save").click();
  return readFileSync(await (await event).path());
}
test("first phone screen shows the entire QSL and its byte count before either library", async ({page}) => {
  await visit(page, 390, 844);
  const card = page.locator("#picture svg.recv");
  await expect(card).toBeInViewport({ratio: 1});
  await expect(page.locator("#bytes")).toBeInViewport({ratio: 1});
  const {y, height} = await card.boundingBox();
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  expect(y).toBeGreaterThanOrEqual(0);
  expect(y + height).toBeLessThanOrEqual(844);
  expect(y).toBeLessThan(100);
  for (const id of ["qso-library", "sample-library"]) {
    const panel = page.locator("#" + id);
    await expect(panel).toHaveJSProperty("open", false);
    expect((await panel.boundingBox()).y).toBeGreaterThan(y + height);
    await panel.locator(":scope > summary").click();
    await expect(panel).toHaveJSProperty("open", true);
  }
});
test("Pages serves the app marks, install icons and social preview", async ({page}) => {
  await visit(page, 1366, 850);
  const fetchAsset = async path => {
    const response = await page.request.get(path);
    expect(response.ok()).toBeTruthy();
    return response.body();
  };
  // PNG dimensions are in the IHDR immediately after its eight-byte signature.
  const dimensions = png => [png.readUInt32BE(16), png.readUInt32BE(20)];
  const mark = page.locator(".brand img");
  await expect(mark).toBeVisible();
  await expect(mark).toHaveAttribute("src", "icon.svg");
  await expect(page.locator('link[rel=icon][sizes=any]')).toHaveAttribute("href", "icon.svg");
  await expect(page.locator("#try-quill img")).toHaveJSProperty("naturalWidth", 24);
  await expect(page.locator("#quill-chat-panel summary img")).toHaveAttribute("src", "icons/quill-24.png");
  const ico = await fetchAsset(await page.locator('link[rel=icon][type="image/x-icon"]').getAttribute("href"));
  const sizes = Array.from({length:ico.readUInt16LE(4)}, (_, i) => ico[6 + i * 16] || 256);
  expect(sizes.sort((a,b) => a-b)).toEqual([16,24,32,48,64,256]);
  expect(dimensions(await fetchAsset(await page.locator('link[rel=apple-touch-icon]').getAttribute("href")))).toEqual([180,180]);
  const manifest = JSON.parse(await fetchAsset(await page.locator('link[rel=manifest]').getAttribute("href")));
  for (const purpose of ["any", "maskable"]) {
    for (const size of [192,512]) {
      const icon = manifest.icons.find(entry => entry.sizes === size + "x" + size && entry.purpose === purpose);
      expect(dimensions(await fetchAsset(icon.src))).toEqual([size,size]);
    }
  }
  const social = new URL(await page.locator('meta[property="og:image"]').getAttribute("content"));
  expect(social.href).toBe("https://mattdrum.github.io/Scribe/media/scribe-social-wide.png");
  expect(dimensions(await fetchAsset("media/scribe-social-wide.png"))).toEqual([1200,630]);
  await page.goto("/licenses.html");
  await expect(page.locator(".brand img")).toHaveAttribute("src", "icon.svg");
});
test("Night Field is the initial chrome and appearance choices preserve the receipt", async ({page}) => {
  await page.emulateMedia({colorScheme:"light"});
  await visit(page, 1366, 850);
  const root = page.locator("html");
  await expect(root).toHaveAttribute("data-mode", "dark");
  await expect(root).toHaveAttribute("data-palette", "night");
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(25, 38, 43)");
  const card = page.locator("#picture svg.recv");
  const artwork = await card.evaluate(svg => svg.outerHTML);
  await page.locator(".menu summary").click();
  await page.getByRole("button", {name:"Appearance"}).click();
  await page.getByLabel("Display mode").selectOption("system");
  await page.getByLabel("Color theme").selectOption("marine");
  await page.getByRole("button", {name:"Done", exact:true}).click();
  await expect(root).toHaveAttribute("data-mode", "light");
  await page.emulateMedia({colorScheme:"dark"});
  await expect(root).toHaveAttribute("data-mode", "dark");
  await page.reload();
  await expect(root).toHaveAttribute("data-palette", "marine");
  await expect(card).toBeVisible();
  expect(await card.evaluate(svg => svg.outerHTML)).toBe(artwork);
  expect(await saved(page)).toEqual(hero);
});

test("desktop replay starts from above the fold and bulletin always gets its own review", async ({page}) => {
  await visit(page, 1366, 850);
  const start = page.getByRole("button", {name:"Try QUILL"});
  await expect(start).toBeInViewport({ratio:1});
  await start.click();
  const monitor = page.locator("#quill-chat-panel");
  await expect(monitor.getByRole("button", {name:"Stop replay"})).toBeInViewport();
  await monitor.getByRole("button", {name:"Conversations"}).click();
  const draft = monitor.getByLabel("Chat message");
  await draft.fill("Ready at the field desk");
  await monitor.getByRole("button", {name:"Review simulated message"}).click();
  const review = page.getByRole("region", {name:"Review before sending"});
  await expect(review).toContainText("Simulated chat");
  await page.locator("#radio-call").fill("W1QTH");
  await page.locator("#radio-send").click();
  await expect(review).toContainText("FM bulletin");
  await expect(review.getByRole("button", {name:"Confirm playback"})).toBeInViewport();
  await review.getByRole("button", {name:"Back", exact:true}).click();
  await expect(draft).toHaveValue("Ready at the field desk");
  await expect(page.locator("#rx-status")).not.toContainText("Playing");
  await expect(monitor.locator(".conversation")).not.toContainText("You →");
  await page.locator("#radio-send").click();
  await expect(review).toContainText("Confirm playback");
  await page.keyboard.press("Escape");
  await expect(review).toBeHidden();
});
for (const mobile of [false,true]) {
  test("form Close and Escape restore the card and drawing tools on " + (mobile ? "phone" : "desktop"), async ({page}) => {
    await visit(page, mobile ? 390 : 1366, mobile ? 844 : 850);
    if (mobile) await page.locator("#qso-library > summary").click();
    const dialog = page.getByRole("dialog", {name:"Form data entry"});
    await page.locator("#fill-form").click();
    await dialog.getByRole("button", {name:"Close", exact:true}).click();
    await expect(page.locator("#view")).toBeFocused();
    await expect(page.locator("#picture svg.recv")).toBeInViewport();
    await expect(page.locator('#tools [data-tool="select"]')).toBeInViewport();
    await expect(page.locator("#mode")).toHaveText("Edit");
    await expect(page.locator('#tools [data-tool="select"]')).toBeDisabled();
    expect(await saved(page)).toEqual(hero);
    await pickLook(page, { template: 5 });
    const compact = await saved(page);
    await pickLook(page, { template: 5, change: true });
    await expect(dialog).toHaveCount(0);
    await expect(page.locator("#qso-form")).toBeVisible();
    await expect(page.locator("#qso-form :focus")).toHaveCount(1);
    await expect(page.locator("#qso-form")).toContainText(/callsign|RST|QTH|grid/i);
    expect(await saved(page)).toEqual(compact);
  });
}
test("selection, history and reset share their command and shortcut state", async ({page}) => {
  await visit(page, 1366, 850);
  await page.getByRole("button", {name:"Edit",exact:true}).click();
  const group = page.locator("#group"), undo = page.locator("#undo"), reset = page.locator("#reset-view");
  await expect(group).toBeDisabled();
  await expect(group).toHaveAttribute("aria-description", /two or more/);
  await expect(group).toHaveAttribute("title", /two or more.*Ctrl\/Cmd\+G/);
  await expect(reset).toBeHidden();
  // Two independent drawing rows in the same chunk of the received QSL.
  await openAdvanced(page);
  const rows = page.locator("#tree button.node-line").filter({hasText:/TEXT/});
  await rows.nth(0).click();
  await expect(group).toBeDisabled();
  await page.keyboard.press("Control+g");
  await expect(undo).toBeDisabled();
  await expect(reset).toBeHidden();
  await rows.nth(1).click({modifiers:["Shift"]});
  await expect(group).toBeEnabled();
  await page.keyboard.press("Control+g");
  await expect(reset).toBeVisible();
  await expect(page.locator("#ungroup")).toBeEnabled();
  await undo.click();
  await expect(reset).toBeHidden();
  expect(await saved(page)).toEqual(hero);
  await page.locator("#redo").click();
  await reset.click();
  await expect(reset).toBeHidden();
  expect(await saved(page)).toEqual(hero);
});
