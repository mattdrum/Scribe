import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import * as core from "../dist/pkg/scribe_preview.js";
import { decode } from "./shared-editor-fixtures.js";
import { newDrawingDoc } from "../../app/web/editor-model.mjs";

test.use({ serviceWorkers: "block", timezoneId: "America/New_York" });
test.beforeEach(async ({ page }) => {
  await page.clock.setFixedTime(new Date("2026-12-13T17:24:00Z"));
});

test("the outgoing From controls VCARD deduplication without changing the saved header", async ({page}) => {
  const doc = newDrawingDoc();
  doc.caps |= 32;
  doc.msg = {from: "W1AW", subject: "Carried", to: [{call: "W1AW"}], priority: 2};
  doc.chunks.push({type: "r", ops: [["VCARD", [[19, "W1AW"]]], ["VCARD", [[19, "K2XYZ"]]]]});
  const receipt = Buffer.from(core.encode(JSON.stringify(doc)));
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#file").setInputFiles({name: "contact.sbrd", mimeType: "application/vnd.scribe", buffer: receipt});
  await expect(page.locator("#name")).toHaveText("contact.sbrd");
  for (const [from, other] of [["K2XYZ", "W1AW"], ["W1AW", "K2XYZ"]]) {
    await page.evaluate(call => {
      localStorage.setItem("scribe.station.v1", JSON.stringify({ call }));
      window.dispatchEvent(new Event("storage"));
    }, from);
    const download = page.waitForEvent("download");
    await page.locator("#export").click();
    const actual = decode(readFileSync(await (await download).path()));
    expect(actual.msg).toEqual({from, to: [{call: "W1AW"}], priority: 2});
    expect(actual.chunks.at(-1).ops).toEqual([["VCARD", [[19, other]]]]);
  }
  const saved = page.waitForEvent("download");
  await page.locator("#save").click();
  expect(readFileSync(await (await saved).path())).toEqual(receipt);
});

function starter() {
  const card = core.starter_card(JSON.stringify({template: 2, by_ref: true, slots: {
    call: "W1AW", their_call: "K2XYZ", greeting: "Field contact",
  }}));
  const doc = decode(card);
  doc.msg = {from: "W1AW", subject: "Carried subject"};
  doc.chunks.push({type: "D", pass: 0, ops: [
    ["REPEAT", 1, 0, 0, 0, [["TEXT", [10, 30], "Subject: Drawing text"]]],
  ]});
  return Buffer.from(core.encode(JSON.stringify(doc)));
}

async function openFill(page) {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({call: "K2XYZ", send: "file"}));
    Object.defineProperty(navigator, "canShare", {value: () => false});
  });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#file").setInputFiles({name: "field.sbrd", mimeType: "application/vnd.scribe", buffer: starter()});
  await expect(page.locator("body")).toHaveClass(/qso-mode/);
}

async function send(page) {
  const download = page.waitForEvent("download");
  await page.locator("#send-card").click();
  return decode(readFileSync(await (await download).path())).msg;
}

