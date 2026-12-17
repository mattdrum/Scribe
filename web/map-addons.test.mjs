import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { newDrawingDoc, boxes, setAddonBoxFn, nudge } from "./model.js";
import * as MA from "./map-addons.mjs";
import { snapGeometry } from "./snap-targets.mjs";

setAddonBoxFn(MA.addonBoxTransformed);
const wasm = new URL("./dist/pkg/scribe_preview_bg.wasm", import.meta.url);
let api = null;
async function core() {
  if (!api && existsSync(wasm)) {
    api = await import("./dist/pkg/scribe_preview.js");
    api.initSync({ module: readFileSync(wasm) });
  }
  return api;
}

const MAP = ["MAPVIEW", [10, 10], 380, 280, 3620000, -8270000, 3600000, -8250000, 1, 2];
function doc() {
  const d = newDrawingDoc(400, 300);
  d.chunks[0].ops = [MAP.slice()];
  return d;
}

test("projection round-trips for Mercator, equirectangular and azimuthal maps", () => {
  for (const proj of [0, 1, 2]) {
    const m = MAP.slice(); m[8] = proj;
    if (proj === 2) { m[4] = 3610000; m[5] = -8260000; m[6] = 200000; m[7] = 0; }
    const [x, y] = MA.project(m, 36.12, -82.66);
    const [la, lo] = MA.unproject(m, x, y);
    assert.ok(Math.abs(la - 36.12) < 1e-6 && Math.abs(lo + 82.66) < 1e-6, "proj " + proj);
  }
});

test("every map add-on can be created, edited and round-tripped", async () => {
  const kinds = MA.PICKER.flatMap(([, rows]) => rows.map(r => r[0]));
  assert.equal(kinds.length, 16);
  const c = await core();
  for (const kind of kinds) {
    const d = doc();
    const op = MA.defaultOp(kind, d.chunks[0].ops[0], [36.12, -82.66], [36.15, -82.6]);
    assert.equal(op[0], kind);
    const at = MA.insertIndex(d.chunks[0].ops, 0);
    d.chunks[0].ops.splice(at, 0, op);
    // Edit a key field.
    if (op.length > 2 && typeof op[op.length - 1] === "number") op[op.length - 1] = op[op.length - 1] + 1;
    else if (typeof op[1] === "number") op[1] = op[1];
    if (kind === "MTEXT") op[4] = "Edited";
    if (kind === "MLEGEND") op[2] = [[0, 1, "road"]];
    if (kind === "MDECL") op[3] = (op[3] | 4) & ~2;  // keep b0 (diagram) and avoid b1 (date follows) without a date
    const box = boxes(d).get("c0.o1");
    assert.ok(box && box.w > 0 && box.h > 0, kind + " selectable");
    if (!c) continue;
    const bytes = c.encode(JSON.stringify(d));
    const back = JSON.parse(c.decode_json(bytes));
    const ops = back.chunks.find(ch => ch.type === "D").ops;
    const got = ops.find(o => o[0] === kind);
    assert.ok(got, kind + " survives save/load");
    if (kind === "MTEXT") assert.equal(got[4], "Edited");
    const svg = c.svg(bytes);
    assert.match(svg, /<svg/);
  }
});

test("point add-ons move with the selection nudge", async () => {
  const { setAddonMoveFn } = await import("./model.js");
  setAddonMoveFn(MA.moveAddon);
  const d = doc();
  d.chunks[0].ops.push(MA.defaultOp("MTEXT", d.chunks[0].ops[0], [36.1, -82.6]));
  const before = d.chunks[0].ops[1].slice(1, 3);
  nudge(d, ["c0.o1"], 20, 0);
  assert.ok(d.chunks[0].ops[1][2] > before[1], "moved east");
});

