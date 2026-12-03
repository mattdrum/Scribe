import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

test("Listen decodes a native FM bulletin from a microphone stream and stops its track", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  const recording = readFileSync(new URL("./fixtures/bulletin.wav", import.meta.url)).toString(
    "base64",
  );
  await page.evaluate(async (base64) => {
    const context = new AudioContext();
    const output = context.createMediaStreamDestination();
    const signal = context.createBufferSource();
    signal.buffer = await context.decodeAudioData(
      Uint8Array.from(atob(base64), (c) => c.charCodeAt(0)).buffer,
    );
    signal.connect(output);
    navigator.mediaDevices.getUserMedia = async () => output.stream;
    window.transmitFixture = async () => {
      await context.resume();
      signal.start();
    };
    window.rxTrack = output.stream.getAudioTracks()[0];
  }, recording);
  await page.locator("#listen").click();
  await expect(page.locator("#rx-status")).toContainText(
    "Listening for SCRIBE",
  );
  await page.evaluate(() => window.transmitFixture());
  await expect(page.locator("#rx-status")).toContainText(
    "Received a bulletin from TEST",
    { timeout: 15000 },
  );
  await expect(page.locator("#name")).toHaveText("QSL card");
  await page.locator("#rx-open").click();
  await expect(page.locator("#tree")).toContainText("73");
  await expect(page.locator("#bytes")).toHaveText("28 bytes");
  await page.locator("#listen").click();
  expect(await page.evaluate(() => window.rxTrack.readyState)).toBe("ended");
});

test("the web transmitter sends the current file to the receiver app microphone", async ({page, context}) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  const fields = readFileSync(new URL("../../app/web/examples/qsl_fields/qsl_fields.sbrd", import.meta.url));
  await page.locator("#file").setInputFiles({name: "qsl_fields.sbrd", mimeType: "application/octet-stream", buffer: fields});
  await expect(page.locator("#bytes")).toHaveText("51 bytes");
  await expect(page.locator("#picture svg")).toHaveAttribute("viewBox", "0 0 640 400");
  const download = page.waitForEvent("download");
  await page.locator("#save").click();
  const expected = readFileSync(await (await download).path());
  expect(expected).toEqual(fields);
  await page.evaluate(() => {
    const start = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function(...args) {
      if (this.buffer?.sampleRate === 8000) window.bulletinSamples = Array.from(this.buffer.getChannelData(0));
      return start.apply(this, args);
    };
  });
  await page.locator("#radio-call").fill("TEST/P");
  await page.locator("#radio-send").click();
  await expect(page.locator("#rx-status")).toContainText("Playing bulletin");
  const samples = await page.evaluate(() => window.bulletinSamples);
  await page.locator("#radio-send").click(); // The waveform has been captured.
  const rx = await context.newPage();
  await rx.goto("http://127.0.0.1:4187/");
  await expect(rx.locator("#ex-grid button").first()).toBeAttached();
  await rx.evaluate(pcm => {
    // Use the receiving audio device's clock for both sides of the virtual
    // microphone, just as one capture device supplies a continuous stream.
    let ctx;
    const DeviceContext = window.AudioContext;
    window.AudioContext = class extends DeviceContext {
      constructor(...args) { super(...args); ctx = this; }
    };
    navigator.mediaDevices.getUserMedia = async () => {
      const output = ctx.createMediaStreamDestination();
      const src = ctx.createBufferSource();
      // Repeat the captured waveform like a bench playback loop. A busy host
      // can miss blocks on a real-time stream during first-time PWA install.
      const pad = 4000;
      src.buffer = ctx.createBuffer(1, pcm.length + 2 * pad, 8000);
      src.buffer.copyToChannel(Float32Array.from(pcm), 0, pad);
      src.connect(output);
      src.loop = true;
      window.testTransmission = () => src.start();
      return output.stream;
    };
  }, samples);
  await rx.locator("#listen").click();
  await expect(rx.locator("#rx-status")).toContainText("Listening for SCRIBE");
  await rx.evaluate(() => window.testTransmission());
  await expect(rx.locator("#rx-status")).toContainText("Received a bulletin from TEST/P", {timeout: 30000});
  await rx.locator("#rx-open").click();
  await expect(rx.locator("#viewport svg")).toBeVisible();
  await expect(rx.locator("#viewport svg")).toHaveAttribute("viewBox", "0 0 640 400");
  await expect(rx.locator("#notices")).not.toContainText("template 7");
  const saved = rx.waitForEvent("download");
  await rx.locator("#save").click();
  expect(readFileSync(await (await saved).path())).toEqual(expected);
});

test("the installed receiver keeps the open drawing and restores the saved file header", async ({page}) => {
  const card = readFileSync(new URL("../../app/web/examples/audio_jingle/audio_jingle.sbrd", import.meta.url));
  expect(card.subarray(1, 5).toString()).toBe("SCRB");
  await page.addInitScript(payload => {
    let delivered = false;
    window.__TAURI_INTERNALS__ = {invoke: async command => {
      if (command.endsWith("|start_listen")) return "Listening.";
      if (!command.endsWith("|poll")) return null;
      const events = delivered ? [] : [{kind:"bulletin", call:"TEST/P", msgId:1, frames:"1/1", b64:payload}];
      delivered = true;
      return {listening:true, events};
    }};
  }, card.subarray(8).toString("base64"));
  await page.goto("http://127.0.0.1:4187/");
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await page.locator("#fm-call").fill("TEST");
  await page.locator("#fm-listen").click();
  const open = page.getByRole("button", {name:"Open received bulletin"});
  await expect(open).toBeVisible();
  await expect(page.locator("#viewport svg")).toHaveCount(0);
  await open.click();
  await expect(page.locator("#viewport svg")).toBeVisible();
  const saved = page.waitForEvent("download");
  await page.locator("#save").click();
  expect(readFileSync(await (await saved).path())).toEqual(card);
});
