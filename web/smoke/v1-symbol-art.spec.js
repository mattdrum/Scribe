import { expect, test } from "@playwright/test";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";

const read = path => readFileSync(new URL(path, import.meta.url));
const baseline = JSON.parse(read("../../conformance/app/v1-symbols.json"));
const fallbacks = JSON.parse(read("../../conformance/app/v1-symbol-fallbacks.json"));
const digest = svg => createHash("sha256").update(svg).digest("hex");

test.use({ serviceWorkers: "block" });

function packaged(core, wire, operation) {
  const ptr = core.scribe_in(wire.length);
  expect(ptr).toBeTruthy();
  new Uint8Array(core.memory.buffer, ptr, wire.length).set(wire);
  const out = operation(wire.length, 0, 0);
  const len = new DataView(core.memory.buffer).getUint32(out, true);
  // Include the ABI length word in the amount staged for the host.
  const data = new Uint8Array(core.memory.buffer, out + 4, len);
  return { value: JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(data)), bytes: len + 4 };
}

async function preview(page, data, pins) {
  return page.evaluate(async ({ bytes, pixels, pins }) => {
    const api = await (await import("./core.js")).loadCore();
    let wire = Uint8Array.from(bytes);
    if (pins.length) {
      const draft = JSON.parse(api.decode_json(wire));
      for (const [id, version, prefix] of pins) {
        const index = draft.libs.findIndex(pin => pin[0] === id);
        if (index < 0) throw Error("Missing explicit pin for library " + id);
        draft.libs[index] = [id, version, { $hex: prefix }];
      }
      wire = api.encode(JSON.stringify(draft));
    }
    const doc = api.decode_json(wire);
    const frame = api.render(wire);
    try {
      const rgba = frame.rgba;
      return {
        wire: [...wire],
        doc: JSON.parse(doc),
        rgbaBytes: rgba.byteLength,
        encoded: [...api.encode(doc)],
        svg: api.svg(wire),
        notices: JSON.parse(frame.notices),
        colours: pixels.map(({ x, y }) => {
          const start = 4 * (y * frame.width + x);
          return [...rgba.slice(start, start + 3)];
        }),
      };
    } finally { frame.free(); }
  }, { bytes: [...data], pixels: baseline.pixels, pins });
}

test("v1 symbol art stays identical across paper, grammar and header switches", async ({ page }) => {
  await page.goto("/");
  expect(fallbacks).toHaveLength(6);
  const { instance: { exports: core } } = await WebAssembly.instantiate(read("../../app/web/scribe_core.wasm"), {});
  const peaks = [0, 1, 2].map(warnings => ({
    warnings, cases: 0, document: 0, canonical: 0, interactive: 0, interactiveSvg: 0, rgba: 0,
  }));
  // Keep one instance of each reader. Finish every explicit series with a
  // matching card to catch stale warnings, artwork or palette entries.
  for (const { theme, grammar, libset, hex } of baseline.cards) {
    const original = Buffer.from(hex, "hex");
    const source = packaged(core, original, core.scribe_doc).value;
    const initial = packaged(core, original, core.scribe_app_view).value;
    expect(initial.tiles).toHaveLength(1);
    expect(initial.gpx.match(/<wpt\b/g)).toHaveLength(4);
    const cases = libset === 0 ? [...fallbacks, []] : [[]];
    for (const pins of cases) {
      const name = theme + " paper, grammar " + grammar + ", set " + libset + ", pins " + JSON.stringify(pins);
      const result = await preview(page, original, pins);
      const wire = Buffer.from(result.wire);
      const { value: doc, bytes: docBytes } = packaged(core, wire, core.scribe_doc);
      const { value: view, bytes: viewBytes } = packaged(core, wire, core.scribe_view);
      const { value: app, bytes: appBytes } = packaged(core, wire, core.scribe_app_view);
      // The interactive viewer adds its local basemap. Compare that map's
      // metadata and waypoints to the matching original, independently of
      // the canonical SVG checks below.
      expect(app.tiles, name).toEqual(initial.tiles);
      expect(app.gpx, name).toEqual(initial.gpx);
      expect(app.notices, name).toEqual(result.notices);
      expect(result.rgbaBytes, name).toBe(900 * 320 * 4);
      const peak = peaks[pins.length];
      peak.cases++;
      peak.document = Math.max(peak.document, docBytes);
      peak.canonical = Math.max(peak.canonical, viewBytes);
      peak.interactive = Math.max(peak.interactive, appBytes);
      peak.interactiveSvg = Math.max(peak.interactiveSvg, Buffer.byteLength(app.svg));
      peak.rgba = Math.max(peak.rgba, result.rgbaBytes);
      expect(Buffer.from(result.encoded), name).toEqual(wire);
      expect(result.doc.chunks, name).toEqual(source.chunks);
      expect(doc.chunks, name).toEqual(source.chunks);
      expect(doc.libs, name).toEqual(result.doc.libs);
      if (pins.length) {
        const expected = source.libs.map(pin => {
          const change = pins.find(([id]) => id === pin[0]);
          return change ? [change[0], change[1], { $hex: change[2] }] : pin;
        });
        expect(doc.libs, name).toEqual(expected);
      }
      expect(result.notices, name).toHaveLength(pins.length);
      expect(result.doc.warnings, name).toEqual(result.notices);
      expect(doc.warnings, name).toEqual(result.notices);
      expect(view.notices, name).toEqual(result.notices);
      expect(digest(view.svg), name).toBe(digest(result.svg));
      for (const [id, version] of pins) {
        const library = id === 5 ? "schematic" : "map-symbols";
        const reason = version === 99 ? "v99 required" : "hash differs";
        expect(result.notices.some(n => n.includes(library) && n.includes(reason)), name).toBe(true);
      }
      if (!pins.length) {
        expect(digest(app.svg), name).toBe(digest(initial.svg));
        expect(wire, name).toEqual(original);
        expect(digest(result.svg), name).toBe(baseline.svg_sha256[theme]);
      }
      baseline.pixels.forEach((p, i) => {
        // A mismatch banner covers the paper swatch at (0, 0).
        if (pins.length && p.label === "paper") return;
        expect(Buffer.from(result.colours[i]).toString("hex"), name + " " + p.label).toBe(p[theme]);
      });
    }
  }
  expect(peaks.map(row => row.cases)).toEqual([8, 16, 8]);
  console.log("Symbol output maxima in bytes", JSON.stringify(peaks));
});