test("bare and labelled pins move geographically and keep one snap target at the tip", async () => {
  const { setAddonMoveFn } = await import("./model.js");
  setAddonMoveFn(MA.moveAddon);
  for (const proj of [0, 1, 2]) {
    const d = doc();
    const map = structuredClone(MAP);
    map[8] = proj;
    if (proj === 2) { map[4] = 3610000; map[5] = -8260000; map[6] = 20000; map[7] = 0; }
    const pin = ["GEOMARK", 3610000, -8260000, 0, "W1QTH"];
    const bare = pin.slice();
    d.chunks[0].ops.push(map, ["PUSH"], ["TSIZE", 12], pin, ["POP"], bare);
    const pts = () => snapGeometry(d).filter(g => g.kind === "pin").map(g => g.pts[0]);
    const start = pts();
    assert.equal(start.length, 2);
    nudge(d, ["c0.o2", "c0.o6"], 20, 12);
    assert.deepEqual(pin, bare);
    assert.deepEqual(pin.slice(3), [0, "W1QTH"]);
    for (const [i, [x, y]] of pts().entries()) {
      assert.ok(Math.abs(x - start[i][0] - 20) < 0.05);
      assert.ok(Math.abs(y - start[i][1] - 12) < 0.05);
    }
    assert.ok(!snapGeometry(d).some(g => g.kind !== "pin" && ["c0.o2", "c0.o6"].includes(g.id)));
    const moved = pin.slice();
    nudge(d, ["c0.o1", "c0.o2"], 10, 0);
    assert.deepEqual(pin, moved, "moving the owning map carries the pin once");
  }
});

test("dragging a rectangle on the map sets the region, and zoom scales it about its centre", () => {
  const m = MAP.slice();
  const r = MA.regionFromDrag(m, [100, 80], [300, 220]);
  const a = MA.unproject(m, 100, 80), b = MA.unproject(m, 300, 220);
  assert.equal(r[0], Math.round(a[0] * 1e5));
  assert.equal(r[3], Math.round(b[1] * 1e5));
  assert.ok(r[0] > r[2] && r[3] > r[1]);
  const z = MA.zoomRegion(m.slice(4, 8), 0.5);
  assert.equal(z[0] + z[2], m[4] + m[6]);
  assert.equal(z[0] - z[2], (m[4] - m[6]) / 2);
  const p = MA.panRegion(m.slice(4, 8), m, 38, 0);
  assert.ok(p[1] < m[5]);
});

test("bearing ray length is stored in whole units", () => {
  const m = MAP.slice();
  const ray = MA.defaultOp("MRAY", m, [36.1, -82.66], [36.2, -82.66]);
  const km = MA.distanceKm(36.1, -82.66, 36.2, -82.66);
  assert.ok(Math.abs(ray[4] - km) <= 1, ray[4] + " vs " + km);
});

test("azimuthal maps zoom by radius and take centre and radius from a dragged rectangle", () => {
  const m = ["MAPVIEW", [10, 10], 280, 280, 3610000, -8260000, 200000, 0, 2, 2];
  assert.deepEqual(MA.zoomRegion(m.slice(4, 8), 0.5, m), [3610000, -8260000, 100000, 0]);
  const r = MA.regionFromDrag(m, [150, 150], [220, 190]);
  const c = MA.unproject(m, 185, 170);
  assert.ok(Math.abs(r[0] - c[0] * 1e5) < 5 && Math.abs(r[1] - c[1] * 1e5) < 5, JSON.stringify(r));
  assert.ok(r[0] < 3610000 && r[1] > -8260000, "centre follows the rectangle");
  // Half the longer side is 35 px; the circle radius of the frame is 140 px for 2 degrees.
  assert.equal(r[2], Math.round(35 / 140 * 200000));
  assert.equal(r[3], 0);
});

test("ownerMap finds the map an add-on belongs to", () => {
  const d = doc();
  d.chunks[0].ops.push(MA.defaultOp("MTEXT", d.chunks[0].ops[0], [36.1, -82.6]), MA.defaultOp("MSCALE", d.chunks[0].ops[0]));
  const owner = MA.ownerMap(d, "c0.o2");
  assert.ok(owner);
  assert.equal(owner.index, 0);
  assert.equal(owner.op[0], "MAPVIEW");
  assert.equal(MA.ownerMap(d, "c0.o0").index, 0);
});

test("a new lat/lon grid gets a nonzero step of about ten lines across the map", () => {
  const map = ["MAPVIEW", [10, 10], 360, 220, 3600000, -8300000, 3520000, -8200000, 0, 0];
  assert.equal(MA.gridStep(map), 10); // 1° span -> 0.1°
  assert.deepEqual(MA.defaultOp("MGRID", map), ["MGRID", 0, 10, 1]);
  const wide = ["MAPVIEW", [10, 10], 360, 220, 4000000, -9000000, 2000000, -7000000, 0, 0];
  assert.equal(MA.gridStep(wide), 200); // 20° span -> 2°
});

