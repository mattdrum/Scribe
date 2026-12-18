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
  return JSON.parse(Buffer.from(core.memory.buffer, out + 4, len).toString());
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
  // Keep one instance of each reader. Finish every explicit series with a
  // matching card to catch stale warnings, artwork or palette entries.
  for (const { theme, grammar, libset, hex } of baseline.cards) {
    const original = Buffer.from(hex, "hex");
    const source = packaged(core, original, core.scribe_doc);
    const cases = libset === 0 ? [...fallbacks, []] : [[]];
    for (const pins of cases) {
      const name = theme + " paper, grammar " + grammar + ", set " + libset + ", pins " + JSON.stringify(pins);
      const result = await preview(page, original, pins);
      const wire = Buffer.from(result.wire);
      const doc = packaged(core, wire, core.scribe_doc);
      const view = packaged(core, wire, core.scribe_view);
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
});
