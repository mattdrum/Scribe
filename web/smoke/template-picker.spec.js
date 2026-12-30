import { test, expect } from "@playwright/test";
import { pickLook } from "./picker-helper.mjs";
import { pickTool } from "./tool-helper.mjs";

const dialog = page => page.getByRole("dialog", { name: "Choose a card look" });
async function open(page) {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new-card").click();
  return dialog(page);
}

test("New card shows one illustrated tile per family in a full-screen picker", async ({ page }) => {
  const picker = await open(page);
  await expect(picker).toHaveAttribute("aria-modal", "true");
  expect(await picker.boundingBox()).toEqual({ x: 0, y: 0, ...page.viewportSize() });
  await expect(picker.getByRole("heading", { level: 3 }).filter({hasNotText: /^(Style|Theme)$/})).toHaveText([
    "QSL and contest", "Activations", "DX and satellite", "Greetings and reports",
  ]);
  await expect(picker.getByLabel("Find a template")).toBeFocused();
  const tiles = picker.locator("[data-family]");
  await expect(tiles).toHaveCount(11);
  for (const tile of await tiles.all()) {
    await tile.scrollIntoViewIfNeeded();
    await expect(tile.locator("svg image")).toHaveAttribute("href", /^data:image\/svg\+xml;charset=utf-8,%3Csvg/);
  }
  await page.keyboard.press("Escape");
  await expect(picker).toBeHidden();
  await expect(page.locator("#new-card")).toBeFocused();
});

test("search finds POTA", async ({ page }) => {
  const picker = await open(page);
  await picker.getByLabel("Find a template").fill("pota");
  await expect(picker.locator("[data-family]")).toHaveCount(1);
  await expect(picker.locator("[data-family]")).toHaveAttribute("data-family", "pota");
});

test("starred families appear first and survive reload", async ({ page }) => {
  const picker = await open(page);
  const star = picker.getByRole("button", { name: "Star Parks on the Air" });
  await star.click();
  async function checkStarred() {
    await expect(picker.locator("h3").first()).toHaveText("Starred");
    await expect(picker.locator("h3 + div").first().locator("[data-family]")).toHaveAttribute("data-family", "pota");
    await expect(star).toHaveAttribute("aria-pressed", "true");
    await expect(picker.locator("[data-family]")).toHaveCount(11);
  }
  await checkStarred();
  await page.reload();
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new-card").click();
  await checkStarred();
});

test("choosing a style and theme updates the live preview", async ({ page }) => {
  const picker = await open(page);
  const preview = picker.getByRole("img", { name: "Card preview" });
  const before = await preview.innerHTML();
  const portrait = picker.locator('[data-template-id="2"]');
  await portrait.click();
  await expect(portrait).toHaveAttribute("aria-pressed", "true");
  const afterStyle = await preview.innerHTML();
  expect(afterStyle).not.toBe(before);
  await expect(picker.locator("[data-theme-id]")).toHaveCount(14);
  const theme = picker.locator('[data-theme-id="13"]');
  await theme.click();
  await expect(theme).toHaveAttribute("aria-pressed", "true");
  expect(await preview.innerHTML()).not.toBe(afterStyle);
});

test("Use this opens the fields and Change look carries the callsign", async ({ page }) => {
  await open(page);
  await pickLook(page, { template: 1 });
  await expect(dialog(page)).toBeHidden();
  const form = page.locator("#qso-form");
  await expect(form).toBeVisible();
  await expect(page.locator("#qso-layout")).toHaveCount(0);
  await expect(form.getByRole("combobox", { name: "Theme", exact: true })).toHaveCount(0);
  await expect(page.locator("#fill-bar").getByRole("button", { name: "Change look" })).toBeVisible();
  const call = form.getByLabel("Your callsign");
  await expect(call).toBeFocused();
  await call.fill("K4TST");
  await pickLook(page, { template: 5, change: true });
  await expect(call).toHaveValue("K4TST");
  await form.getByRole("button", { name: "Place symbol" }).click();
  await page.locator("#picture svg.recv").click({ position: { x: 45, y: 35 } });
  const remove = form.getByRole("button", { name: "Remove last addition" });
  await expect(remove).toBeEnabled();
  await pickLook(page, { template: 5, theme: 13, change: true });
  await expect(remove).toBeEnabled();
  await expect(call).toHaveValue("K4TST");
});

test("Fill shows the live card, validates Send, and opens Designer from Customize", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K4TST" })));
  await open(page);
  await pickLook(page, { template: 5 });
  await expect(page.locator("body")).toHaveClass(/\bqso-mode\b/);
  for (const selector of ["#menubar", "#tool-palette", ".dock-tabs", "#statusbar", "#page-nav", "#mode", "#new", "#open", "#export"]) {
    await expect(page.locator(selector)).toBeHidden();
  }
  const bar = page.locator("#fill-bar");
  await expect(bar).toBeInViewport();
  const picture = page.locator("#picture svg.recv");
  await expect(picture).toBeVisible();
  await expect(page.locator("#qso-form")).not.toContainText(/base artwork is locked|Filled example/i);
  const contact = page.getByLabel("Contact callsign");
  const before = await picture.innerHTML();
  await contact.fill("W1AW");
  await expect.poll(() => picture.innerHTML()).not.toBe(before);
  await contact.clear();
  await bar.locator("#send-card").click();
  await expect(contact).toHaveAttribute("aria-invalid", "true");
  await expect(contact).toBeFocused();
  await expect(bar.locator("#send-menu")).toBeHidden();
  await bar.getByRole("button", { name: "Customize" }).click();
  await expect(page.locator("body")).not.toHaveClass(/\bqso-mode\b/);
  await expect(page.locator("#tool-palette")).toBeVisible();
  await expect(page.locator("header.top #send-control")).toBeVisible();
});

