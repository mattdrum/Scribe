import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import * as core from "../dist/pkg/scribe_preview.js";
import { decode } from "./shared-editor-fixtures.js";
import { newDrawingDoc } from "../../app/web/editor-model.mjs";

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
    await page.locator("#radio-call").evaluate((el, call) => { el.value = call; el.dispatchEvent(new Event("input")); }, from);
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
