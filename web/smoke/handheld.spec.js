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
  await page.evaluate((base64) => {
    // Feed the recording once on the receiver's clock. Separate Web Audio
    // devices drift under load and can drop part of a short recording.
    let context;
    const DeviceContext = window.AudioContext;
    window.AudioContext = class extends DeviceContext {
      constructor(...args) { super(...args); context = this; }
    };
    navigator.mediaDevices.getUserMedia = async () => {
      const output = context.createMediaStreamDestination();
      const signal = context.createBufferSource();
      signal.buffer = await context.decodeAudioData(
        Uint8Array.from(atob(base64), (c) => c.charCodeAt(0)).buffer,
      );
      signal.connect(output);
      window.transmitFixture = () => signal.start(context.currentTime + 0.25);
      window.rxTrack = output.stream.getAudioTracks()[0];
      return output.stream;
    };
  }, recording);
  await page.locator("#listen").click();
  await expect(page.locator("#rx-status")).toContainText(
    "Listening on the microphone",
  );
  const details = page.locator(".listen-details");
  await expect(details).not.toHaveAttribute("open", "");
  const bar = page.locator(".listen-progress");
  await expect(bar).toHaveAttribute("role", "progressbar");
  await expect(bar).toHaveAttribute("data-state", "listening");
  await details.locator("summary").click();
  const activity = page.locator(".listen-activity-log li");
  await expect(activity.first()).toContainText("Listening on the microphone");
  await page.evaluate(() => window.transmitFixture());
  await expect(page.locator("#rx-status")).toContainText(
    /Received a bulletin from TEST|Card received from TEST/,
    { timeout: 15000 },
  );
  await expect(activity.filter({ hasText: "Synced to a frame from TEST" }).first()).toBeVisible();
  await expect(activity.filter({ hasText: "Card received from TEST" }).first()).toBeVisible();
  await expect(bar).toHaveAttribute("data-state", "complete");
  await expect(bar).toHaveAttribute("aria-valuenow", (await bar.getAttribute("aria-valuemax")) || "");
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
  await page.locator("#radio-call").fill("K2XYZ/P");
  const download = page.waitForEvent("download");
  await page.locator("#export").click();
  const expected = readFileSync(await (await download).path());
  await page.evaluate(() => {
    const start = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function(...args) {
      if (this.buffer?.sampleRate === 8000) window.bulletinSamples = Array.from(this.buffer.getChannelData(0));
      return start.apply(this, args);
    };
  });
  await page.locator("#radio-send").click();
  await page.getByRole("region", {name:"Review before sending"}).getByRole("button", {name:"Confirm playback"}).click();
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
  await rx.getByRole("link", {name: "Radio", exact: true}).click();
  await rx.locator("#listen").click();
  await expect(rx.locator("#rx-status")).toContainText(/^Listening (on|for SCRIBE)/);
  await rx.evaluate(() => window.testTransmission());
  await expect(rx.locator("#rx-status")).toContainText(/Received a bulletin from K2XYZ\/P|Card received from K2XYZ\/P/, {timeout: 30000});
  await rx.locator("#rx-open").click();
  await expect(rx.locator("#viewport svg")).toBeVisible();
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
  await page.getByRole("link", {name: "Radio", exact: true}).click();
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

test("Android .sbrd export hands the exact file to the document provider and preserves it after cancellation", async ({browser}) => {
  const phone = await browser.newPage({serviceWorkers:"block", userAgent:"Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36"});
  const writes = [];
  await phone.exposeFunction("androidCommand",(name,args) => {
    if (name === "desktop_workspace") return false;
    if (name === "save_android_document") { writes.push(args); return writes.length > 1; }
    return null;
  });
  await phone.addInitScript(() => { window.__TAURI_INTERNALS__ = {invoke:(...args) => window.androidCommand(...args)}; });
  try {
    await phone.goto("http://127.0.0.1:4187/?example=chart_bars");
    const save = phone.getByRole("button",{name:"Save .sbrd",exact:true});
    await save.click();
    await expect(phone.locator("#file-save-result")).toHaveText("Save cancelled.");
    await save.click();
    await expect(phone.locator("#file-save-result")).toHaveText("Saved chart_bars.sbrd");
    const fixture = await phone.request.get("http://127.0.0.1:4187/examples/chart_bars/chart_bars.sbrd");
    expect(writes[1]).toEqual(writes[0]);
    expect(Buffer.from(writes[1].bytes,"base64")).toEqual(await fixture.body());
    // Reopening a saved receipt takes priority over the startup example even
    // when the packaged engine is still loading.
    let releaseCore;
    const holdCore = new Promise(resolve => { releaseCore = resolve; });
    await phone.route("**/scribe_core.wasm", async route => {
      await holdCore;
      await route.continue();
    });
    await phone.reload();
    await phone.locator("#file").setInputFiles({name:writes[1].name,mimeType:"application/vnd.scribe",buffer:Buffer.from(writes[1].bytes,"base64")});
    releaseCore();
    await expect(phone.locator("#document-title")).toHaveText("chart_bars.sbrd");
    await expect(phone.locator("#viewport svg")).toBeVisible();
  } finally { await phone.close(); }
});
