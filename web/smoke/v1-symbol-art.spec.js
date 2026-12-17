import { expect, test } from "@playwright/test";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";

const read = path => readFileSync(new URL(path, import.meta.url));
const baseline = JSON.parse(read("../../conformance/app/v1-symbols.json"));
const digest = svg => createHash("sha256").update(svg).digest("hex");

test.use({ serviceWorkers: "block" });

test("v1 symbol art stays identical across paper, grammar and header switches", async ({ page }) => {
  await page.goto("/");
  const { instance: { exports: core } } = await WebAssembly.instantiate(read("../../app/web/scribe_core.wasm"), {});
  // Reuse both instances for every card. A stale palette or definition must
  // not carry over from the previous document.
  for (const { theme, grammar, libset, hex } of baseline.cards) {
    const wire = Buffer.from(hex, "hex");
    const name = theme + " paper, grammar " + grammar + ", set " + libset;
    const result = await page.evaluate(async ({ bytes, pixels }) => {
      const api = await (await import("./core.js")).loadCore();
      const data = Uint8Array.from(bytes);
      const doc = api.decode_json(data);
      const frame = api.render(data);
      try {
        const rgba = frame.rgba;
        return {
          encoded: [...api.encode(doc)],
          svg: api.svg(data),
          notices: JSON.parse(frame.notices),
          colours: pixels.map(({ x, y }) => {
            const start = 4 * (y * frame.width + x);
            return [...rgba.slice(start, start + 3)];
          }),
        };
      } finally { frame.free(); }
    }, { bytes: [...wire], pixels: baseline.pixels });
    expect(result.notices, name).toEqual([]);
    expect(Buffer.from(result.encoded), name).toEqual(wire);
    expect(digest(result.svg), name).toBe(baseline.svg_sha256[theme]);
    baseline.pixels.forEach((p, i) =>
      expect(Buffer.from(result.colours[i]).toString("hex"), name + " " + p.label).toBe(p[theme]));

    const ptr = core.scribe_in(wire.length);
    expect(ptr).toBeTruthy();
    new Uint8Array(core.memory.buffer, ptr, wire.length).set(wire);
    const out = core.scribe_view(wire.length, 0, 0);
    const len = new DataView(core.memory.buffer).getUint32(out, true);
    const view = JSON.parse(Buffer.from(core.memory.buffer, out + 4, len).toString());
    expect(view.notices, name).toEqual([]);
    expect(digest(view.svg), name).toBe(baseline.svg_sha256[theme]);
  }
});
