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
    assert.deepEqual(style.palettes, entry.palettes);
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

test("only the 22 authored alternate palettes set switch 14 and restore their variant", () => {
  const twoPalette = styles.filter(style => style.palettes.length > 1);
  assert.equal(twoPalette.length, 22);
  for (const style of styles) {
    const variant = Number(twoPalette.includes(style));
    const layout = artLayout(style, "CQ", false, true, 1);
    assert.equal(layout.artVariant, variant);
    assert.equal(new Map(layout.ref.switches).get(14), variant || undefined);
    assert.deepEqual(restoreArt(styles, layout.ref), layout);
  }
});

test("every alternate view has the same slots as its default view", () => {
  for (const style of catalog.styles) {
    const fields = read(style.field_map.path).views;
    const slots = name => new Set(fields[name].flatMap(field => field.slots));
    for (const view of style.views.filter(v => v.art_variant === 1)) {
      const base = style.views.find(v => v.art_variant === 0 && v.template_id === view.template_id
        && v.style_id === view.style_id && v.animated === view.animated);
      assert.ok(base, style.slug + "/" + view.name);
      assert.deepEqual(slots(view.name), slots(base.name), style.slug + "/" + view.name);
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

test("restore uses the last animation and palette switches", () => {
  const base = { template: 40, style: 96, lib_version: 2 };
  for (const [switches, expected] of [
    [[[13, 0], [14, 0], [13, 1], [14, 1]], [[13, 1], [14, 1]]],
    [[[13, 1], [14, 1], [13, 0]], [[14, 1]]],
    [[[13, 1], [14, 1], [14, 0]], [[13, 1]]],
    [[[13, 1], [13, 0], [14, 1], [14, 0]], undefined],
  ]) {
    const layout = restoreArt(styles, {...base, switches});
    assert.deepEqual(layout.ref.switches, expected);
    assert.equal(layout.artVariant, new Map(expected).get(14) ?? 0);
    assert.equal(layout.animated, expected?.[0][0] === 13);
  }
});

test("restored July Fourth preview renders the received twilight palette",
  { skip: !existsSync(wasm) && "build web/dist/pkg first" }, async () => {
    const api = await import("./dist/pkg/scribe_preview.js");
    api.initSync({module: readFileSync(wasm)});
    const spec = {template: 40, style: 96, lib_version: 2, switches: [[13, 0], [14, 0], [13, 1], [14, 1]]};
    const frame = ref => JSON.parse(api.receiver(api.starter_card(JSON.stringify(ref)), 0.5)).svg;
    const preview = frame(restoreArt(styles, spec).ref);
    assert.equal(preview, frame({...spec, received_switches: spec.switches}));
    assert.notEqual(preview, frame({...spec, switches: [[13, 1]]}));
  });

test("each exposed art field round-trips through the starter WASM",
  { skip: !existsSync(wasm) && "build web/dist/pkg first" }, async () => {
    const api = await import("./dist/pkg/scribe_preview.js");
    api.initSync({module: readFileSync(wasm)});
    const values = {
      antenna: "Dipole", band: "20 m", battery: "85", call: "K2XYZ", category: "2A",
      date: "2026-12-30", event: "Field Day", freq: "14.250", greeting: "73", grid: "FN31PR",
      latlon: "-0.00001, +180", message: "TNX QSO", mode: "SSB", name: "DEMO STATION",
      park: "US-0000", power: "5.5", qrp: "0", qsl_via: "Direct", qth: "DEMO STATION",
      rig: "Field radio", rst_r: "57", rst_s: "59", serial_s: "001", snr_r: "-18",
      snr_s: "-19", sota_pts: "10", summit: "1/AA-001", tagline: "73", their_call: "W1AW",
      their_grid: "FN31PR", utc: "1432", year: "2026",
    };
    const normalized = { grid: "FN31pr", their_grid: "FN31pr", serial_s: "1", latlon: "-0.00001, 180.00000" };
    const exposed = new Set(styles.flatMap(style => Object.values(style.views).flat()));
    assert.deepEqual(exposed, new Set(Object.keys(values)));
    const ref = artLayout(styles[20], "CQ", true).ref;
    function roundTrip(slots) {
      const bytes = api.starter_card(JSON.stringify({...ref, slots}));
      const doc = api.decode_json(bytes);
      const hex = JSON.parse(doc).chunks[0].data.$hex;
      const sent = JSON.parse(api.decode_json(api.encode_for_air(doc)));
      assert.equal(sent.chunks.find(chunk => chunk.ext_id === 67).data.$hex, hex);
      const spec = JSON.parse(api.starter_read(hex));
      assert.deepEqual(api.starter_card(JSON.stringify(spec)), bytes);
      return {bytes, hex, slots: spec.slots};
    }
    for (const key of exposed) {
      assert.equal(roundTrip({[key]: values[key]}).slots[key], normalized[key] ?? values[key], key);
    }
    // Known wire operands from ADR 0013 and the frozen slot vectors.
    for (const [key, input, block] of [
      ["park", "US-0000", "01fa01050004555300"], ["summit", "1/AA-001", "019a0203010001"],
      ["power", "5", "01840332"], ["latlon", "0, 180", "01ca01050080a29511"],
      ["serial_s", "421", "01c002a503"], ["qrp", "1", "01940301"],
      ["battery", "80%", "019c0550"],
    ]) assert.equal(roundTrip({[key]: input}).hex, "58022849" + block, key);
    for (const battery of [0, 85, 100, "0%", "100%"]) {
      assert.equal(roundTrip({battery}).slots.battery, String(battery).replace("%", ""));
    }
    for (const slots of [{battery: "LiFePO4"}, {battery: 101}, {power: "5.55"}, {qrp: "2"},
      {latlon: "91, 0"}, {park: "US-0"}, {summit: "1/A-001"}, {sota_pts: "10 PTS"}]) {
      assert.throws(() => api.starter_card(JSON.stringify({...ref, slots})));
    }
    const filled = roundTrip({call: "K2XYZ", grid: "FN31PR", freq: "14.250", mode: "SSB"});
    assert.equal(filled.bytes.length, 46);
    assert.equal(filled.hex, "580228490406054b3258595a10c999ed0220012ca4d908");
  });

test("picker labels are short and keep the full name for the tooltip", () => {
  const bySlug = Object.fromEntries(catalog.styles.map((s, i) => [s.slug, styles[i]]));
  assert.equal(bySlug["vintage-pickup"].short, "Vintage Pickup");
  assert.equal(bySlug["classic-cruiser"].short, "Classic Cruiser");
  assert.equal(bySlug["boatanchor-shack"].short, "Boatanchor Shack");
  assert.equal(bySlug["field-day-ops"].name, "Field Day 2A");
  for (const style of styles) assert.ok(style.short.length <= 18, style.short);
});
