import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { clone, hitStack, blankDoc, span } from "../../../web/model.js";
import {
  DocumentSession,
  remove,
  transform,
  signatureWarning,
} from "./document-session.mjs";
import { codecs, pages } from "./codecs.mjs";
import { symbol75, witnesses } from "./witnesses.mjs";

const commands = {
  move: ["TRANSLATE", 11, 7],
  resize: ["SCALE", 288, 304],
  rotate: ["ROTATE", 64],
  restyle: ["ALPHA", 96],
};
const names =
  "LINE POLYLINE POLYGON RECT RRECT CIRCLE ELLIPSE ARC PIE CLIP CLIPRECT P_END TEXT FIELD TABLE TEXTPATH QR CHART MAPVIEW GEOPATH GEOMARK GROUNDTRACK SCHEM PUSH USE REPEAT OBJ M3_DRAW LINK IMAGE XOP MWPT MROUTE MTRACK MAREA MRINGS MLINE MRAY MGRID MSCALE MNORTH MLEGEND MCOORD MTEXT MDECL MLAYER".split(
    " ",
  );
const samples = witnesses();
function digest(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}
function bytesEqual(a, b) {
  assert.deepEqual(Buffer.from(a), Buffer.from(b));
}
function findRange(list, index) {
  const name = list[index][0];
  if (name === "OBJ") {
    const last = list.findIndex((op, i) => i > index && op[0] === "OBJ_END");
    return [index, last < 0 ? index + 1 : last + 1];
  }
  if (["P_END", "CLIP", "TEXTPATH"].includes(name)) {
    let first = index;
    while (
      first > 0 &&
      list[first - 1][0].startsWith("P_") &&
      list[first - 1][0] !== "P_END"
    )
      first--;
    return [first, name === "CLIP" ? list.length : index + 1];
  }
  if (name === "CLIPRECT") return [index, list.length];
  return span(list, index);
}
function scopedCase(name) {
  const item = samples.get(name);
  const doc = codecs.Pages.decode(item.bytes);
  const [ci, , oi] = item.path;
  const chunk = doc.chunks[ci],
    [start, end] = findRange(chunk.ops, oi);
  const ops = chunk.ops.slice(start, end);
  chunk.ops.splice(start, end - start, ["PUSH"], ...ops, ["POP"]);
  if (chunk.type === "T") {
    const updated = codecs.Pages.decode(
      codecs.Pages.encode({ ...doc, chunks: [chunk] }),
    ).chunks[0].tcrc;
    for (const f of doc.chunks)
      if (f.type === "F" && f.tid === chunk.tid && f.tcrc === chunk.tcrc)
        f.tcrc = updated;
    chunk.tcrc = updated;
  }
  return { bytes: codecs.Pages.encode(doc), id: `c${ci}.o${start}`, ci, start };
}

