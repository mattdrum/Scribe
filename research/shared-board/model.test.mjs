import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { project, estimate } from "./model.mjs";

const root = fileURLToPath(new URL("../../", import.meta.url));
const script = `import json
from writer import scenario
print(json.dumps(scenario(True)))`;
const records = JSON.parse(
  execFileSync(process.env.PYTHON || "python3", ["-c", script], {
    cwd: root,
    env: { ...process.env, PYTHONPATH: "scribe:research/shared-board" },
  }),
);
const {
  instance: { exports: core },
} = await WebAssembly.instantiate(
  readFileSync(new URL("../../app/web/scribe_core.wasm", import.meta.url)),
);
function read(fn, bytes, ...args) {
  const p = core.scribe_in(bytes.length);
  new Uint8Array(core.memory.buffer).set(bytes, p);
  const out = fn(bytes.length, ...args);
  return JSON.parse(
    new TextDecoder().decode(
      new Uint8Array(
        core.memory.buffer,
        out + 4,
        new DataView(core.memory.buffer).getUint32(out, true),
      ),
    ),
  );
}
const rows = records.map((r) => {
  const raw = Buffer.from(r.hex, "hex");
  const info = read(core.scribe_refs, raw, 1);
  assert.equal(info.digest.slice(0, 16), r.id);
  assert.deepEqual(
    info.entries.map((e) => [e.relation, e.target]),
    r.refs.map((e) => [e.rel, e.id]),
  );
  return { ...r, doc: read(core.scribe_doc, raw) };
});
const rootId = rows[0].id,
  opts = { experimental: true, moderators: ["W1AW"] };
const render = (rs, opt = opts) => project(rs, rootId, opt);
const view = (p) => p.marks.map((m) => [m.row.id, m.index, m.op, m.hidden]);
const full = render(rows);
assert.equal(full.marks.length, 5);
assert.equal(full.marks.filter((m) => m.hidden).length, 1);
assert.equal(
  full.status.get(rows[8].id),
  "Hide requested by W1QTH, not applied",
);
assert.equal(full.status.get(rows[7].id), "Hide withdrawn");
assert.equal(full.status.get(rows[9].id), "Un-hide applied · claimed");
// Frozen author-hide receipt from the original relation-7 replay. Its author and
// selector would otherwise authorize hiding the circle when the experiment is on.
const oldHex =
  "01000170205877a12ca7d9061a391848937d7c7d3277b9fa00193670ece5a36c9b030000014333";
const oldBytes = Buffer.from(oldHex, "hex");
const oldInfo = read(core.scribe_refs, oldBytes, 1);
const current = rows[6];
assert.deepEqual(
  oldInfo.entries.map((e) => e.target),
  current.refs.map((e) => e.id),
);
assert.equal(oldInfo.entries.at(-1).relation, 7);
assert.equal(current.refs.at(-1).rel, 10);
const oldRow = {
  ...current,
  id: oldInfo.digest.slice(0, 16),
  hex: oldHex,
  doc: read(core.scribe_doc, oldBytes),
  refs: current.refs.map((r, i) => ({
    ...r,
    rel: oldInfo.entries[i].relation,
  })),
};
const beforeHide = rows.slice(0, 6);
const legacy = render([...beforeHide, oldRow]);
assert.equal(legacy.status.get(oldRow.id), "Frozen");
assert.deepEqual(view(legacy), view(render(beforeHide)));
assert.equal(
  render([...beforeHide, current]).marks.filter((m) => m.hidden).length,
  1,
);
const visibleBeforeUndo = render(rows.slice(0, 9));
assert.equal(visibleBeforeUndo.marks.filter((m) => m.hidden).length, 2);
assert.equal(
  render(rows, { experimental: false }).marks.filter((m) => m.hidden).length,
  0,
);
assert.equal(
  render(rows, { experimental: true, moderators: [] }).status.get(rows[7].id),
  "Hide requested by W1AW, not applied",
);
assert.deepEqual(
  full.ordered.slice(2, 5).map((r) => r.id),
  rows
    .slice(2, 5)
    .map((r) => r.id)
    .sort(),
);
let seed = 99;
for (let trial = 0; trial < 128; trial++) {
  const shuffled = rows.slice();
  for (let j = shuffled.length - 1; j; j--) {
    seed = (1664525 * seed + 1013904223) >>> 0;
    const k = seed % (j + 1);
    [shuffled[j], shuffled[k]] = [shuffled[k], shuffled[j]];
  }
  assert.deepEqual(view(render([...shuffled, shuffled[0]])), view(full));
}
const partial = render(rows.filter((r) => r.id !== rows[1].id));
assert.deepEqual(partial.gaps, [rows[1].id]);
assert.equal(partial.partial, true);
assert.equal(
  render([rows[0], rows[1], { ...rows[1], author: "W1QTH" }]).partial,
  true,
);
const chain = [rows[0]];
for (let i = 1; i <= 257; i++)
  chain.push({
    ...rows[2],
    id: i.toString(16).padStart(16, "0"),
    refs: [
      { rel: 2, id: rootId },
      { rel: 0, id: chain.at(-1).id },
    ],
  });
const capped = render(chain.reverse());
assert.equal(capped.marks.length, 256);
assert.equal(capped.pending.length, 1);
assert.equal(estimate(99, "p2p", 320).time, "3.3 s DATA");
assert.equal(estimate(99, "p2p", 640).time, "1.7 s DATA");
assert.equal(estimate(99, "p2p", 0).time, "ETA unknown");
assert.equal(estimate(113, "p2p", 320).bursts, 1);
assert.equal(estimate(113, "net", 320).bursts, 2);
assert.equal(estimate(112, "net", 0).bursts, 1);
console.log(
  "Shared reader verified all 10 receipts. 128 shuffles, fork order, depth, cap, tombstones, gaps, rate and burst boundary passed.",
);
