import { test, expect } from "@playwright/test";

const packaged = "http://127.0.0.1:4187/";
test.use({ serviceWorkers: "block" });

for (const count of [2, 1024, 1025]) {
  test(`packaged gallery admits at most 1024 rows before creating categories and cards (${count})`, async ({ page }) => {
    const rows = Array.from({ length: count }, (_, i) => ({
      id: "sample" + i, name: "Sample " + i, category: "Fictional", bytes: 1,
    }));
    await page.route("**/examples/catalog.json*", route => route.fulfill({ json: rows }));
    await page.goto(packaged);
    const category = page.locator('#ex-filter option[value="Fictional"]');
    if (count > 1024) await expect(page.locator("#app-error")).toContainText("Invalid example catalog");
    await expect(category).toHaveCount(count > 1024 ? 0 : 1);
    await expect(page.locator("#ex-grid .card")).toHaveCount(count > 1024 ? 0 : count);
  });
}

test("closing or reopening the camera releases late streams without clearing a new one", async ({ page }) => {
  await page.addInitScript(() => {
    window.requests = [];
    window.stopped = [];
    navigator.mediaDevices.getUserMedia = () => new Promise(resolve => {
      const index = requests.length;
      const stream = new MediaStream();
      stream.getTracks = () => [{ stop() { stopped.push(index); } }];
      requests.push({ stream, allow: () => resolve(stream) });
    });
  });
  await page.goto(packaged);
  const scan = page.locator("#scan"), close = page.locator("#camclose");
  await expect(scan).toBeEnabled();
  await scan.evaluate(el => el.click());
  await close.click();
  await page.evaluate(() => requests[0].allow());
  await expect.poll(() => page.evaluate(() => stopped)).toEqual([0]);
  await scan.evaluate(el => el.click());
  await scan.evaluate(el => el.click());
  await page.evaluate(() => requests[2].allow());
  await page.evaluate(() => requests[1].allow());
  await expect.poll(() => page.evaluate(() => stopped)).toEqual([0, 1]);
  expect(await page.locator("#video").evaluate(el => el.srcObject === requests[2].stream)).toBe(true);
  await close.click();
  await expect.poll(() => page.evaluate(() => stopped)).toEqual([0, 1, 2]);
  expect(await page.locator("#video").evaluate(el => el.srcObject === null)).toBe(true);
});

test("FM stalls at four in-flight blocks and resumes only when the worker returns a buffer", async ({ page }) => {
  await page.addInitScript(() => {
    window.blocks = [];
    const Worker = window.Worker;
    window.Worker = class extends Worker {
      constructor(url, options) {
        super(url, options);
        if (new URL(url).pathname.endsWith("/rx-worker.js")) window.modem = this;
      }
      postMessage(data, ...args) {
        if (this === window.modem && data === "start") {
          window.startModem = () => super.postMessage(data);
          return;
        }
        if (this === window.modem && data instanceof Int16Array) {
          blocks.push(data);
          return;
        }
        super.postMessage(data, ...args);
      }
      consumeOne() {
        const data = blocks.shift();
        super.postMessage(data, [data.buffer]);
      }
      terminate() { this.stopped = true; super.terminate(); }
    };
    navigator.mediaDevices.getUserMedia = async () => new AudioContext().createMediaStreamDestination().stream;
  });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#listen").click();
  await page.waitForFunction(() => !!window.startModem);
  await expect(page.locator("#rx-status")).toContainText("Starting microphone");
  await page.evaluate(() => window.startModem());
  await expect(page.locator("#rx-status")).toContainText("Listening on the microphone");
  await page.waitForFunction(() => blocks.length >= 4);
  const lengths = () => page.evaluate(() => blocks.map(b => b.length));
  // 720 ms spans four more 180 ms blocks at 8 kHz.
  await page.waitForTimeout(720);
  expect(await lengths()).toEqual([1440, 1440, 1440, 1440]);
  await page.evaluate(() => modem.consumeOne());
  await page.waitForFunction(() => blocks.length === 4);
  await page.locator("#listen").click();
  expect(await page.evaluate(() => modem.stopped)).toBe(true);
  await page.waitForTimeout(400);
  expect(await lengths()).toEqual([1440, 1440, 1440, 1440]);
});