test("Cancel on Use this keeps the unsaved drawing", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await pickTool(page, "text");
  await page.locator("#label").fill("KEEP ME");
  await page.locator("#picture svg.recv").click({ position: { x: 80, y: 70 } });
  const layers = page.locator("#layers");
  await expect(layers).toContainText("Text: KEEP ME");
  await pickLook(page, { template: 5 });
  const replace = page.locator("#replace-dialog");
  await expect(replace).toBeVisible();
  await replace.getByRole("button", { name: "Cancel" }).click();
  await expect(replace).toBeHidden();
  await expect(page.locator("body")).not.toHaveClass(/\bqso-mode\b/);
  await expect(layers).toContainText("Text: KEEP ME");
});

test("Fill keeps a missing transmitting callsign reachable on a phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript(() => localStorage.setItem("scribe.station.v1", "{}"));
  await open(page);
  await pickLook(page, { template: 5 });
  await page.getByLabel("Your callsign", { exact: true }).fill("K4TST");
  await page.getByLabel("Contact callsign").fill("W1AW");
  await expect(page.locator(".dock-tabs")).toBeHidden();
  await page.locator("#fill-bar #send-card").click();
  const transmitter = page.getByLabel("Transmitting callsign");
  await expect(transmitter).toBeInViewport();
  await expect(transmitter).toBeFocused();
  await expect(transmitter).toHaveAttribute("aria-invalid", "true");
  await transmitter.fill("K4TST");
  await expect(transmitter).not.toHaveAttribute("aria-invalid");
  await page.getByRole("button", { name: "Customize" }).click();
  await expect(page.locator("#browser-radio #radio-call")).toHaveValue("K4TST");
});

test("reply looks restrict the picker, validate the choice, and skip a single choice", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const { replyTemplates, chooseReplyLook, buildReply } = await import("/reply-builder.mjs");
    const parentBytes = api.starter_card(JSON.stringify({ template: 1, by_ref: true, slots: {call: "W1AW", their_call: "K4TST"} }));
    const ids = replyTemplates(api, parentBytes);
    const current = { template: 1, theme: 1 };
    let offered, initial;
    const chosen = await chooseReplyLook({ api, parentBytes, current, picker: { open(options) {
      offered = options.allowedIds;
      initial = options.current;
      options.onUse({ layout: { id: 2 } });
    } } });
    const cancelled = await chooseReplyLook({ api, parentBytes, picker: { open: o => o.onCancel() } });
    const palette = JSON.parse(api.starter_palette());
    palette.templates = palette.templates.filter(t => t.id === 1);
    const limited = { ...api, starter_palette: () => JSON.stringify(palette) };
    const only = await chooseReplyLook({ api: limited, parentBytes,
      picker: { open() { throw Error("Unexpected picker for a single layout"); } } });
    const reply = template => buildReply(api, parentBytes, {reply_ref: "0001020304"}, {call: "K1ABC"}, {template});
    const ref = JSON.parse(api.decode_json(reply(chosen).bytes)).chunks.find(c => c.ext_id === 67);
    let error;
    try { reply(5); } catch (e) { error = e.message; }
    const fallback = replyTemplates(api, api.encode(api.blank(320, 240)));
    return {ids, offered, initial, chosen, cancelled, only, template: JSON.parse(api.starter_read(ref.data.$hex)).template, error, fallback};
  });
  expect(result).toEqual({
    ids: [1,2,3,4], offered: [1,2,3,4], initial: {template: 1, theme: 1}, chosen: 2, cancelled: null,
    only: 1, template: 2, error: "Reply template is not valid for this card.", fallback: [1,2,3,4,5,6,9,10,11,12,13,14,15,16,17,18,25,26],
  });
});

test("reselecting the animated Field Day tile, stage and orientation keeps animation", async ({ page }) => {
  const picker = await open(page);
  await picker.getByRole("button", { name: "Art styles" }).click();
  const tile = picker.getByRole("button", { name: "Field Day", exact: true });
  await tile.click();
  const toggle = picker.getByLabel("Animate");
  await toggle.check();
  for (const button of [tile, picker.locator('[data-stage="CQ"]'), picker.locator('[data-portrait="false"]')]) {
    await button.click();
    await expect(toggle).toBeChecked();
  }
  await picker.getByRole("button", { name: "Use this" }).click();
  await page.locator("#change-look").click();
  await expect(toggle).toBeChecked();
});
