import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import {
  project,
  estimate,
  snapshotBody,
  chunkMarks,
  mayHide,
} from "./model.mjs";

import {
  joinCall,
  acceptSnapshotTurn,
  newSession,
  joinStation,
  hearStation,
  expireStations,
  station,
  presentStations,
  snapshotSender,
  designateSender,
  silenceLimit,
} from "./session.mjs";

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
function writeObject(request) {
  const response = execFileSync(
    process.env.PYTHON || "python3",
    [
      "-c",
      "import sys,json; from writer import build; print(json.dumps(build(json.load(sys.stdin))))",
    ],
    {
      cwd: root,
      input: JSON.stringify(request),
      env: { ...process.env, PYTHONPATH: "scribe:research/shared-board" },
    },
  );
  const row = JSON.parse(response);
  return {
    ...row,
    author: "K2XYZ",
    doc: read(core.scribe_doc, Buffer.from(row.hex, "hex")),
  };
}
const rootId = rows[0].id,
  opts = { experimental: true };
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
  render(rows.map((r) => ({ ...r, hostCall: null }))).status.get(rows[7].id),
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
assert.equal(partial.depth.get(rows[2].id), 1);
assert.equal(partial.depth.get(rows[5].id), 2);
assert(partial.provisional.has(rows[2].id));
assert(partial.marks.some((m) => m.row.id === rows[2].id));
assert.equal(full.depth.get(rows[2].id), 2);
assert.equal(full.depth.get(rows[5].id), 3);
assert.equal(full.provisional.size, 0);
assert.deepEqual(
  view(render([...rows.slice(2), rows[0], rows[1]])),
  view(full),
);

const req = snapshotBody(full, rootId);
const audit = full.ordered.slice(1).map((r) => r.id);
assert.deepEqual(req.sources, audit);
assert.deepEqual(snapshotBody(render(rows.toReversed()), rootId), req);
const snap = writeObject(req);
assert.deepEqual(
  snap.refs.map((r) => [r.rel, r.id]),
  [[6, rootId], ...audit.map((id) => [1, id])],
);
const late = project([snap], snap.id, opts);
assert.equal(late.marks.length, 4);
assert.equal(late.partial, false);
assert.deepEqual(snapshotBody(late, snap.id).sources, audit);
assert.deepEqual(snapshotBody(full, rootId, true).sources, []);

const curved = [
  ["PUSH"],
  ["MARKERS", 1, 1, 14],
  ["P_MOVE", [20, 60]],
  [
    "P_QUAD",
    [
      [40, 5],
      [76, 48],
    ],
  ],
  ["P_END", 2],
  ["POP"],
];
const fitted = [
  ["PUSH"],
  ["FILL", 1],
  ["P_MOVE", [12, 12]],
  [
    "P_CUBICS",
    [
      [
        [16, 20],
        [28, 24],
        [32, 16],
      ],
    ],
  ],
  [
    "P_SCUBICS",
    [
      [
        [42, 6],
        [50, 16],
      ],
    ],
  ],
  ["P_CLOSE"],
  ["P_END", 7],
  ["POP"],
];
const knots = [
  [20, 15],
  [40, 25],
  [60, 10],
  [75, 19],
];
const openSpline = [
  ["P_MOVE", knots[0]],
  ["P_BSPLINE", knots.slice(1)],
  ["P_END", 2],
];
const loop = [
  ["P_MOVE", knots[0]],
  ["P_BSPLINE_CL", knots.slice(1)],
  ["P_END", 7],
];
const native = [
  ["MARKERS", 0, 1, 14],
  ["MOVE", [5, 5]],
  ["LINE", [42, 18]],
  ["MARKERS", 0, 0, 0],
  ["ELLIPSE", [12, 15], 7, 4],
  ["PUSH"],
  ["TRANSLATE", 110, 100],
  ["ROTATE", 256],
  ["WIDTH", 3],
  ["USE", 529, [0, 0], 24],
  ["POP"],
];
const groups = [curved, fitted, openSpline, loop, native];
const turn = writeObject({ kind: "turn", board: rootId, prev: rootId, groups });
assert.deepEqual(
  turn.doc.chunks.filter((c) => c.type === "D").map((c) => c.ops),
  groups,
);
// Compare per-mark board composition with the packaged receiver's complete drawing.
function paintPaths(ops) {
  const doc = {
    ...rows[0].doc,
    chunks: [rows[0].doc.chunks[0], { type: "D", cmode: 0, pass: 0, ops }],
  };
  const input = new TextEncoder().encode(JSON.stringify(doc));
  const p = core.scribe_in(input.length);
  new Uint8Array(core.memory.buffer, p, input.length).set(input);
  const out = core.scribe_encode(input.length);
  const bytes = new Uint8Array(
    core.memory.buffer,
    out + 4,
    new DataView(core.memory.buffer).getUint32(out, true),
  ).slice();
  core.scribe_extra(0);
  return (
    read(core.scribe_app_view, bytes, 0, 0).svg.match(/<path\b[^>]*>/g) || []
  );
}
const paperPaths = paintPaths([]).length;
const paint = (ops) => paintPaths(ops).slice(paperPaths);
const stacked = [...curved, ...native, ...fitted, ...loop, ...openSpline];
const direct = paint(stacked);
assert(direct.length >= 7);
assert.deepEqual(
  chunkMarks(stacked).flatMap((m) => paint([...m.prefix, m.op])),
  direct,
);
const vectorBoard = render([rows[0], turn]);
assert.equal(vectorBoard.marks.length, 7);
const vectorSnapshot = snapshotBody(vectorBoard, rootId);
assert.deepEqual(vectorSnapshot.sources, [turn.id]);
assert.deepEqual(vectorSnapshot.groups, groups);
// One hide of a path emission keeps all other paths and end markers in the snapshot.
const hide = writeObject({
  kind: "turn",
  board: rootId,
  prev: turn.id,
  experimental: true,
  hides: [{ id: turn.id, range: [4, 1] }],
});
const erased = snapshotBody(render([rows[0], turn, hide]), rootId);
assert.deepEqual(erased.sources, [turn.id, hide.id]);
assert.deepEqual(erased.groups, groups.slice(1));
const mixed = [...curved, ...openSpline];
assert.deepEqual(
  chunkMarks(mixed).map((m) => m.index),
  [4, 8],
);
assert(
  chunkMarks(mixed)[1].prefix.some((op) => op[0] === "P_END" && op[1] === 0),
);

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

