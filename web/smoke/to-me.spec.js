import {test, expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import {encode, initSync} from "../dist/pkg/scribe_preview.js";
import {initSync as initRadio, transmit_frames} from "../dist/radio/bulletin.js";
import {newDrawingDoc} from "../../app/web/editor-model.mjs";

initSync({module: readFileSync(new URL("../dist/pkg/scribe_preview_bg.wasm", import.meta.url))});
initRadio({module: readFileSync(new URL("../dist/radio/bulletin_bg.wasm", import.meta.url))});
test.use({serviceWorkers: "block"});

function card(subject, to, from) {
  const doc = newDrawingDoc();
  doc.caps |= 32;
  doc.msg = {subject, to, from};
  return Buffer.from(encode(JSON.stringify(doc)));
}

test.beforeEach(async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({call: "K2XYZ", grid: "FN31pr"}));
  });
});

test("FM marks and alerts at receipt, and To me preserves the history order", async ({page}) => {
  // Supply decoded modem frames at the worker boundary. Both bulletin assemblers run normally.
  await page.addInitScript(() => {
    const Worker = window.Worker;
    window.Worker = class extends Worker {
      constructor(url, options) {
        super(url, options);
        if (new URL(url).pathname.endsWith("/rx-worker.js")) window.fmWorker = this;
      }
      postMessage(message, ...args) {
        if (this === window.fmWorker && message === "start") return;
        super.postMessage(message, ...args);
      }
    };
    navigator.mediaDevices.getUserMedia = async () => new AudioContext().createMediaStreamDestination().stream;
  });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#listen").click();
  await page.waitForFunction(() => window.fmWorker?.onmessage != null);

  const log = page.locator("#history-cards li:visible");
  const filter = page.locator("#history-to-me");
  let id = 0;
  async function receive(subject, to, from, transport = "W1AW") {
    const packet = JSON.parse(transmit_frames(card(subject, to, from), transport, ++id));
    await page.evaluate(({call, frames}) => {
      for (const frame of frames) window.fmWorker.dispatchEvent(new MessageEvent("message", {
        data: {call, mode: 16, payload: Uint8Array.from(frame)},
      }));
    }, packet);
  }

  await receive("First", [{everyone: true}, {call: "K2XYZ/P"}], "W1AW");
  await expect(page.locator("#status")).toHaveText("First · To you");
  await expect(page.locator("#rx-status")).toContainText("To you");
  await expect(page.locator('.listen-activity-log [data-kind="card"]').first()).toContainText("To you");
  await page.locator("#receive-history summary").click();
  await receive("General", [{everyone: true}, {cq: null}], "W1AW");
  await expect(page.locator("#rx-status")).not.toContainText("To you");
  await expect(log).toHaveText(["General", "First · To you"]);
  await filter.check();
  await receive("Same country", [{cq: "DX"}], "W1AW", "VE3/W1AW");
  await expect(log).toHaveText(["First · To you"]);
  await receive("Across the border", [{cq: "DX"}], undefined, "VE3/W1AW");
  await expect(page.locator("#status")).toHaveText("Across the border · To you");
  await expect(log).toHaveText(["Across the border · To you", "First · To you"]);
  await filter.uncheck();
  await expect(log).toHaveText(["Across the border · To you", "Same country", "General", "First · To you"]);
  const opening = page.waitForEvent("worker", {predicate: worker => new URL(worker.url()).pathname.endsWith("/file-preview-worker.mjs")});
  await page.locator("#rx-open").click();
  await opening;
  await expect(page.locator("#name")).toContainText("bulletin");
  await expect(page.locator("#history-cards li")).toHaveCount(4);
});

test("QUILL and file receipts keep their marks across filter changes", async ({page}) => {
  await page.route("**/examples/qsl_card/qsl_card.sbrd*", route => route.fulfill({
    body: card("Grid report", [{cq_grid: "FN31"}], "W1AW"),
  }));
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#try-quill").click();
  const monitor = page.locator(".quill-monitor");
  await expect(monitor.locator(".monitor-status")).toHaveText("Grid report · To you");
  const filter = monitor.getByRole("checkbox", {name: "To me"});
  await filter.check();
  await expect(monitor.locator(".event-list li")).toHaveCount(1);
  await expect(monitor.locator(".event-list li")).toContainText("To you");
  await expect(page.locator("#history-cards li")).toHaveText(["Grid report · To you"]);

  await page.evaluate(() => localStorage.setItem("scribe.station.v1", JSON.stringify({call: "W1AW"})));
  await filter.uncheck();
  await expect(monitor.locator(".event-list li").filter({hasText: "To you"})).toHaveCount(1);
  await page.locator("#file").setInputFiles({name: "direct.sbrd", mimeType: "application/octet-stream",
    buffer: card("Direct", [{call: "W1AW"}], "K2XYZ")});
  await expect(page.locator("#status")).toHaveText("Direct · To you");
  await expect(page.locator("#history-cards li")).toHaveText(["Direct · To you", "Grid report · To you"]);
});