test("nudging a map together with its add-on moves the add-on only once", async () => {
  const { setAddonMoveFn } = await import("./model.js");
  setAddonMoveFn(MA.moveAddon);
  const alone = doc(), both = doc();
  for (const d of [alone, both]) d.chunks[0].ops.push(MA.defaultOp("MTEXT", d.chunks[0].ops[0], [36.1, -82.6]));
  nudge(alone, ["c0.o0"], 20, 0);
  nudge(both, ["c0.o0", "c0.o1"], 20, 0);
  assert.deepEqual(both.chunks[0].ops[0], alone.chunks[0].ops[0]);
  assert.deepEqual(both.chunks[0].ops[1], alone.chunks[0].ops[1]);
});

test("azimuthal maps get a default grid step that fits the whole-globe cell limit", () => {
  const az = ["MAPVIEW", [10, 10], 220, 220, 4100000, -7200000, 500000, 0, 2, 0];
  assert.equal(MA.defaultOp("MGRID", az)[2], 100); // 1°, not the local 0.1°
  assert.equal(MA.minGridStep(az), 1);
  const s = MA.gridStep(az) / 100;
  assert.ok((360 / s) * (180 / s) <= 100000);
  assert.equal(MA.minGridStep(MAP), 0.01);
});

test("a later map keeps a zero MOPT only when an earlier map in scope set options", () => {
  const mv = () => ["MAPVIEW", [10, 10], 100, 100, 3600000, -8300000, 3520000, -8200000, 0, 0];
  const a = mv(), b = mv();
  assert.equal(MA.mapInheritsOptions([a, ["MOPT", 1, 0, 0], b], b), true);
  assert.equal(MA.mapInheritsOptions([a, b], b), false);
  assert.equal(MA.mapInheritsOptions([a, ["MOPT", 1, 0, 0], b], a), false);
  const c = mv();
  assert.equal(MA.mapInheritsOptions([a, ["MOPT", 1, 0, 0], ["PUSH"], b, ["POP"], c], c), true);
  const d = mv(), e = mv();
  assert.equal(MA.mapInheritsOptions([["PUSH"], a, ["MOPT", 1, 0, 0], ["POP"], d], d), false);
  assert.equal(MA.mapInheritsOptions([a, ["MOPT", 1, 0, 0], ["PUSH"], e, ["POP"]], e), true);
});

test("an add-on after a POP belongs to the outer map, not a map inside the group", async () => {
  const { effectiveMapIndex, setAddonMoveFn } = await import("./model.js");
  const d = doc();
  const outer = d.chunks[0].ops[0];
  const inner = ["MAPVIEW", [200, 10], 100, 100, 3600000, -8300000, 3520000, -8200000, 0, 0];
  const addon = MA.defaultOp("MTEXT", outer, [36.1, -82.6]);
  d.chunks[0].ops.push(["PUSH"], inner, ["POP"], addon);
  const owner = MA.ownerMap(d, "c0.o4");
  assert.equal(owner.op, outer);
  assert.equal(effectiveMapIndex(d.chunks[0].ops, 4), 0);
  assert.equal(MA.ownerMap(d, "c0.o1.b1").op, inner);
  setAddonMoveFn(MA.moveAddon);
});

test("a click maps into the parent coordinates of a transformed map", async () => {
  const { toParentPoint } = await import("./model.js");
  const map = ["MAPVIEW", [10, 10], 360, 220, 3600000, -8300000, 3520000, -8200000, 0, 0];
  const d = { chunks: [{ ops: [["PUSH"], ["TRANSLATE", 100, 0], map, ["POP"]] }] };
  const visibleCentre = [10 + 180 + 100, 10 + 110];
  const local = toParentPoint(d, "c0.o0.b2", visibleCentre);
  assert.deepEqual(local, [190, 120]);
  const [la, lo] = MA.unproject(map, local[0], local[1]);
  assert.ok(Math.abs(la - 35.6) < 0.01 && Math.abs(lo + 82.5) < 0.01, la + "," + lo);
  assert.deepEqual(toParentPoint(d, "c0.o0", visibleCentre), visibleCentre);
});