const results = {};
for (const [host, codec] of Object.entries(codecs)) {
  const reader = host === "App" ? codecs.Pages : codecs.App;
  let edits = 0;
  const visibleChanges = {};
  for (const name of names) {
    const { id, ci, start, bytes } = scopedCase(name);
    for (const [command, param] of [
      ...Object.entries(commands),
      ["delete", null],
    ]) {
      const s = new DocumentSession(codec, bytes);
      s.select(id);
      const expected = clone(s.model);
      const ops = expected.chunks[ci].ops;
      const [a, b] = span(ops, start);
      const original = ops.slice(a, b);
      if (param) ops.splice(a, b - a, ["PUSH"], param, ...original, ["POP"]);
      else ops.splice(a, b - a);
      let applied;
      try {
        applied = s.command(param ? (t) => transform(t, param) : remove);
      } catch (err) {
        throw Error(host + " " + name + " " + command, { cause: err });
      }
      assert.equal(applied, true, name + " " + command);
      const persisted = s.encode(),
        reopened = new DocumentSession(reader, persisted);
      if (host === "Pages") {
        const picture = (raw) => {
          const view = JSON.parse(pages.receiver(raw, 0));
          const frame = pages.render(raw);
          try {
            return JSON.stringify([
              digest(frame.rgba),
              view.links,
              view.components,
            ]);
          } finally {
            frame.free();
          }
        };
        (visibleChanges[name] ??= []).push(
          picture(persisted) !== picture(bytes),
        );
      }
      if (ops && expected.chunks[ci].type === "T") {
        const t = expected.chunks[ci];
        const checksum = reader.decode(
          reader.encode({ ...expected, chunks: [t] }),
        ).chunks[0].tcrc;
        for (const f of expected.chunks)
          if (f.type === "F" && f.tid === t.tid && f.tcrc === t.tcrc)
            f.tcrc = checksum;
        t.tcrc = checksum;
      }
      const canonical = reader.decode(reader.encode(expected));
      assert.deepEqual(
        reopened.model.chunks,
        canonical.chunks,
        host + " " + name + " " + command,
      );
      bytesEqual(reopened.encode(), persisted);
      assert.equal(s.undo(), true);
      bytesEqual(s.encode(), bytes);
      assert.equal(s.selection, id);
      assert.equal(s.redo(), true);
      bytesEqual(s.encode(), persisted);
      bytesEqual(s.original(), bytes);
      edits++;
    }
  }
  // The exact Pages-made instance, including its local origin and S chunk.
  const original = codec.encode(symbol75());
  assert.equal(original.length, 75);
  assert.equal(
    digest(original),
    "1caa003aefc8d7fedff57f282fdbd3825b2385e74c8a8b87fda94fd8a8fa1437",
  );
  const s = new DocumentSession(codec, original);
  const hits = hitStack(s.model, 224, 176, new Set());
  assert.ok(hits.includes("c2.o0"));
  s.select("c2.o0");
  for (const param of Object.values(commands))
    assert.ok(s.command((t) => transform(t, param)));
  const moved = s.encode();
  assert.notEqual(pages.svg(original), pages.svg(moved));
  assert.deepEqual(reader.decode(moved).chunks[1], s.model.chunks[1]);
  assert.ok(s.command(remove));
  assert.equal(reader.decode(s.encode()).chunks[2].ops.length, 0);
  assert.ok(s.undo());
  bytesEqual(s.encode(), moved);
  // Inert private payload, unknown extension op and unknown ancillary frame
  // survive a neighbouring edit, including a private op in the edited D frame.
  const mixed = blankDoc();
  mixed.chunks[1].ops = [
    ["PRIV_F4", { $hex: "123400ff" }],
    ["RECT", [20, 20], 32, 16],
    ["XOP", 111, { $hex: "bead00" }],
  ];
  mixed.chunks.push(
    { type: "z", cmode: 0, data: { $hex: "00fdab" } },
    { type: "x", ext_id: 111, cmode: 0, data: { $hex: "a1b2c3" } },
  );
  const opaque = codec.encode(mixed),
    keep = new DocumentSession(codec, opaque);
  keep.select("c1.o1");
  assert.ok(keep.command((t) => transform(t, commands.move)));
  const changed = reader.decode(keep.encode());
  assert.deepEqual(
    changed.chunks[1].ops.filter((op) => ["PRIV_F4", "XOP"].includes(op[0])),
    [mixed.chunks[1].ops[0], mixed.chunks[1].ops[2]],
  );
  // Compare original tail bytes even when a host omits the ancillary frame from its semantic tree.
  const tail = codec
    .account(opaque)
    .chunks.slice(-2)
    .reduce((n, c) => n + c.bytes, 0);
  bytesEqual(keep.encode().slice(-tail), opaque.slice(-tail));
  const vectors = JSON.parse(readFileSync("spec/vectors/vectors.json", "utf8"));
  const signed = Buffer.from(
    vectors.find((v) => v.name === "signed").hex,
    "hex",
  );
  const signedSession = new DocumentSession(codec, signed);
  const ci = signedSession.model.chunks.findIndex((c) => c.type === "D");
  signedSession.select(`c${ci}.o0`);
  let warnings = 0;
  function answer(ok) {
    return (message) => {
      warnings++;
      assert.equal(message, signatureWarning);
      bytesEqual(signedSession.encode(), signed);
      return ok;
    };
  }
  assert.equal(
    signedSession.command((t) => transform(t, commands.move), answer(false)),
    false,
  );
  bytesEqual(signedSession.encode(), signed);
  assert.equal(signedSession.undo(), false);
  assert.ok(
    signedSession.command((t) => transform(t, commands.move), answer(true)),
  );
  assert.equal(warnings, 2);
  assert.equal(
    reader
      .decode(signedSession.encode())
      .chunks.some((c) => c.ops?.some((o) => o[0] === "SIG")),
    false,
  );
  bytesEqual(signedSession.original(), signed);
  signedSession.undo();
  bytesEqual(signedSession.encode(), signed);
  results[host] = {
    visibleChanges,
    types: names.length,
    edits,
    symbol75: true,
    opaqueNeighbours: true,
    signedCancelConfirmUndo: true,
  };
}