// Handle reuse never transfers authorship, a host claim, or a sender designation.
const session = newSession();
const host = joinStation(session, "W1AW", 0);
const first = joinStation(session, "K2XYZ", 1_000);
const second = joinStation(session, "WA4XAB", 1_000);
const delegate = joinStation(session, "KA0XTT", 2_000);
assert.equal(snapshotSender(session).number, host);
const lease = (n) => station(session, n);
const former = lease(host);
assert(!designateSender(session, lease(first), lease(second), 2_000));
assert(designateSender(session, former, lease(delegate), 2_000));
assert.equal(snapshotSender(session).call, "KA0XTT");
assert.equal(joinStation(session, "K2XYZ", 59_999), first);
assert.equal(lease(first).joinedAt, 1_000);
hearStation(session, lease(second), 300_000);
const hostExpiry = 2_000 + silenceLimit;
assert.deepEqual(expireStations(session, hostExpiry - 1), []);
assert.deepEqual(expireStations(session, hostExpiry), [host, delegate]);
assert.equal(session.host, first); // equal join time uses admission order
assert.equal(snapshotSender(session).number, first);
assert(!designateSender(session, former, lease(second), hostExpiry));
assert(!designateSender(session, lease(first), former, hostExpiry));
assert.equal(joinStation(session, "W1QTH", hostExpiry + 1), host);
assert.equal(hearStation(session, former, hostExpiry + 2), undefined);
assert.equal(lease(host).lastHeard, hostExpiry + 1);
assert(!mayHide(lease(host).call, "W1AW", lease(session.host).call));
assert(mayHide("K2XYZ", "W1AW", lease(session.host).call));
assert(!mayHide(undefined, undefined, undefined));
assert(designateSender(session, lease(first), lease(second), hostExpiry + 2));
assert(designateSender(session, lease(first), null, hostExpiry + 3));
assert.equal(snapshotSender(session).number, first);
assert.deepEqual(
  presentStations(session).map((p) => p.call),
  ["K2XYZ", "WA4XAB", "W1QTH"],
);
expireStations(session, hostExpiry + silenceLimit + 3);
assert.equal(session.host, null);
assert.equal(snapshotSender(session), undefined);
assert.equal(
  joinStation(session, "WA4XAB", hostExpiry + silenceLimit + 4),
  host,
);
assert.equal(session.host, host);

// Replay today's receipts with the claimed host frozen at original observation.
// The same W1QTH control is valid only if W1QTH was host at that time.
const promoted = { ...rows[8], hostCall: "W1QTH" };
const promotedView = render(
  rows.map((r) => (r.id === promoted.id ? promoted : r)),
);
assert.equal(promotedView.status.get(promoted.id), "Hide applied · claimed");
assert.equal(
  full.status.get(promoted.id),
  "Hide requested by W1QTH, not applied",
);
assert.equal(
  snapshotBody(full, rootId).sources.filter((id) => id === promoted.id).length,
  1,
);
const mixedControl = writeObject({
  kind: "turn",
  board: rootId,
  prev: rows[9].id,
  experimental: true,
  hides: [
    { id: rows[1].id, range: [1, 1] },
    { id: rows[2].id, range: [0, 1] },
  ],
});
const mixedView = render([...rows, mixedControl]);
assert.match(
  mixedView.status.get(mixedControl.id),
  /Hide applied.*hide not applied/,
);
assert(snapshotBody(mixedView, rootId).sources.includes(mixedControl.id));
console.log(
  "Join claims, 10-minute expiry, host handoff, number reuse, snapshot sender fallback and hide audit passed.",
);

