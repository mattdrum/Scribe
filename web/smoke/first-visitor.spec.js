import {test, expect} from "@playwright/test";
import {readFileSync} from "node:fs";

const hero = readFileSync(new URL("../samples/landing-qsl.sbrd", import.meta.url));
test.use({serviceWorkers: "block"});
async function visit(page, width, height) {
  await page.setViewportSize({width, height});
  await page.goto("/");
  await expect(page.locator("#bytes")).toHaveText(hero.length + " bytes");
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
  expect(y).toBeLessThan(100);
  for (const id of ["qso-library", "sample-library"]) {
    const panel = page.locator("#" + id);
    await expect(panel).toHaveJSProperty("open", false);
    expect((await panel.boundingBox()).y).toBeGreaterThan(y + height);
    await panel.locator("summary").click();
    await expect(panel).toHaveJSProperty("open", true);
  }
});
test("Pages ships the README marks for the masthead, browser tab and QUILL replay", async ({page}) => {
  await visit(page, 390, 844);
  const favicon = page.locator('link[rel="icon"]');
  for (const [name, icon] of [["scribe", page.locator(".brand img")], ["quill", page.locator("#try-quill img")]]) {
    await expect(icon).toBeVisible();
    await expect(icon).toHaveJSProperty("naturalWidth", 48);
    const path = await icon.getAttribute("src");
    if (name === "scribe") await expect(favicon).toHaveAttribute("href", path);
    const response = await page.request.get(path);
    expect(await response.body()).toEqual(readFileSync(new URL("../../docs/media/readme-v2/branding/" + name + ".png", import.meta.url)));
  }
  await page.goto("/licenses.html");
  await expect(page.locator(".brand img")).toHaveAttribute("src", "branding/scribe.png");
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
    expect(await saved(page)).toEqual(hero);
    await page.getByLabel("Card design").selectOption("5");
    const compact = await saved(page);
    await page.locator("#fill-form").click();
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    await expect(page.locator("#view")).toBeFocused();
    await expect(page.locator('#tools [data-tool="select"]')).toBeInViewport();
    expect(await saved(page)).toEqual(compact);
  });
}
test("selection, history and reset share their command and shortcut state", async ({page}) => {
  await visit(page, 1366, 850);
  const group = page.locator("#group"), undo = page.locator("#undo"), reset = page.locator("#reset-view");
  await expect(group).toBeDisabled();
  await expect(group).toHaveAttribute("aria-description", /two or more/);
  await expect(group).toHaveAttribute("title", /two or more.*Ctrl\/Cmd\+G/);
  await expect(reset).toBeHidden();
  // Two independent drawing rows in the same chunk of the received QSL.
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
