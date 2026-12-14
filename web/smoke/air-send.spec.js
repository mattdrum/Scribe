import { test, expect } from "@playwright/test";
import * as core from "../dist/pkg/scribe_preview.js";
import { decode, signed } from "./shared-editor-fixtures.js";
import { newDrawingDoc } from "../../app/web/editor-model.mjs";

test.use({ serviceWorkers: "block" });
const doc = newDrawingDoc();
doc.msg = {subject: "Library subject"};
doc.caps |= 32;
doc.chunks[0].ops.push(["STROKE", 1], ["MOVE", [1, 1]], ["LINE", [4, 4]]);
doc.chunks.push({type: "r", ops: [["META", [[7, "library"]]], ["VCARD", [[17, "local"]]]]});
doc.chunks.push({type: "x", ext_id: 99, data: {$hex: "adef"}});
const input = Buffer.from(core.encode(JSON.stringify(doc)));
function expected(call) {
  const model = decode(input);
  if (call) model.msg = {from: call};
  else delete model.msg;
  model.chunks.splice(1, 1);
  return Buffer.from(core.encode_for_air(JSON.stringify(model)));
}
async function open(page, bytes, name, workspace = false) {
  await page.locator("#file").setInputFiles({name, buffer: bytes, mimeType: "application/vnd.scribe"});
  await expect(page.locator(workspace ? "#document-title" : "#name")).toContainText(name);
}
async function choose(page, method) {
  await page.locator("#send-as").click();
  await page.locator(`#send-menu [data-send="${method}"]`).click();
}
async function intercept(page) {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({send: "file"}));
    window.savedBytes = [];
    window.shares = [];
    addEventListener("scribe:save", event => {
      event.preventDefault();
      window.savedBytes.push([...event.detail.bytes]);
    });
    Object.defineProperties(navigator, {
      canShare: {value: () => !window.downloadOnly},
      share: {value: async ({files}) => {
        window.shares.push([...new Uint8Array(await files[0].arrayBuffer())]);
        if (window.cancelShare) throw new DOMException("", "AbortError");
      }},
    });
    const post = Worker.prototype.postMessage;
    Worker.prototype.postMessage = function(packet, ...rest) {
      if (packet?.frames) { window.audioFrames = packet.frames; return; }
      return post.call(this, packet, ...rest);
    };
  });
}

test("File, direct Share, Export, QR, review and FM frames use the current snapshot", async ({page}) => {
  await intercept(page);
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await open(page, input, "air.sbrd");
  await page.locator("#send-card").click();
  await expect.poll(() => page.evaluate(() => window.shares[0])).toEqual([...expected()]);
  await page.evaluate(() => localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ", send: "file" })));
  await page.locator("#radio-call").evaluate(el => { el.value = "K2XYZ"; el.dispatchEvent(new Event("input")); });
  const bytes = expected("K2XYZ");
  await expect(page.locator("#bytes")).toContainText(bytes.length + " bytes");
  await page.locator("#share").click();
  await expect.poll(() => page.evaluate(() => window.shares[1])).toEqual([...bytes]);
  await page.evaluate(() => { window.cancelShare = true; });
  await page.locator("#share").click();
  await expect.poll(() => page.evaluate(() => window.shares.length)).toBe(3);
  expect(await page.evaluate(() => window.savedBytes)).toEqual([]);
  await page.evaluate(() => { window.downloadOnly = true; });
  await choose(page, "file");
  await page.locator("#export").click();
  expect(await page.evaluate(() => window.savedBytes)).toEqual([[...bytes], [...bytes]]);
  await choose(page, "qr");
  const decoded = await page.locator("#card-qr").evaluate(canvas => {
    const {data, width, height} = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height);
    return window.jsQR(data, width, height).binaryData;
  });
  expect(decoded).toEqual([...bytes]);
  await page.locator("#qr-dialog button").click();
  await page.locator("#radio-send").evaluate(button => button.click());
  await expect(page.locator("#review-info")).toContainText(bytes.length + " bytes");
  await page.locator("#review-confirm").click();
  await expect.poll(() => page.evaluate(() => !!window.audioFrames)).toBe(true);
  const frames = await page.evaluate(() => window.audioFrames);
  const payload = frames.flatMap((frame, i) => frame.slice(5, i === frames.length - 1 ? 5 + frame[4] : undefined));
  expect(payload[0]).toBe(0); // Callsign suffix length in the FM envelope.
  expect(payload.slice(1)).toEqual([...bytes.subarray(8)]);
  expect(decode(bytes).chunks.at(-1).data.$hex).toBe("adef");
});

test("signed export keeps the received file even when the station supplies a different From", async ({page}) => {
  await intercept(page);
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await open(page, signed, "signed.sbrd");
  await page.locator("#radio-call").evaluate(el => { el.value = "W1AW"; el.dispatchEvent(new Event("input")); });
  await page.locator("#export").click();
  expect(await page.evaluate(() => window.savedBytes[0])).toEqual([...signed]);
});

for (const host of ["Desktop", "Android"]) {
  test.describe(host, () => {
    if (host === "Android") test.use({userAgent: "Mozilla/5.0 (Linux; Android 14)"});
    test("native FM and document sharing use the reviewed bytes", async ({page}) => {
      await intercept(page);
      await page.addInitScript(() => {
        window.__TAURI_INTERNALS__ = {invoke: async (command, args) => {
          if (command === "plugin:scribefm|transmit") window.transmitted = args.documentB64;
          if (command === "save_android_document") window.saved = args.bytes;
          return null;
        }};
      });
      await page.goto("http://127.0.0.1:4187/?example=chart_bars");
      await expect(page.locator("#viewport svg")).toBeVisible();
      await open(page, input, "air.sbrd", true);
      await page.locator("#share").click();
      await expect.poll(() => page.evaluate(() => window.shares[0])).toEqual([...expected()]);
      if (host === "Android") {
        await page.evaluate(() => { window.downloadOnly = true; });
        await page.locator("#share").click();
        await expect.poll(() => page.evaluate(() => window.saved)).toBe(expected().toString("base64"));
      }
      await page.evaluate(() => { location.hash = "#send"; });
      await page.locator("#fm-call").fill("K2XYZ");
      await page.locator("#fm-send").click();
      await expect(page.locator("#review-info")).toContainText(expected("K2XYZ").length + " bytes");
      // A change while the review is open must invalidate that approval.
      await page.locator("#fm-call").evaluate(el => { el.value = "W1AW"; el.dispatchEvent(new Event("input")); });
      await page.locator("#review-confirm").click();
      expect(await page.evaluate(() => window.transmitted)).toBeUndefined();
      await page.locator("#fm-send").click();
      await page.locator("#review-confirm").click();
      await expect.poll(() => page.evaluate(() => window.transmitted)).toBe(expected("W1AW").toString("base64"));
    });
  });
}
