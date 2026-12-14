import { test, expect } from "@playwright/test";
import * as core from "../dist/pkg/scribe_preview.js";
import { decode } from "./shared-editor-fixtures.js";
import { newDrawingDoc } from "../../app/web/editor-model.mjs";
import { readCardBundle, writeCardBundle } from "../../app/web/card-bundle.mjs";

test.use({ serviceWorkers: "block" });

const doc = newDrawingDoc();
doc.msg = { from: "W1AW", loc: { grid: "FN31pr" } };
doc.chunks[0].ops.push(["TEXT", [20, 40], "Field card"]);
doc.chunks.push({ type: "r", ops: [["VCARD", [[17, "private note"]]]] });
const source = core.encode(JSON.stringify(doc));
const file = (name, bytes) => ({ name, mimeType: "application/octet-stream", buffer: Buffer.from(bytes) });
const ops = bytes => decode(bytes).chunks.flatMap(chunk => chunk.ops || []);

async function setup(page, launched) {
  await page.addInitScript(launched => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ", grid: "FN31pr" }));
    if (launched) window.__TAURI_INTERNALS__ = { invoke: async command => command === "opened_file" ? launched : null };
    Object.defineProperty(navigator, "canShare", { value: () => false });
    window.writes = [];
    window.addEventListener("scribe:save", event => {
      event.preventDefault();
      window.writes.push({ name: event.detail.name, bytes: Array.from(event.detail.bytes) });
    });
  }, launched);
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
}

async function savedAs(page, button, name) {
  await page.locator(button).click();
  await expect.poll(() => page.evaluate(name => window.writes.some(write => write.name === name), name)).toBe(true);
  return Uint8Array.from(await page.evaluate(name => window.writes.find(write => write.name === name).bytes, name));
}

test("shares a design bundle and scrubs a foreign card on reopen", async ({ page }) => {
  await setup(page);
  await page.locator("#file").setInputFiles(file("field.sbrd", source));
  await expect(page.locator("#name")).toHaveText("field.sbrd");
  const exported = await savedAs(page, "#share-bundle", "field.scribe-bundle");
  const { card, thumb, meta } = await readCardBundle(exported);
  expect(meta.shared_by).toBe("K2XYZ");
  expect(decode(card).msg?.from).toBeUndefined();
  expect(ops(card).some(op => op[0] === "VCARD")).toBe(false);
  expect(ops(card)).toContainEqual(["TEXT", [20, 40], "Field card"]);
  expect(Buffer.from(thumb).readUInt32BE(16)).toBe(320);

  // An independently created bundle may still contain a populated card.
  const foreign = writeCardBundle({ card: source, meta: { shared_by: "K2XYZ" }, thumb });
  await page.locator("#file").setInputFiles(file("foreign.scribe-bundle", foreign));
  await expect(page.locator("#name")).toHaveText("foreign.scribe-bundle");
  await expect(page.locator("#shared-by")).toHaveText("Shared by K2XYZ");
  await expect(page.locator("#shared-by")).toBeVisible();
  const saved = await savedAs(page, "#save", "foreign.sbrd");
  expect(decode(saved).msg).toBeUndefined();
  expect(ops(saved).some(op => op[0] === "VCARD")).toBe(false);
  expect(ops(saved)).toContainEqual(["TEXT", [20, 40], "Field card"]);

  await page.locator("#file").setInputFiles(file("regular.sbrd", source));
  await expect(page.locator("#name")).toHaveText("regular.sbrd");
  await expect(page.locator("#shared-by")).toBeHidden();
});

test("shares a saved starter template with station slots cleared", async ({ page }) => {
  const { templates } = JSON.parse(core.starter_palette());
  const template = templates.find(layout => layout.slots.includes("call"));
  const starter = core.starter_card(JSON.stringify({
    template: template.id, theme: template.default_theme, by_ref: true,
    slots: { call: "W1AW" },
  }));
  await setup(page);
  await page.locator("#file").setInputFiles(file("template.sbrd", starter));
  await expect(page.locator("#name")).toHaveText("template.sbrd");
  const exported = await savedAs(page, "#share-bundle", "template.scribe-bundle");
  const { card } = await readCardBundle(exported);
  const chunk = decode(card).chunks.find(chunk => chunk.ext_id === 67);
  const spec = JSON.parse(core.starter_read(chunk.data.$hex));
  expect(spec.template).toBe(template.id);
  expect(spec.slots.call || "").toBe("");
});

test("dispatches a ZIP passed in by the desktop host", async ({ page }) => {
  const thumb = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRysAAAAASUVORK5CYII=", "base64");
  const bundle = writeCardBundle({ card: source, meta: { shared_by: "K2XYZ" }, thumb });
  await setup(page, Buffer.from(bundle).toString("base64"));
  await expect(page.locator("#name")).toHaveText("opened.scribe-bundle");
  await expect(page.locator("#shared-by")).toHaveText("Shared by K2XYZ");
  const saved = await savedAs(page, "#save", "opened.sbrd");
  expect(decode(saved).msg?.from).toBeUndefined();
});
