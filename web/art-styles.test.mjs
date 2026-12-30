import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import test from "node:test";
import { artLayout, pickerStyle, restoreArt, stages } from "./art-styles.mjs";

const read = file => JSON.parse(readFileSync(new URL("../spec/library/art-styles/" + file, import.meta.url)));
const catalog = read("catalog-v1.json");
const styles = catalog.styles.map(s => pickerStyle(s, read(s.field_map.path)));

test("each catalog view maps to the assigned orientation, stage and animation switch", () => {
  assert.equal(styles.length, 40);
  for (const style of styles) {
    const entry = catalog.styles[style.index];
    for (const stage of Object.keys(stages)) for (const portrait of [false, true]) {
      for (const animate of [false, true]) {
        const layout = artLayout(style, stage, portrait, animate);
        const name = stage.toLowerCase() + (portrait ? "-P" : "-L");
        const motion = entry.views.find(v => v.name === name + "-animated");
        const view = animate && motion || entry.views.find(v => v.name === name);
        assert.deepEqual(layout.ref, { template: view.template_id, style: view.style_id, lib_version: 2,
          ...(view.animated ? {switches: [[13, 1]]} : {}) });
        assert.equal(layout.canAnimate, !!motion);
        assert.deepEqual(restoreArt(styles, layout.ref), layout);
        assert.ok(layout.slots.length);
        assert.ok(!layout.slots.includes("ant"));
      }
    }
  }
});

test("Field Day Ops portrait CQ uses the mapped fields and stays static", () => {
  const layout = artLayout(styles[20], "CQ", true, true);
  assert.equal(layout.label, "Field Day");
  assert.deepEqual(layout.ref, {template: 40, style: 73, lib_version: 2});
  assert.deepEqual(layout.slots, ["freq", "battery", "category", "call", "grid", "name", "band", "mode", "greeting"]);
  assert.equal(restoreArt(styles, {template: 40, style: 73}), undefined);
});

const wasm = new URL("./dist/pkg/scribe_preview_bg.wasm", import.meta.url);
test("Field Day Ops sends only the reference and adds three bytes for animation",
  { skip: !existsSync(wasm) && "build web/dist/pkg first" }, async () => {
    const api = await import("./dist/pkg/scribe_preview.js");
    api.initSync({module: readFileSync(wasm)});
    const slots = {call: "K2XYZ", grid: "FN31PR", freq: "14.250", mode: "SSB"};
    for (const animated of [false, true]) {
      const layout = artLayout(styles[20], "CQ", false, animated);
      const bytes = api.starter_card(JSON.stringify({...layout.ref, slots}));
      const doc = JSON.parse(api.decode_json(bytes));
      // The app authors grammar-2 files, where the canvas replaces the H chunk: 46 B (49 B animated).
      // The ADR 0055 vectors measure the same reference in a grammar-1 file: 48 B (51 B animated).
      assert.deepEqual(doc.chunks.map(c => c.type), ["x"]);
      assert.equal(doc.chunks[0].ext_id, 67);
      assert.equal(bytes.length, animated ? 49 : 46);
      const ref = doc.chunks[0];
      assert.equal(ref.data.$hex, animated ? "78022848010d010406054b3258595a10c999ed0220012ca4d908"
        : "580228480406054b3258595a10c999ed0220012ca4d908");
      const spec = JSON.parse(api.starter_read(ref.data.$hex));
      assert.deepEqual(restoreArt(styles, spec), layout);
      assert.deepEqual(api.starter_card(JSON.stringify(spec)), bytes);
      const preview = t => JSON.parse(api.receiver(bytes, t)).svg;
      assert.equal(preview(0) !== preview(0.5), animated);
    }
  });

test("picker labels are short and keep the full name for the tooltip", () => {
  const bySlug = Object.fromEntries(catalog.styles.map((s, i) => [s.slug, styles[i]]));
  assert.equal(bySlug["vintage-pickup"].short, "Vintage Pickup");
  assert.equal(bySlug["classic-cruiser"].short, "Classic Cruiser");
  assert.equal(bySlug["boatanchor-shack"].short, "Boatanchor Shack");
  assert.equal(bySlug["field-day-ops"].name, "Field Day 2A");
  for (const style of styles) assert.ok(style.short.length <= 18, style.short);
});
