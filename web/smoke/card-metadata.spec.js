import { test, expect } from "@playwright/test";
import { createHash } from "node:crypto";
import * as core from "../dist/pkg/scribe_preview.js";
import { decode } from "./shared-editor-fixtures.js";
import { newDrawingDoc } from "../../app/web/editor-model.mjs";

test.use({ serviceWorkers: "block" });
const meta = { DESC: "Field notes", LICENSE: "CC0", SERIAL: 12 };
const doc = newDrawingDoc();
doc.msg = { from: "K2XYZ" };
doc.caps |= 32;
doc.chunks[0].ops.push(["REPEAT", 1, 0, 0, 0, [["META", [[14, meta.SERIAL]]]]]);
doc.chunks.push({ type: "r", ops: [
  ["META", [[1, "Old title"], [3, "W1AW"], [4, 120], [7, meta.DESC]]],
  ["META", [[9, meta.LICENSE]]],
] });
const legacy = Buffer.from(core.encode(JSON.stringify(doc)));
const file = (name, buffer) => ({ name, buffer, mimeType: name.endsWith(".json") ? "application/json" : "application/vnd.scribe" });
const bytesOf = record => Buffer.from(record.data);
const records = b => decode(b).chunks.flatMap(c => (c.ops || []).flat(Infinity)).filter(word => word === "META");

async function pages(page) {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ", grid: "FN31pr", send: "file" }));
    Object.defineProperty(navigator, "canShare", { value: () => false });
    window.writes = [];
    window.addEventListener("scribe:save", e => {
      e.preventDefault();
      window.writes.push({ name: e.detail.name, data: Array.from(e.detail.bytes) });
    });
  });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
}
async function open(page, files) {
  await page.locator("#file").setInputFiles(files);
  const card = files.find(f => f.name.endsWith(".sbrd"));
  await expect(page.locator("#name")).toHaveText(card.name);
}
async function writes(page, button, count) {
  await page.evaluate(() => { window.writes = []; });
  await page.locator(button).click();
  await expect.poll(() => page.evaluate(() => window.writes.length)).toBe(count);
  return page.evaluate(() => window.writes);
}

test("legacy META moves out of edited bytes and round-trips only with its matching companion", async ({page}) => {
  await pages(page);
  await open(page, [file("legacy.sbrd", legacy)]);
  const original = await writes(page, "#save-original", 1);
  expect(bytesOf(original[0])).toEqual(legacy);
  const untouched = await writes(page, "#save", 2);
  expect(bytesOf(untouched[0])).toEqual(legacy);
  const [sent] = await writes(page, "#send-card", 1);
  expect(records(bytesOf(sent))).toEqual([]);
  expect(decode(bytesOf(sent)).msg.from).toBe("K2XYZ");

  await page.locator("#mode").click();
  await page.locator("#paper-colour").selectOption("4");
  const [card, side] = await writes(page, "#save", 2);
  expect([card.name, side.name]).toEqual(["legacy.sbrd", "legacy.sbrd.meta.json"]);
  expect(records(bytesOf(card))).toEqual([]);
  expect(decode(bytesOf(card)).canvas.bg).toBe(4);
  expect(JSON.parse(bytesOf(side))).toEqual({ sha256: createHash("sha256").update(bytesOf(card)).digest("hex"), meta });

  // Start fresh, with the JSON first, to rule out metadata carried over in memory.
  await page.reload();
  await expect(page.locator("#bytes")).toContainText("bytes");
  await open(page, [file(side.name, bytesOf(side)), file(card.name, bytesOf(card))]);
  const again = await writes(page, "#save", 2);
  expect(bytesOf(again[0])).toEqual(bytesOf(card));
  expect(JSON.parse(bytesOf(again[1])).meta).toEqual(meta);

  for (const [i, companions] of [
    [], [file("other.sbrd.meta.json", bytesOf(side))],
    [file("case2.sbrd.meta.json", bytesOf(untouched[1]))],
    [file("case3.sbrd.meta.json", Buffer.from("{"))],
  ].entries()) {
    await open(page, [file("case" + i + ".sbrd", bytesOf(card)), ...companions]);
    expect(bytesOf((await writes(page, "#save", 1))[0])).toEqual(bytesOf(card));
    await expect(page.locator("#save")).toBeEnabled();
  }
});

test.describe("native document provider", () => {
  test.use({ userAgent: "Mozilla/5.0 (Linux; Android 14)" });
  for (const packaged of [false, true]) {
    test("awaits the companion and supports retry on " + (packaged ? "the workspace" : "Pages"), async ({page}) => {
      await page.addInitScript(() => {
        localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ" }));
        window.calls = [];
        window.__TAURI_INTERNALS__ = { invoke: async (command, args) => {
          if (command !== "save_android_document") return null;
          window.calls.push(args);
          return window.calls.length !== 2;
        } };
      });
      await page.goto(packaged ? "http://127.0.0.1:4187/?example=chart_bars" : "/");
      await expect(page.locator(packaged ? "#viewport svg" : "#picture svg")).toBeVisible();
      await page.locator("#file").setInputFiles(file("local.sbrd", legacy));
      await expect(page.locator(packaged ? "#document-title" : "#name")).toContainText("local.sbrd");
      const status = page.locator(packaged ? "#file-save-result" : "#status");
      await page.locator("#save").click();
      await expect(status).toHaveText("Metadata save incomplete.");
      await page.locator("#save").click();
      await expect(status).toContainText(/saved/i);
      const calls = await page.evaluate(() => window.calls);
      expect(calls.map(c => c.name)).toEqual(["local.sbrd", "local.sbrd.meta.json", "local.sbrd", "local.sbrd.meta.json"]);
      expect(Buffer.from(calls[2].bytes, "base64")).toEqual(legacy);
      expect(JSON.parse(Buffer.from(calls[3].bytes, "base64")).meta).toEqual(meta);
    });
  }
});

test("form library saves metadata beside the form and preserves it on resave", async ({page}) => {
  await page.goto("/custom-forms.html");
  await page.getByRole("button", { name: "Edit sample design" }).click();
  await page.getByLabel("Library tags").fill("field notes");
  await page.getByRole("button", { name: "Save to library" }).click();
  await expect(page.getByRole("status")).toContainText("Design saved");
  const key = "scribe.local-custom-forms.v1";
  const row = await page.evaluate(key => JSON.parse(localStorage.getItem(key))[0], key);
  expect(row.meta).toEqual({ KEYWORDS: "field notes" });
  expect(JSON.parse(row.data)).not.toHaveProperty("meta");
  await page.evaluate(({ key, row }) => {
    row.meta.LICENSE = "CC0";
    localStorage.setItem(key, JSON.stringify([row]));
  }, { key, row });
  await page.reload();
  await page.getByTitle("Edit saved form version").click();
  await page.getByRole("button", { name: "Save to library" }).click();
  await expect(page.getByRole("status")).toContainText("Design saved");
  expect(await page.evaluate(key => JSON.parse(localStorage.getItem(key))[0].meta, key))
    .toEqual({ KEYWORDS: "field notes", LICENSE: "CC0" });
});
