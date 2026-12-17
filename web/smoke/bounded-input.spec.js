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
