// Receiver projection. Immutable input receipts may arrive in any order.
import relations from "./relations.json" with { type: "json" };

import ops from "./ops.json" with { type: "json" };

export const HIDE = relations.hide;
export function mayHide(author, targetAuthor, hostCall) {
  return (
    !!author &&
    !!targetAuthor &&
    (author === targetAuthor || author === hostCall)
  );
}
export const drawTypes = new Set(ops.paint);
export const boardOps = new Set([...ops.paint, ...ops.state]);
const compare = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
export const drawingOps = (row) =>
  row.doc.chunks.filter((c) => c.type === "D").flatMap((c) => c.ops);
const ref = (row, rel) => row.refs.find((r) => r.rel === rel)?.id;

// Preserve the V1 pen and path state while silencing an earlier paint operation.
function withoutPaint(op) {
  switch (op[0]) {
    case "P_END":
      return ["P_END", 0];
    case "POLYGON":
    case "POLYLINE":
      return op[1].length ? ["MOVE", op[1].at(-1)] : op;
    case "USE":
      return ["MOVE", op[2]];
    default:
      return ["MOVE", op[1]];
  }
}

export function chunkMarks(ops, first = 0) {
  const marks = [],
    prefix = [];
  for (const [i, op] of ops.entries()) {
    if (drawTypes.has(op[0])) {
      if (op[0] !== "P_END" || op[1] & 3)
        marks.push({ op, index: first + i, prefix: prefix.slice() });
      prefix.push(withoutPaint(op));
    } else prefix.push(op);
  }
  return marks;
}

export function snapshotBody(projection, board, clear = false) {
  const sources = [],
    groups = [];
  if (!clear)
    for (const row of projection.ordered) {
      if (row.id !== board) sources.push(row.id);
      else {
        const prior = row.refs.filter((r) => r.rel === 1).map((r) => r.id);
        if (prior.length) sources.push(...prior);
        else if (drawingOps(row).some((op) => drawTypes.has(op[0])))
          sources.push(row.id);
      }
      let index = 0;
      for (const chunk of row.doc.chunks.filter((c) => c.type === "D")) {
        let painted = false;
        const ops = chunk.ops.map((op) => {
          const hidden = projection.hidden.get(row.id)?.has(index);
          index++;
          if (!drawTypes.has(op[0])) return op;
          if (hidden) return withoutPaint(op);
          if (op[0] !== "P_END" || op[1] & 3) painted = true;
          return op;
        });
        if (painted) groups.push(ops);
      }
    }
  return { kind: clear ? "clear" : "snapshot", board, sources, groups };
}

