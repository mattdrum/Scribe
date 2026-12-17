import { test, expect } from "@playwright/test";
import * as core from "../dist/pkg/scribe_preview.js";
import { decode } from "./shared-editor-fixtures.js";
import { newDrawingDoc } from "../../app/web/editor-model.mjs";

const grid = (((((5 * 18 + 13) * 10 + 3) * 10 + 1) * 24 + 15) * 24 + 17) * 8 + 6;
const file = doc => Buffer.from(core.encode(JSON.stringify(doc)));

for (const sender of ["K2XYZ", "W1AW", undefined]) {
  test(`export cleans nested records against the outgoing header (${sender ?? "no From"})`, async ({page}) => {
    await page.addInitScript(call => localStorage.setItem("scribe.station.v1", JSON.stringify({ call, send: "file" })), sender ?? "");
    await page.goto("/");
    await expect(page.locator("#bytes")).toContainText("bytes");
    const doc = newDrawingDoc();
    doc.msg = { from: "W1AW", loc: {grid: "FN31pr"}, subject: "  field   NOTE " };
    doc.caps |= 32;
    doc.chunks[0].ops.push(["REPEAT", 1, 0, 0, 0, [
      ["TEXT", [1, 20], "Field note"], ["META", [[7, "private"]]],
    ]]);
    const fields = [[1, "Operator"], [19, "k2xyz"], [20, grid], [17, "local"]];
    doc.chunks.push({type: "r", ops: [
      ["META", [[7, "local"]]], ["VCARD", fields], ["VCARD", [[19, "W1AW"], [20, (5 * 18 + 13) * 800 + 31 * 8 + 4]]],
      ["VCARD", [[17, "private"]]],
    ]});
    const input = file(doc);
    await page.locator("#file").setInputFiles({name: "contact.sbrd", mimeType: "application/vnd.scribe", buffer: input});
    await expect(page.locator("#name")).toHaveText("contact.sbrd");
    const result = await page.evaluate(() => new Promise(resolve => {
      addEventListener("scribe:save", event => { event.preventDefault(); resolve([...event.detail.bytes]); }, {once: true});
      document.querySelector("#export").click();
    }));
    const got = decode(Buffer.from(result));
    expect(got.msg).not.toHaveProperty("subject");
    expect(got.msg.from).toBe(sender);
    expect(got.chunks.flatMap(ch => ch.ops.flat(Infinity))).not.toContain("META");
    expect(got.chunks[0].ops[0].at(-1)).toEqual([["TEXT", [1, 20], "Field note"]]);
    expect(got.chunks[1].ops).toEqual([
      ["VCARD", sender === "K2XYZ" ? [[1, "Operator"]] : [[1, "Operator"], [19, "k2xyz"]]],
      ["VCARD", doc.chunks[1].ops[2][1].filter(([key]) => key !== 19 || sender !== "W1AW")],
    ]);
  });
}

test("a restored starter keeps the author's contact record through Fill and trims the template", async ({page}) => {
  await page.addInitScript(() => localStorage.setItem("scribe.station.v1", JSON.stringify({call: "K2XYZ", send: "file"})));
  const template = decode(core.starter_card(JSON.stringify({template: 5, by_ref: true, slots: {call: "K2XYZ", their_call: "W1AW"}})));
  template.msg = {from: "K2XYZ", subject: " k2xyz "};
  template.caps |= 32;
  template.chunks.push({type: "r", ops: [["VCARD", [[1, "Operator"], [17, "local"], [19, "K2XYZ"]]]]});
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#file").setInputFiles({name: "starter.sbrd", mimeType: "application/vnd.scribe", buffer: file(template)});
  await expect(page.locator("#qso-form")).toBeVisible();
  const contact = page.getByLabel("Contact callsign");
  await contact.fill("");
  await contact.fill("W1AW");
  const result = await page.evaluate(() => new Promise(resolve => {
    Object.defineProperty(navigator, "canShare", {value: () => false});
    addEventListener("scribe:save", event => { event.preventDefault(); resolve([...event.detail.bytes]); }, {once: true});
    document.querySelector("#send-card").click();
  }));
  const got = decode(Buffer.from(result));
  expect(got.msg).not.toHaveProperty("subject");
  expect(got.chunks.find(ch => ch.type === "r").ops).toEqual([["VCARD", [[1, "Operator"]]]]);
  expect(got.canvas).toBeUndefined();
});