// Native geometry of each 3D primitive and of a placed/repeated assembly.
// A receiver comparison catches a no-op even when the wire fields changed.
const geometries = [
  [
    "M3_LATHE",
    1,
    9,
    3,
    5,
    [
      [2, 0],
      [10, 4],
      [5, 18],
    ],
  ],
  [
    "M3_EXTRUDE",
    1,
    8,
    0,
    5,
    [
      [0, 0],
      [18, 0],
      [6, 14],
    ],
  ],
  [
    "M3_MESH",
    1,
    5,
    [
      [0, 0, 0],
      [20, 2, 0],
      [4, 17, 5],
      [2, 5, 16],
    ],
    [
      [0, 2, 1],
      [0, 1, 3],
      [1, 2, 3],
      [2, 0, 3],
    ],
  ],
  [
    "M3_WIRE",
    1,
    5,
    3,
    [
      [
        [0, 0, 0],
        [18, 4, 0],
        [7, 24, 5],
      ],
    ],
  ],
];
// A projected 3D drawing has its own placement in V1. 2D canvas state does
// not position or rotate it in the receiver.
function editProjection(target, doc, kind) {
  const draw = target.op;
  if (draw[0] !== "M3_DRAW") throw Error("Select a 3D projection.");
  if (kind === "move") {
    draw[2][0] += 11;
    draw[2][1] += 7;
    return;
  }
  if (kind === "resize") {
    draw[3] = Math.round(draw[3] * 1.5);
    return;
  }
  if (kind === "restyle") {
    draw[4] ^= 1;
    return;
  }
  if (kind === "rotate") {
    const ids = new Set();
    function visit(ops) {
      for (const op of ops || []) {
        if (
          op[0].startsWith("M3_") &&
          !["M3_CAMERA", "M3_LIGHT"].includes(op[0])
        )
          ids.add(op[1]);
        if (op[0] === "M3_PLACE" || op[0] === "M3_REPEAT") ids.add(op[2]);
        if (op[0] === "SYMDEF") visit(op[2]);
        if (op[0] === "REPEAT") visit(op[5]);
      }
    }
    for (const chunk of doc.chunks) visit(chunk.ops);
    let group = 1;
    while (ids.has(group)) group++;
    const placement = [
      "M3_PLACE",
      group,
      draw[1],
      0,
      0,
      0,
      0,
      0,
      96,
      256,
      0,
      0,
    ];
    target.list.splice(target.index, 0, placement);
    draw[1] = group;
    // Keep the projection selected when its private placement is inserted.
    return target.id.replace(
      /([ob])(\d+)$/,
      (_, prefix, n) => prefix + (Number(n) + 1),
    );
  }
  throw Error("Unknown projection edit.");
}

for (const [host, codec] of Object.entries(codecs)) {
  const other = host === "Pages" ? codecs.App : codecs.Pages;
  for (const prim of geometries) {
    const d = blankDoc(180, 150);
    d.chunks[0].bg = 2;
    d.chunks[1].ops = [
      prim,
      ["M3_PLACE", 2, 1, 0, 0, 0, 0, 0, 0, 256, 0, 0],
      ["M3_REPEAT", 3, 2, 2, 18, 4, 0, 0, 0, 0, 0],
      ["M3_DRAW", 3, [64, 64], 32, 3],
    ];
    const raw = codec.encode(d),
      initial = pages.svg(raw);
    for (const kind of ["move", "resize", "rotate", "restyle", "delete"]) {
      const s = new DocumentSession(codec, raw);
      s.select("c1.o3");
      assert.ok(
        s.command(
          kind === "delete" ? remove : (t, doc) => editProjection(t, doc, kind),
        ),
      );
      const saved = s.encode();
      bytesEqual(new DocumentSession(other, saved).encode(), saved);
      const draw = other
        .decode(saved)
        .chunks[1].ops.find((op) => op[0] === "M3_DRAW");
      if (kind === "delete") assert.equal(draw, undefined);
      else if (kind === "move") assert.deepEqual(draw[2], [75, 71]);
      else if (kind === "resize") assert.equal(draw[3], 48);
      else if (kind === "rotate")
        assert.equal(other.decode(saved).chunks[1].ops.at(-2)[8], 96);
      else assert.equal(draw[4], 2);
      if (kind === "restyle" && prim[0] === "M3_WIRE") {
        const wire = new DocumentSession(codec, raw);
        wire.select("c1.o0");
        wire.command((t) => {
          t.op[2] = 13;
          t.op[3] = 9;
        });
        assert.equal(other.decode(wire.encode()).chunks[1].ops[0][3], 9);
        assert.notEqual(pages.svg(wire.encode()), initial);
      }
      if (kind !== "restyle" || prim[0] !== "M3_WIRE")
        assert.notEqual(pages.svg(saved), initial, prim[0] + " " + kind);
    }
  }
}