export function project(rows, board, { experimental = false } = {}) {
  const byId = new Map(),
    conflicts = new Set(),
    gaps = new Set(),
    status = new Map();
  for (const row of rows) {
    const old = byId.get(row.id);
    if (
      old &&
      (old.hex !== row.hex ||
        old.author !== row.author ||
        old.hostCall !== row.hostCall)
    )
      conflicts.add(row.id);
    else byId.set(row.id, row);
  }
  const provisional = new Set();
  const depth = new Map(),
    visiting = new Set();
  function findDepth(id) {
    if (depth.has(id)) return depth.get(id);
    if (visiting.has(id) || conflicts.has(id)) return null;
    const row = byId.get(id);
    if (!row) {
      gaps.add(id);
      return null;
    }
    if (id === board)
      return row.doc.chunks.some((c) => c.type === "H") ? 0 : null;
    const parent = ref(row, 0);
    if (ref(row, 2) !== board || !parent) return null;
    visiting.add(id);
    const missing = !byId.has(parent);
    if (missing) gaps.add(parent);
    const d = missing ? 1 : findDepth(parent);
    if (missing || provisional.has(parent)) provisional.add(id);
    visiting.delete(id);
    const result = d === null ? null : d + 1;
    depth.set(id, result);
    return result;
  }
  findDepth(board);
  const candidates = [...byId.values()].filter(
    (r) => r.id === board || ref(r, 2) === board,
  );
  const opCount = candidates.reduce(
    (count, row) =>
      count +
      (row.id === board
        ? 0
        : Math.max(
            1,
            drawingOps(row).filter((op) => drawTypes.has(op[0])).length +
              row.refs.filter((r) => r.rel === HIDE).length,
          )),
    0,
  );
  const overflow = opCount > 256;
  // Check the cap before walking reply dependencies. Only the last admitted
  // epoch root is safe to draw while the operator selects a new snapshot.
  const ordered = (
    overflow ? candidates.filter((r) => r.id === board) : candidates
  )
    .filter((r) => findDepth(r.id) !== null)
    .sort((a, b) => findDepth(a.id) - findDepth(b.id) || compare(a.id, b.id));
  const rank = new Map(ordered.map((r, i) => [r.id, i]));
  // Within an object, address its D operations first, then its REF hide entries.
  const denied = new Map();
  const controls = new Map(),
    hidden = new Map();
  for (const r of ordered) {
    const targets = r.refs.filter((e) => e.rel === HIDE);
    if (!targets.length) continue;
    const edges = [];
    controls.set(r.id, edges);
    for (const [index, t] of targets.entries()) {
      const target = byId.get(t.id);
      if (!target) {
        gaps.add(t.id);
        status.set(r.id, "Target missing");
        continue;
      }
      if (!rank.has(t.id)) {
        status.set(r.id, "Target unresolved");
        continue;
      }
      if (
        !r.author ||
        !target.author ||
        (r.rosterIncomplete && r.author !== target.author)
      ) {
        status.set(r.id, "Waiting for original author binding");
        continue;
      }
      if (!mayHide(r.author, target.author, r.hostCall)) {
        if (!denied.has(r.id)) denied.set(r.id, []);
        if (!denied.get(r.id).includes(t.id)) denied.get(r.id).push(t.id);
        status.set(r.id, `Hide requested by ${r.author}, not applied`);
        continue;
      }
      if (!experimental) {
        status.set(r.id, "Proposed hide · off");
        continue;
      }
      const [first, count] = t.range || [];
      const drawCount = drawingOps(target).length;
      const slots =
        drawCount + target.refs.filter((r) => r.rel === HIDE).length;
      if (
        !Number.isInteger(first) ||
        first < 0 ||
        !Number.isInteger(count) ||
        count < 1 ||
        first + count > slots
      ) {
        status.set(r.id, "Selector out of range");
        continue;
      }
      edges.push({
        id: t.id,
        first,
        end: first + count,
        drawCount,
        slot: r.id + "/" + (drawingOps(r).length + index),
      });
    }
  }
  const cancellers = new Map();
  for (const edges of controls.values())
    for (const edge of edges)
      for (let n = Math.max(edge.drawCount, edge.first); n < edge.end; n++) {
        const targetSlot = edge.id + "/" + n;
        if (!cancellers.has(targetSlot)) cancellers.set(targetSlot, []);
        cancellers.get(targetSlot).push(edge.slot);
      }
  const active = new Map();
  function enabled(slot, path = new Set()) {
    if (active.has(slot)) return active.get(slot);
    if (path.has(slot)) return null;
    path.add(slot);
    const blocking = (cancellers.get(slot) || []).map((s) => enabled(s, path));
    path.delete(slot);
    const result = blocking.includes(true)
      ? false
      : blocking.includes(null)
        ? null
        : true;
    if (result !== null) active.set(slot, result);
    return result;
  }
  for (const [id, edges] of controls) {
    if (!edges.length) continue;
    const applied = edges.filter((e) => enabled(e.slot) === true);
    if (!applied.length) {
      status.set(
        id,
        edges.some((e) => enabled(e.slot) === null)
          ? "Cyclic control unresolved"
          : "Hide withdrawn",
      );
      continue;
    }
    status.set(
      id,
      applied.some((e) => e.end > e.drawCount)
        ? "Un-hide applied · claimed"
        : "Hide applied · claimed",
    );
    for (const e of applied) {
      if (e.first >= e.drawCount) continue;
      if (!hidden.has(e.id)) hidden.set(e.id, new Set());
      for (let n = e.first; n < Math.min(e.end, e.drawCount); n++)
        hidden.get(e.id).add(n);
    }
  }
  for (const [id, targets] of denied) {
    if (controls.get(id).length)
      status.set(
        id,
        status.get(id) + " · hide not applied to " + targets.join(", "),
      );
  }
  const marks = [];
  for (const row of ordered) {
    let i = 0;
    for (const c of row.doc.chunks.filter((c) => c.type === "D")) {
      for (const mark of chunkMarks(c.ops, i)) {
        marks.push({
          ...mark,
          row,
          author: row.author,
          hidden: hidden.get(row.id)?.has(mark.index) ?? false,
        });
      }
      i += c.ops.length;
    }
    if (!status.has(row.id))
      status.set(row.id, hidden.has(row.id) ? "Hidden range" : "Frozen");
  }
  const pending = candidates
    .filter((r) => !rank.has(r.id))
    .sort((a, b) => compare(a.id, b.id));
  for (const row of pending)
    status.set(
      row.id,
      overflow
        ? "Epoch cap reached"
        : conflicts.has(row.id)
          ? "Ambiguous ID or author"
          : "Waiting for parent",
    );
  return {
    ordered,
    rejections: [...denied].flatMap(([id, targets]) =>
      targets.map((target) => ({
        at: byId.get(id).originObserved ?? byId.get(id).received,
        issuer: byId.get(id).author,
        object_id: id,
        target_id: target,
        reason: "sender was neither author nor board host",
      })),
    ),
    depth,
    provisional,
    hidden,
    pending,
    marks,
    status,
    gaps: [...gaps].sort(),
    partial: !!(gaps.size || pending.length),
    opCount,
    overflow,
  };
}

export function estimate(
  bytes,
  mode,
  payloadRate,
  sessionIdDue = false,
  linkBurstBytes = 512,
  idSeconds = 2.5,
) {
  if (!bytes) return { opaque: 0, bursts: 0, time: "0 s", note: "Empty draft" };
  const opaque = bytes + (mode === "p2p" ? 34 : 0);
  if (mode === "p2p")
    return {
      opaque,
      bursts: Math.ceil(opaque / linkBurstBytes),
      time:
        payloadRate > 0
          ? ((opaque * 8) / payloadRate).toFixed(1) + " s DATA"
          : "ETA unknown",
      note: sessionIdDue
        ? `Session ID due · +${idSeconds.toFixed(1)} s once`
        : "Session ID current · +0 s this turn",
    };
  const bursts = Math.ceil(opaque / 112);
  return {
    opaque,
    bursts,
    time: (bursts * 22.5).toFixed(1) + " s DATA + ID",
    note:
      bursts > 1
        ? `${opaque - 112} B over one burst · needs another grant`
        : `${112 - opaque} B left in one burst`,
  };
}