test("Fill sends the current To chips, typed subject, UTC minute, location and priority", async ({page}) => {
  await openFill(page);
  await page.locator("#radio-call").evaluate(el => { el.value = "W1AW"; el.dispatchEvent(new Event("input")); });
  const to = page.locator("#header-to"), time = page.locator("#header-time");
  const subject = page.locator("#header-subject"), loc = page.locator("#header-location");
  const priority = page.locator("#header-priority");
  await expect(time).toHaveValue("");
  await expect(subject).toHaveValue("");
  expect(await send(page)).toEqual({from: "K2XYZ"});
  for (const target of ["w1aw", "@SCRIBENET", "CQ", "CQ DX", "CQ FN31pr", "@EVERYONE"]) {
    await to.fill(target);
    await to.press("Enter");
  }
  await page.getByRole("button", {name: "Remove CQ DX", exact: true}).click();
  await subject.fill("Net check-in");
  await time.fill("2026-12-13T09:15");
  await loc.fill("FN31pr");
  await priority.selectOption("3");
  const expected = {from: "K2XYZ", to: [{call: "W1AW"}, {group: "SCRIBENET"}, {cq: null},
    {cq_grid: "FN31pr"}, {everyone: true}], subject: "Net check-in", priority: 3,
    time: Date.UTC(2026, 11, 13, 9, 15) / 60000, loc: {grid: "FN31pr"}};
  expect(await send(page)).toEqual(expected);
  await loc.fill("91, -72.75");
  await expect(page.locator("#send-card")).toBeDisabled();
  await loc.fill("41.25, -72.75");
  await priority.selectOption("1");
  await subject.fill(" field   CONTACT ");
  delete expected.subject;
  expect(await send(page)).toEqual({...expected, priority: 1,
    loc: {lat: 41.25, lon: -72.75, lat_e5: 4125000, lon_e5: -7275000}});
  await subject.fill("Drawing text");
  await time.fill("");
  await loc.fill("");
  await priority.selectOption("0");
  expect(await send(page)).toEqual({from: "K2XYZ", to: expected.to});
  for (let i = 0; i < expected.to.length; i++) {
    await page.locator("#header-chips button").first().click();
  }
  expect(await send(page)).toEqual({from: "K2XYZ"});
});

test("recipient drafts survive cancel and reverting the recipient clears the warning", async ({page}) => {
  await openFill(page);
  const to = page.locator("#header-to");
  await to.fill("bad value");
  await page.locator("#reply-card").click();
  await expect(page.locator("#replace-save")).toBeHidden();
  await page.locator("#replace-cancel").click();
  await expect(to).toHaveValue("bad value");
  await to.fill("W2ABC");
  await to.press("Enter");
  await page.locator("#reply-card").click();
  await expect(page.locator("#replace-message")).toBeVisible();
  await page.locator("#replace-cancel").click();
  await page.getByRole("button", {name: "Remove W2ABC"}).click();
  await page.locator("#reply-card").click();
  await expect(page.locator("body")).toHaveClass(/reply-mode/);
});

test("changing a received card into a design asks before clearing the outgoing subject", async ({page}) => {
  await openFill(page);
  const subject = page.locator("#header-subject");
  await subject.fill("Keep this");
  await page.locator("#customize").click();
  await page.locator("#replace-cancel").click();
  await expect(subject).toHaveValue("Keep this");
  await expect(page.locator("body")).toHaveClass(/qso-mode/);
});

test("Save card only keeps the card edit and excludes the outgoing draft", async ({page}) => {
  await openFill(page);
  await page.getByLabel("Contact callsign").fill("K3XYZ");
  await page.locator("#header-subject").fill("Outgoing only");
  await page.locator("#reply-card").click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", {name: "Save card only"}).click();
  const saved = decode(readFileSync(await (await download).path()));
  const ref = saved.chunks.find(c => c.ext_id === 67);
  expect(JSON.parse(core.starter_read(ref.data.$hex)).slots.their_call).toBe("K3XYZ");
  expect(saved.msg?.subject).not.toBe("Outgoing only");
  await expect(page.locator("body")).toHaveClass(/reply-mode/);
});

test("a reply keeps the parent From as its To and starts with an empty Subject", async ({page}) => {
  await openFill(page);
  await page.locator("#header-subject").fill("Only on the parent");
  await page.locator("#reply-card").click();
  await expect(page.locator("#replace-save")).toBeHidden();
  await expect(page.locator("#replace-cancel")).toBeFocused();
  await page.locator("#replace-cancel").click();
  await expect(page.locator("#header-subject")).toHaveValue("Only on the parent");
  await page.locator("#reply-card").click();
  await page.locator("#replace-discard").click();
  await expect(page.locator("body")).toHaveClass(/reply-mode/);
  await expect(page.locator("#header-chips")).toHaveText("W1AW");
  await expect(page.locator("#header-subject")).toHaveValue("");
  expect(await send(page)).toEqual({from: "K2XYZ", to: [{call: "W1AW"}]});
});