test("FM releases the microphone on startup and audio stalls, then accepts a new session", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.clock.install({ time: new Date("2026-01-01T12:00:00Z") });
  await page.clock.pauseAt(new Date("2026-01-01T12:00:01Z"));
  // Control permission, worker readiness and the return of each PCM credit.
  // The worklet and its actual 8 kHz stream are covered by the preceding test.
  await page.evaluate(() => {
    window.sessions = [];
    const fetch = window.fetch;
    window.fetch = (url, options) => {
      if (url.pathname?.endsWith("/bulletin_bg.wasm") && sessions.length === 1) {
        const s = sessions[0];
        s.download = options.signal;
        return new Promise((_, reject) => s.download.onabort = () => reject(s.download.reason));
      }
      return fetch(url, options);
    };
    window.AudioContext = class {
      constructor() {
        sessions.push(this);
        this.audioWorklet = { addModule: async () => {} };
        this.track = { stop: () => { this.stopped = true; } };
      }
      async resume() {}
      async close() { this.closed = true; }
      createMediaStreamSource() { return { connect: n => n, disconnect() {} }; }
    };
    navigator.mediaDevices.getUserMedia = () => new Promise(resolve => {
      const s = sessions.at(-1);
      s.allow = () => resolve({ getTracks: () => [s.track], getAudioTracks: () => [s.track] });
    });
    window.Worker = class {
      constructor() { sessions.at(-1).worker = this; }
      postMessage(data) { if (data instanceof Int16Array) this.block = data; }
      terminate() { this.terminated = true; }
    };
    window.AudioWorkletNode = class {
      constructor() {
        sessions.at(-1).node = this;
        this.port = { postMessage() {}, close: () => { this.closed = true; } };
      }
      connect() {}
      disconnect() { this.disconnected = true; }
    };
  });
  const listen = page.locator("#listen"), status = page.locator("#rx-status");
  const start = async () => {
    await listen.click();
    await expect.poll(() => page.evaluate(() => !!sessions.at(-1)?.allow)).toBe(true);
  };
  const allow = async () => {
    await page.evaluate(() => sessions.at(-1).allow());
    await expect.poll(() => page.evaluate(() => !!sessions.at(-1).worker)).toBe(true);
  };
  const ready = () => page.evaluate(() => sessions.at(-1).worker.onmessage({ data: "ready" }));
  const stopped = () => page.evaluate(() => {
    const s = sessions.at(-1);
    return s.closed && s.stopped && s.worker.terminated && (!s.node || s.node.closed && s.node.disconnected);
  });

  await start();
  await page.clock.fastForward(60000); // No deadline on the permission prompt.
  await page.evaluate(() => sessions[0].allow());
  await expect.poll(() => page.evaluate(() => !!sessions[0].download)).toBe(true);
  await page.clock.fastForward(30000);
  expect(await page.evaluate(() => sessions[0].stopped && sessions[0].download.aborted)).toBe(true);

  await start();
  await allow();
  await page.clock.fastForward(29999);
  await expect(listen).toHaveAttribute("aria-pressed", "true");
  await page.clock.fastForward(1);
  await expect(status).toContainText("startup timed out");
  expect(await stopped()).toBe(true);

  await start();
  await allow();
  await ready();
  await page.evaluate(() => sessions[1].worker.onmessage({ data: "ready" }));
  expect(await page.evaluate(() => !!sessions[1].node)).toBe(false);
  await page.clock.fastForward(14000);
  await page.evaluate(() => {
    const { node, worker } = sessions.at(-1);
    node.port.onmessage({ data: new Int16Array(1440) });
    worker.onmessage({ data: worker.block });
  });
  await page.clock.fastForward(14999); // One returned block renewed the deadline.
  await expect(listen).toHaveAttribute("aria-pressed", "true");
  await page.evaluate(() => sessions.at(-1).node.port.onmessage({ data: new Int16Array(1440) }));
  await page.clock.fastForward(1); // Sending a block alone cannot renew it.
  await expect(status).toContainText("audio stalled");
  expect(await stopped()).toBe(true);

  await start();
  await allow();
  await ready();
  await page.evaluate(() => sessions.at(-1).node.onprocessorerror());
  expect(await stopped()).toBe(true);
  await expect(status).toContainText("audio failed");
  await page.clock.fastForward(31000);
  await expect(status).toContainText("audio failed");

  await start();
  await allow();
  await ready();
  await page.evaluate(() => {
    const { node } = sessions.at(-1);
    node.port.onmessage({ data: new Int16Array(1441).subarray(0, 1440) });
  });
  expect(await stopped()).toBe(true);
  expect(await page.evaluate(() => !!sessions.at(-1).worker.block)).toBe(false);
});