test("add-on ids keep the enclosing PUSH or REPEAT path", async () => {
  const { siblingId, resolve } = await import("./model.js");
  const map = () => ["MAPVIEW", [10, 10], 360, 220, 3600000, -8300000, 3520000, -8200000, 0, 0];
  const scale = ["MSCALE", 0, 0];
  const grouped = { chunks: [{ ops: [["LINE", [0, 0], [1, 1]], ["PUSH"], map(), scale, ["POP"]] }] };
  const repeated = { chunks: [{ ops: [["LINE", [0, 0], [1, 1]], ["REPEAT", 2, 0, 0, 0, [map(), scale]]] }] };
  for (const [d, mapId] of [[grouped, "c0.o1.b0"], [repeated, "c0.o1.b0"]]) {
    assert.equal(resolve(d, mapId)?.op[0], "MAPVIEW", mapId);
    const hit = resolve(d, mapId);
    const addonId = siblingId(mapId, hit.list.indexOf(scale), hit.index);
    assert.equal(addonId, mapId.slice(0, -1) + "1");
    assert.equal(resolve(d, addonId)?.op, scale, addonId);
  }
  assert.equal(siblingId("c1.o3", 4), "c1.o4");
  // The old root-level id would land on an unrelated top-level command.
  assert.equal(resolve(repeated, "c0.o1").op[0], "REPEAT");
});

test("nudging an add-on inside a scaled or rotated group moves it by the parent-space delta", async () => {
  const { setAddonMoveFn, toParentDelta } = await import("./model.js");
  setAddonMoveFn(MA.moveAddon);
  const map = () => ["MAPVIEW", [10, 10], 360, 220, 3600000, -8300000, 3520000, -8200000, 0, 0];
  const build = transform => {
    const m = map(), t = MA.defaultOp("MTEXT", m, [35.6, -82.5]);
    return { d: { chunks: [{ ops: [["PUSH"], transform, m, t, ["POP"]] }] }, t };
  };
  const plain = build(["TRANSLATE", 0, 0]);
  nudge(plain.d, ["c0.o0.b2"], 20, 0);
  const scaled = build(["SCALE", 512, 512]);
  nudge(scaled.d, ["c0.o0.b2"], 20, 0);
  // Drawing +20 px inside a 2x group is +10 px in the group's coordinates.
  const half = build(["TRANSLATE", 0, 0]);
  nudge(half.d, ["c0.o0.b2"], 10, 0);
  assert.deepEqual(scaled.t.slice(1, 3), half.t.slice(1, 3));
  assert.notDeepEqual(scaled.t.slice(1, 3), plain.t.slice(1, 3));
  const rotated = build(["ROTATE", 256]);
  const [dx, dy] = toParentDelta(rotated.d, "c0.o0.b2", 20, 0);
  assert.ok(Math.abs(dx) < 1e-9 && Math.abs(dy + 20) < 1e-9, dx + "," + dy);
  const [sx] = toParentDelta(scaled.d, "c0.o0.b2", 20, 0);
  assert.equal(sx, 10);
});

test("nested PUSH transforms apply once per list, including inside REPEAT", async () => {
  const { toParentPoint, toParentDelta } = await import("./model.js");
  const ops = [["PUSH"], ["TRANSLATE", 100, 0], ["PUSH"], MAP, ["POP"], ["POP"]];
  const d = { chunks: [{ ops }] };
  assert.deepEqual(toParentPoint(d, "c0.o0.b1.b0", [290, 120]), [190, 120]);
  d.chunks[0].ops = [["SCALE", 512, 512], ["REPEAT", 2, 0, 0, 0, ops]];
  assert.deepEqual(toParentPoint(d, "c0.o1.b0.b1.b0", [580, 240]), [190, 120]);
  assert.deepEqual(toParentDelta(d, "c0.o1.b0.b1.b0", 20, 10), [10, 5]);
});

test("maps without MOPT retain options until an explicit reset or scope exit", () => {
  const prefix = [MAP, ["MOPT", 1, 0, 0], MAP.slice()];
  const target = MAP.slice();
  assert.equal(MA.mapInheritsOptions([...prefix, target], target), true);
  assert.equal(MA.mapInheritsOptions([...prefix, ["MOPT", 0, 0, 0], target], target), false);
  assert.equal(MA.mapInheritsOptions([...prefix, ["PUSH"], MAP.slice(), ["MOPT", 0, 0, 0], ["POP"], target], target), true);
});

test("map previews supply the receiver calendar day before rendering", { skip: !existsSync(wasm) }, async () => {
  const { boundedCore } = await import("./dist/core.js");
  const calls = [];
  const core = boundedCore({
    set_preview_day: day => calls.push(day),
    receiver_view: () => calls.push("view"),
  });
  const now = new Date();
  core.receiver_view(new Uint8Array());
  const midnight = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  assert.deepEqual(calls, [(midnight - Date.UTC(2025, 0, 1)) / 86400000, "view"]);
});
