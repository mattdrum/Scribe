import { chromium, expect, test } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { resolve } from "node:path";

const repo = fileURLToPath(new URL("../../", import.meta.url));
// Move the committed 2 kHz I/Q fixture into a mono receiver's 8 kHz audio passband.
function receiverAudio(fixture, carrier, sideband) {
  const wav = readFileSync(resolve(repo, "quill/modem/fixtures", fixture, "samples.wav"));
  const start = wav.indexOf("data") + 8;
  const frames = (wav.length - start) / 4;
  return Int16Array.from({ length: frames * 4 }, (_, t) => {
    const offset = start + Math.floor(t / 4) * 4;
    const next = Math.min(offset + 4, wav.length - 4);
    const blend = (ch) =>
      wav.readInt16LE(offset + ch) * (1 - (t % 4) / 4) + (wav.readInt16LE(next + ch) * (t % 4)) / 4;
    const phase = (2 * Math.PI * carrier * t) / 8000;
    return Math.round(
      0.65 * (blend(0) * Math.cos(phase) - (sideband === "USB" ? 1 : -1) * blend(2) * Math.sin(phase)),
    );
  });
}

test("listening on an SDR input decodes HF through the app and releases the device on source change", async ({
  page,
}) => {
  const audio = new Int16Array(26 * 8000);
  audio.set(receiverAudio("m1-seed8101", 1500, "USB"));
  let offset = 0,
    listening = false;
  const commands = [];
  await page.exposeFunction("nativeInvoke", (name, args) => {
    const op = name.split("|").pop();
    if (op === "devices") return { inputs: ["SDR loopback"], outputs: [] };
    if (op === "desktop_workspace") return false;
    if (op === "poll") {
      const samples = Array.from(audio.subarray(offset, offset + 12000));
      offset += samples.length;
      return { listening, audio_input: samples, events: [] };
    }
    commands.push({ op, args });
    if (op === "start_listen") listening = true;
    if (op === "stop_listen") listening = false;
  });
  await page.addInitScript(() => {
    window.__TAURI_INTERNALS__ = { invoke: (name, args) => window.nativeInvoke(name, args) };
  });
  await page.goto("http://127.0.0.1:4187/#listen");
  const dock = page.getByRole("region", { name: "Receiver connection" });
  await dock.getByLabel("Listen via").selectOption("hf");
  await dock.getByLabel("Audio input").selectOption("SDR loopback");
  await dock.getByRole("button", { name: "Listen to HF audio" }).click();
  await expect(dock.getByLabel("Decoded HF traffic")).toContainText("Verified object · 11 bytes", {
    timeout: 35000,
  });
  expect(commands.find((c) => c.op === "start_listen").args).toMatchObject({
    inputDevice: "SDR loopback",
    cw: false,
    rawAudio: true,
    callsign: "",
  });
  await dock.getByLabel("Listen via").selectOption("quill");
  await expect.poll(() => listening).toBe(false);
  await expect(dock.getByRole("button", { name: "Connect to QUILL" })).toBeDisabled();
  expect(commands.filter((c) => /transmit|level_test/.test(c.op))).toEqual([]);
});

test("the browser decodes mono receiver audio through getUserMedia and its audio worklet", async ({}, info) => {
  test.setTimeout(90000);
  const samples = receiverAudio("m1-seed8101", 1500, "USB");
  // Chromium's microphone fixture accepts a real PCM WAV. Silence after the
  // burst fills the complete acquisition window before the device loops.
  const frames = 32 * 8000, wav = Buffer.alloc(44 + 2 * frames);
  wav.write("RIFF"); wav.writeUInt32LE(wav.length - 8, 4); wav.write("WAVEfmt ", 8);
  wav.writeUInt32LE(16,16); wav.writeUInt16LE(1,20); wav.writeUInt16LE(1,22);
  wav.writeUInt32LE(8000,24); wav.writeUInt32LE(16000,28); wav.writeUInt16LE(2,32);
  wav.writeUInt16LE(16,34); wav.write("data",36); wav.writeUInt32LE(frames*2,40);
  samples.forEach((v,i) => wav.writeInt16LE(v,44+i*2));
  const path = info.outputPath("receiver.wav");
  writeFileSync(path,wav);
  const launch = info.project.use.launchOptions || {};
  const browser = await chromium.launch({...launch, args:[...(launch.args || []),
    "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--use-file-for-fake-audio-capture="+path]});
  try {
    const page = await browser.newPage();
    await page.addInitScript(() => {
      const capture = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
      navigator.mediaDevices.getUserMedia = async constraints => {
        window.requestedAudio = constraints.audio;
        return window.testStream = await capture(constraints);
      };
    });
    await page.goto("http://127.0.0.1:4187/#listen");
    const dock = page.getByRole("region",{name:"Receiver connection"});
    await dock.getByLabel("Listen via").selectOption("hf");
    await dock.getByRole("button",{name:"Listen to HF audio"}).click();
    await expect(dock.getByLabel("Decoded HF traffic")).toContainText("Verified object · 11 bytes",{timeout:70000});
    expect(await page.evaluate(() => window.requestedAudio)).toMatchObject({channelCount:1,echoCancellation:false,autoGainControl:false});
    await dock.getByRole("button",{name:"Stop HF listening"}).click();
    expect(await page.evaluate(() => window.testStream.getAudioTracks()[0].readyState)).toBe("ended");
  } finally { await browser.close(); }
});

test("a missing shared decoder keeps direct HF unavailable and QUILL disconnected", async ({ page }) => {
  await page.route("**/quill-hf/runtime/status.json", (route) => route.fulfill({ status: 404, body: "" }));
  await page.goto("http://127.0.0.1:4187/#listen");
  const dock = page.getByRole("region", { name: "Receiver connection" });
  await dock.getByLabel("Listen via").selectOption("hf");
  await expect(dock.locator(".hf-status")).toContainText("Direct HF is unavailable here");
  await expect(dock.getByRole("button", { name: "Listen to HF audio" })).toBeDisabled();
  await dock.getByLabel("Listen via").selectOption("quill");
  await expect(dock.getByRole("button", { name: "Connect to QUILL" })).toBeDisabled();
});
