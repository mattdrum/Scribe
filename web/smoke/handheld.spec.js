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
  const download = page.waitForEvent("download");
  await page.locator("#save").click();
  const expected = readFileSync(await (await download).path());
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
  const rx = await context.newPage();
  await rx.goto("http://127.0.0.1:4187/");
  await expect(rx.locator("#ex-grid button").first()).toBeAttached();
  await rx.evaluate(pcm => {
    const ctx = new AudioContext();
    const output = ctx.createMediaStreamDestination();
    const src = ctx.createBufferSource();
    src.buffer = ctx.createBuffer(1, pcm.length, 8000);
    src.buffer.copyToChannel(Float32Array.from(pcm), 0);
    src.connect(output);
    navigator.mediaDevices.getUserMedia = async () => output.stream;
    window.testTransmission = async () => { await ctx.resume(); src.start(); };
  }, samples);
  await rx.locator("#listen").click();
  await expect(rx.locator("#rx-status")).toContainText("Listening for SCRIBE");
  await rx.evaluate(() => window.testTransmission());
  await expect(rx.locator("#rx-status")).toContainText("Received a bulletin from TEST/P", {timeout: 25000});
  await rx.locator("#rx-open").click();
  await expect(rx.locator("#viewport svg")).toBeVisible();
  const saved = rx.waitForEvent("download");
  await rx.locator("#save").click();
  expect(readFileSync(await (await saved).path())).toEqual(expected);
});