// Use the Exchanges session's files directly when their branch has landed.
// An explicit directory can also be supplied to verify a proposed trace.
const vectorDir = process.argv[2] || root + "/docs/research/shared-board";
if (process.argv[2] || existsSync(vectorDir + "/roster.json")) {
  const data = JSON.parse(readFileSync(vectorDir + "/session.json"));
  const trace = JSON.parse(
    readFileSync(vectorDir + "/" + data.authority_roster),
  );
  const roster = newSession();
  const leases = new Map();
  const catalog = new Map(
    [...data.objects, ...trace.objects].map((o) => [o.key, o]),
  );
  function receipt(object) {
    const bytes = Buffer.from(object.stream_hex, "hex");
    const info = read(core.scribe_refs, bytes, 1);
    assert.equal(info.digest.slice(0, 16), object.id8);
    const refs = info.entries.map((e) => ({
      id: e.target,
      rel: e.relation,
      range:
        e.selector_kind === 0 ? [object.hide.first, object.hide.count] : null,
    }));
    return {
      id: object.id8,
      hex: object.stream_hex,
      doc: read(core.scribe_doc, bytes),
      refs,
    };
  }
  const log = [receipt(data.board)];
  const hostControls = [];
  for (const event of trace.events) {
    const at = event.at * 1000;
    const gone = expireStations(roster, at);
    const source = {
      number: event.number,
      binding: leases.get(event.binding)?.binding,
    };
    switch (event.kind) {
      case "join": {
        const number = joinStation(
          roster,
          joinCall(receipt(event.message).doc),
          at,
        );
        assert.equal(number, event.assigned);
        leases.set(event.binding, station(roster, number));
        break;
      }
      case "inspect":
        assert.deepEqual(gone, event.gone);
        assert.equal(roster.host, event.host);
        assert.equal(snapshotSender(roster)?.number, event.sender);
        break;
      case "designate":
        assert.equal(
          designateSender(
            roster,
            source,
            leases.get(event.delegate_binding),
            at,
          ),
          event.expected !== "only host may designate",
        );
        if (event.sender_after)
          assert.equal(snapshotSender(roster).number, event.sender_after);
        break;
      case "snapshot":
        assert.equal(event.tip, data.prices.snapshot.id8);
        assert.equal(
          acceptSnapshotTurn(roster, source, at),
          event.expected === "accepted",
        );
        break;
      case "heard":
        assert.equal(
          !!hearStation(roster, source, at),
          event.expected !== "stale binding",
        );
        if (event.expected)
          assert.equal(
            station(roster, event.number).lastHeard,
            event.current_lease_last_heard * 1000,
          );
        break;
      case "op": {
        const author = hearStation(roster, source, at).call;
        const object = catalog.get(event.object);
        const hostCall = station(roster, roster.host).call;
        assert.equal(author, object.claimed_author);
        log.push({ ...receipt(object), author, hostCall, received: at });
        if (object.hide && author === hostCall) hostControls.push(object.id8);
        break;
      }
      default:
        assert.fail("Unknown roster event " + event.kind);
    }
  }
  const projection = project(log, trace.board, { experimental: true });
  const audit = snapshotBody(projection, trace.board);
  const byTime = (a, b) => a.at - b.at;
  assert.deepEqual(
    projection.rejections.sort(byTime),
    trace.expected_log.map((r) => ({ ...r, at: r.at * 1000 })),
  );
  assert.deepEqual(hostControls, trace.expected_host_hides);
  assert.deepEqual(
    snapshotBody(
      project(log.toReversed(), trace.board, { experimental: true }),
      trace.board,
    ),
    audit,
  );
  assert(trace.expected_log.every((r) => audit.sources.includes(r.object_id)));
  assert.deepEqual(
    Object.fromEntries(presentStations(roster).map((s) => [s.number, s.call])),
    trace.final_bindings,
  );
  for (const expected of [trace.former_binding, trace.new_binding]) {
    const member = leases.get(expected.binding);
    assert.deepEqual(
      [member.number, member.call, member.lastHeard],
      [expected.number, expected.call, expected.last_heard * 1000],
    );
  }
  console.log(
    "Matched #110's timed roster, snapshot turns, three rejected hides, original membership and reused number.",
  );
}