for (const [host, codec] of Object.entries(codecs)) {
  for (const mode of [1, 2]) {
    const path = new URL(
      "./fixtures/compression-" + mode + ".hex",
      import.meta.url,
    );
    const fixture = Buffer.from(readFileSync(path, "utf8").trim(), "hex");
    const envelope = codec.account(fixture);
    const start = envelope.header_bytes + envelope.chunks[0].bytes;
    // The fixture ends with legacy META. Keep a compressed artwork frame after it as well.
    const artwork = fixture.subarray(start, start + envelope.chunks[1].bytes);
    const bytes = Buffer.concat([fixture, artwork]);
    const session = new DocumentSession(codec, bytes);
    assert.equal(session.model.chunks[1].cmode, mode);
    session.select("c1.o0");
    assert.ok(session.command((t) => transform(t, commands.move)));
    const saved = session.encode(),
      other = host === "App" ? codecs.Pages : codecs.App;
    assert.equal(other.decode(saved).chunks[1].cmode, 0);
    assert.deepEqual(other.decode(saved).chunks[1].ops[1], commands.move);
    bytesEqual(saved.slice(0, start), bytes.slice(0, start));
    assert.ok(!other.decode(saved).chunks.some(c => c.ops?.some(op => op[0] === "META")));
    bytesEqual(saved.slice(-artwork.length), artwork);
    assert.ok(session.undo());
    bytesEqual(session.encode(), bytes);
  }
  results[host].compressionModes = [1, 2];
  results[host].nativeProjectionEdits = geometries.length * 5;
}
// IMAGE owns its raster bytes. LINK owns an action and hit area, with no paint field in V1.
for (const [host, codec] of Object.entries(codecs)) {
  const other = host === "Pages" ? codecs.App : codecs.Pages;
  const d = blankDoc(160, 120);
  const png = readFileSync(
    new URL("./fixtures/paint.png", import.meta.url),
  ).toString("hex");
  const bright = readFileSync(
    new URL("./fixtures/bright.png", import.meta.url),
  ).toString("hex");
  d.chunks[1].ops = [["IMAGE", [20, 20], 48, 48, 1, { $hex: png }]];
  const raw = codec.encode(d),
    s = new DocumentSession(codec, raw);
  s.select("c1.o0");
  s.command((t) => {
    t.op[5] = { $hex: bright };
  });
  assert.equal(other.decode(s.encode()).chunks[1].ops[0][5].$hex, bright);
  const frameHash = (b) => {
    const f = pages.render(b);
    try {
      return digest(f.rgba);
    } finally {
      f.free();
    }
  };
  assert.notEqual(frameHash(raw), frameHash(s.encode()));
  for (const [kind, param] of [
    ...Object.entries(commands).filter(([k]) => k !== "restyle"),
    ["delete", null],
  ]) {
    const item = new DocumentSession(codec, raw);
    item.select("c1.o0");
    item.command(param ? (t) => transform(t, param) : remove);
    assert.notEqual(
      frameHash(raw),
      frameHash(item.encode()),
      "embedded IMAGE " + kind,
    );
    bytesEqual(
      new DocumentSession(other, item.encode()).encode(),
      item.encode(),
    );
  }
  // A deliberately visible link style uses an ordinary V1 outline in the same scope.
  const hotspot = blankDoc(160, 120);
  hotspot.chunks[1].ops = [["LINK", [20, 20], 48, 32, 1, "0"]];
  const baseLink = codec.encode(hotspot),
    linkSession = new DocumentSession(codec, baseLink);
  linkSession.select("c1.o0");
  linkSession.command((t) => {
    const [, p, w, h] = t.op;
    t.list.splice(
      t.index,
      1,
      ["PUSH"],
      ["STROKE", 5],
      ["WIDTH", 4],
      ["RECT", p, w, h],
      t.op,
      ["POP"],
    );
  });
  assert.deepEqual(
    JSON.parse(pages.receiver(linkSession.encode(), 0)).links,
    JSON.parse(pages.receiver(baseLink, 0)).links,
  );
  assert.notEqual(frameHash(linkSession.encode()), frameHash(baseLink));
  assert.ok(
    other
      .decode(linkSession.encode())
      .chunks[1].ops.some((o) => o[0] === "LINK"),
  );
  const layer = blankDoc(344, 256);
  layer.chunks[1].ops = [
    ["MAPVIEW", [8, 8], 300, 224, 8500000, -17000000, -8500000, 17000000, 0, 0],
    ["MLAYER", 1, 0, 0],
  ];
  const baseLayer = codec.encode(layer);
  for (const [kind, param] of [...Object.entries(commands), ["delete", null]]) {
    const item = new DocumentSession(codec, baseLayer);
    item.select("c1.o1");
    item.command(param ? (t) => transform(t, param) : remove);
    assert.notEqual(
      frameHash(baseLayer),
      frameHash(item.encode()),
      "bundled land layer " + kind,
    );
    bytesEqual(
      new DocumentSession(other, item.encode()).encode(),
      item.encode(),
    );
  }
  // Also select raw imported primitives directly, with no preparatory PUSH block.
  for (const name of names.filter((n) => n !== "M3_DRAW")) {
    const item = samples.get(name),
      s = new DocumentSession(codec, item.bytes);
    const [ci, , oi] = item.path;
    s.select("c" + ci + ".o" + oi);
    for (const [kind, param] of [
      ...Object.entries(commands),
      ["delete", null],
    ]) {
      assert.ok(
        s.command(param ? (t) => transform(t, param) : remove),
        name + " " + kind,
      );
      assert.deepEqual(other.decode(s.encode()).chunks, s.model.chunks);
      assert.ok(s.undo());
      bytesEqual(s.encode(), item.bytes);
    }
  }
  results[host].directEdits = (names.length - 1) * 5;
  results[host].imageRestyle = true;
  results[host].visibleLinkStyle = true;
  results[host].bundledLandLayer = true;
}
// Edit the shared definition behind two instances. Both views must follow it.
for (const [host, codec] of Object.entries(codecs)) {
  const other = host === "App" ? codecs.Pages : codecs.App;
  const doc = symbol75();
  const ops = doc.chunks[2].ops;
  const second = clone(ops);
  second.find((op) => op[0] === "TRANSLATE")[1] += 180;
  ops.push(...second);
  const bytes = codec.encode(doc);
  const base = pages.svg(bytes);
  for (const [kind, state] of [...Object.entries(commands), ["delete", null]]) {
    const session = new DocumentSession(codec, bytes);
    session.select("c1.o0");
    const uses = clone(session.model.chunks[2].ops);
    session.command((target, draft) => {
      if (kind === "delete") {
        // The caller explicitly requests removal of this definition and both uses.
        draft.chunks[2].ops = [];
        return remove(target);
      }
      target.op[2] = [["PUSH"], state, ...target.op[2], ["POP"]];
    });
    const reloaded = other.decode(session.encode());
    assert.notEqual(pages.svg(session.encode()), base);
    if (kind === "delete") {
      assert.deepEqual(reloaded.chunks[1].ops, []);
      assert.deepEqual(reloaded.chunks[2].ops, []);
    } else {
      assert.deepEqual(reloaded.chunks[1].ops[0][2][1], state);
      assert.deepEqual(reloaded.chunks[2].ops, uses);
      assert.equal(uses.filter((o) => o[0] === "USE").length, 2);
    }
    session.undo();
    bytesEqual(session.encode(), bytes);
  }
  results[host].sharedDefinitionEdits = 5;
}
console.log(JSON.stringify(results, null, 2));
