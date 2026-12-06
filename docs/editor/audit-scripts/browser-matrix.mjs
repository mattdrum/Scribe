import { createRequire } from "node:module";
import { readFile, writeFile } from "node:fs/promises";
import { createHash } from "node:crypto";
import { codecs } from "./codecs.mjs";
import { witnesses } from "./witnesses.mjs";
const requireWeb = createRequire(new URL("../../../web/package.json", import.meta.url));
const { chromium } = requireWeb("playwright");
const ports = { Pages: 4174, App: 4188, "App-78": 4189 };
const host = process.argv[2],
  out = process.argv[3];
if (!ports[host] || !out) throw Error("Usage: node browser-matrix.mjs Pages|App|App-78 output.json");
const isPages = host === "Pages";
const browser = await chromium.launch({
  executablePath: process.env.CHROME,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});
const page = await browser.newPage({
  viewport: { width: 1440, height: 900 },
  serviceWorkers: "block",
  acceptDownloads: true,
});
page.setDefaultTimeout(2500);
page.on("dialog", (d) => d.accept());
await page.addInitScript(() => {
  window.scoreCalls = [];
  // Exercise the shipped Play handler in an offline audio graph. Its clock is
  // deterministic and there is no connection to a speaker or a radio.
  window.AudioContext = class extends OfflineAudioContext {
    constructor() {
      super(1, 44100, 44100);
    }
    resume() {
      return Promise.resolve();
    }
    close() {
      return Promise.resolve();
    }
  };
  for (const name of ["setValueAtTime", "exponentialRampToValueAtTime", "linearRampToValueAtTime"]) {
    const original = AudioParam.prototype[name];
    AudioParam.prototype[name] = function (...args) {
      window.scoreCalls.push([name, ...args]);
      return original.apply(this, args);
    };
  }
  const start = OscillatorNode.prototype.start;
  OscillatorNode.prototype.start = function (t) {
    window.scoreCalls.push(["start", this.type, t]);
    return start.call(this, t);
  };
});
await page.route("**/*", (r) =>
  r.request().url().startsWith("http://127.0.0.1:") ? r.continue() : r.abort(),
);
await page.goto("http://127.0.0.1:" + ports[host]);
await page.locator(isPages ? "#picture svg" : "#newdoc:enabled").waitFor();
let serial = 0;
function digest(text) {
  return createHash("sha256").update(text).digest("hex");
}
async function open(bytes, sound, animate) {
  const name = "audit-" + ++serial + ".sbrd";
  await page
    .locator("#file")
    .setInputFiles({ name, mimeType: "application/vnd.scribe", buffer: Buffer.from(bytes) });
  await page.waitForFunction(
    ({ name, isPages }) => {
      const el = document.querySelector(isPages ? "#name" : "#meta");
      return el?.textContent.includes(name);
    },
    { name, isPages },
  );
  await page.evaluate(() => new Promise((r) => requestAnimationFrame(r)));
  let audio = "";
  if (sound) {
    await page.evaluate(() => {
      window.scoreCalls = [];
    });
    const play = page.locator("#play");
    if ((await play.isEnabled()) && (await play.isVisible())) {
      await play.click();
      await page.evaluate(() => new Promise((r) => requestAnimationFrame(r)));
      audio = await page.evaluate(() => JSON.stringify(window.scoreCalls));
      if ((await play.innerText()).match(/pause|stop/i)) await play.click();
    }
  }
  let motion = "still";
  if (animate) {
    const play = page.locator("#play"),
      canvas = page.locator(isPages ? "#picture svg" : "#viewport svg");
    const before = await canvas.innerHTML();
    if ((await play.isVisible()) && (await play.isEnabled())) {
      await play.click();
      for (let i = 0; i < 3; i++) {
        await page.evaluate(() => new Promise((r) => setTimeout(r, 120)));
        if ((await canvas.innerHTML()) !== before) motion = "moving";
      }
      if (/pause|stop/i.test(await play.innerText())) await play.click();
    }
  }
  const state = await page.evaluate((isPages) => {
    const el = document.querySelector(isPages ? "#picture svg" : "#viewport svg");
    const visible = (selector) =>
      [...document.querySelectorAll(selector)]
        .filter((n) => n.getClientRects().length)
        .map((n) => n.textContent.trim())
        .join("|");
    return {
      picture: el?.innerHTML || "",
      signature: visible(isPages ? "#verify" : "#verify,#verified"),
      pages: visible("#page-count,#page-links"),
      transport: visible("#reference-list"),
      audio: visible("#score,#audio-summary"),
      warnings: visible(isPages ? "#warnings,#notices" : "#notices"),
    };
  }, isPages);
  state.audio = audio;
  state.motion = motion;
  return Object.fromEntries(Object.entries(state).map(([k, v]) => [k, digest(v)]));
}
async function edited(node, item) {
  const area = page.locator("#props");
  const field = area.locator("input[type=number]:enabled").first();
  if (!(await field.count())) return null;
  const selected = await field.evaluate((f) => ({
    label: f.closest("label")?.textContent.trim(),
    value: f.valueAsNumber,
    min: f.min,
    max: f.max,
  }));
  if (!Number.isFinite(selected.value)) return null;
  const next =
    selected.max && selected.value >= Number(selected.max) ? selected.value - 1 : selected.value + 1;
  await field.fill(String(next));
  await field.press("Tab");
  const [download] = await Promise.all([page.waitForEvent("download"), page.locator("#save").click()]);
  const after = codecs.Pages.decode(await readFile(await download.path()));
  const before = codecs.Pages.decode(item.bytes);
  const take = (doc) => item.path.reduce((a, k) => a?.[k], doc.chunks);
  const current = take(after),
    prior = take(before);
  return current?.[0] === prior?.[0] && JSON.stringify(current) !== JSON.stringify(prior)
    ? selected.label
    : null;
}
const results = {};
try {
  for (const [name, item] of witnesses()) {
    const record = { source: item.source };
    try {
      const sound = [
        "TEMPO",
        "TPQ",
        "PROGRAM",
        "NOTES",
        "CW",
        "TONE",
        "CHIRP",
        "WAIT",
        "START",
        "START_KEY",
        "VOLUME",
        "PATDEF",
        "PLAY",
        "chunk u",
      ].includes(name);
      const control = await open(
          item.base,
          sound,
          ["TIMELINE", "TRACK", "OBJ", "OBJ_END", "chunk A"].includes(name),
        ),
        present = await open(
          item.bytes,
          sound,
          ["TIMELINE", "TRACK", "OBJ", "OBJ_END", "chunk A"].includes(name),
        );
      record.diff = Object.keys(control).filter((k) => present[k] !== control[k]);
      if (isPages && item.path.length === 3) {
        const tree = page
          .locator("#tree .node-line")
          .filter({ has: page.locator(".op", { hasText: new RegExp("^" + name + "$") }) })
          .first();
        if (await tree.count()) {
          await tree.click();
          record.fields = await page.locator("#props label").allTextContents();
          record.fields = record.fields
            .map((s) => s.trim().split("\n")[0].slice(0, 50))
            .filter((s) => s !== "Name");
          record.edit = await edited(tree, item);
        }
      }
    } catch (err) {
      record.error = String(err.message).split("\n")[0];
    }
    results[name] = record;
    if (Object.keys(results).length % 25 === 0) await writeFile(out, JSON.stringify(results));
  }
  await writeFile(out, JSON.stringify(results, null, 2) + "\n");
} finally {
  await browser.close();
}
