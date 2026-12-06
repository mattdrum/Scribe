import { openEngine, unhex } from "./core.mjs";
import { checkInputSize } from "./receive-input.mjs";
import {
  project,
  boardOps,
  chunkMarks,
  snapshotBody,
  roster,
  estimate,
  HIDE,
} from "./model.mjs";

const $ = (id) => document.getElementById(id);
$("hide-relation").textContent = "(relation " + HIDE + ")";
const engine = await openEngine();
const samples = await (await fetch("./samples")).json();
const cache = new Map(),
  fixtures = {},
  key = "scribe.board.replay.1";
const tools = ["Arrow", "Circle", "Note", "Rectangle", "Route", "Move draft"];
const glyphs = ["◆", "●", "▲", "■", "✚"];
const colors = ["#804071", "#126250", "#8a4d13", "#245892", "#713d34"];
const nightColors = ["#e6add9", "#9de4b9", "#ffd08e", "#a9c9fc", "#f4ac9f"];
const safeText = (tag, text) =>
  Object.assign(document.createElement(tag), { textContent: text });
const sourceFile = (row) =>
  Object.fromEntries(
    ["id", "hex", "refs", "author", "label", "received"].map((k) => [
      k,
      row[k],
    ]),
  );
function admit(r) {
  const k = r.hex + "|" + r.author;
  if (!cache.has(k)) cache.set(k, engine.admit(r));
  return { ...cache.get(k), received: r.received, label: r.label };
}
async function write(body) {
  const r = await fetch("./write", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok)
    throw Error("The reference writer declined this object or its size.");
  return r.json();
}
function fresh(mode) {
  const rows = samples[mode];
  return {
    rows,
    board: rows[0].id,
    edits: [],
    actor: "K2XYZ",
    remote: false,
    heard: true,
    requested: [],
    experiment: false,
    ghost: false,
    late: false,
    rateBytes: 240,
    rateWindow: 6,
    idDue: false,
  };
}
let saved;
try {
  saved = JSON.parse(localStorage.getItem(key));
} catch {
  /* fresh replay */
}
let mode = saved?.mode === "net" ? "net" : "p2p",
  states = saved?.states || { p2p: fresh("p2p"), net: fresh("net") };
let s = states[mode],
  selection = "Arrow",
  projection,
  version = 0,
  latest = null,
  busy = false,
  draftSession;
const localColor = (who) =>
  (document.body.classList.contains("night") ? nightColors : colors)[
    roster.indexOf(who)
  ] || "#777";
document.body.classList.toggle("night", saved?.night === true);
function persist() {
  localStorage.setItem(
    key,
    JSON.stringify({
      mode,
      states,
      night: document.body.classList.contains("night"),
    }),
  );
}
function message(t) {
  $("status").textContent = t;
}
function proj(rows = s.rows, board = s.board, flag = s.experiment) {
  return project(rows.map(admit), board, {
    experimental: flag,
    moderators: mode === "net" ? ["W1AW"] : [],
  });
}
for (const m of ["p2p", "net"]) {
  const all = samples[m],
    id = all[0].id;
  const p = project(all.map(admit), id, {
    experimental: true,
    moderators: m === "net" ? ["W1AW"] : [],
  });
  const snap = await write(snapshotBody(p, id));
  fixtures[m] = new Map(
    [
      ...all,
      {
        ...snap,
        author: m === "net" ? "W1AW" : "K2XYZ",
        label: "Epoch snapshot",
        received: 0,
      },
    ].map((r) => [r.id, r]),
  );
  fixtures[m].snapshot = snap.id;
}
function author() {
  return mode === "p2p" ? "K2XYZ" : s.actor;
}
function paint(m, draft = false) {
  const src = admit(samples[mode][0]).doc,
    model = {
      ...src,
      chunks: [src.chunks[0], { type: "D", pass: 0, ops: [...m.prefix, m.op] }],
    };
  const svg = new DOMParser().parseFromString(
    engine.svg(model),
    "image/svg+xml",
  ).documentElement;
  // The renderer paints two background elements for a white root. Keep the actual mark nodes.
  svg.querySelector('rect[width="100%"]')?.remove();
  svg.querySelector('path[d="M0 0L640 0L640 360L0 360Z"]')?.remove();
  const color = localColor(m.author);
  svg.querySelectorAll("[stroke]").forEach((el) => {
    if (el.getAttribute("stroke") !== "none") {
      el.setAttribute("stroke", color);
    }
  });
  svg.querySelectorAll("[fill]").forEach((el) => {
    if (el.getAttribute("fill") !== "none") el.setAttribute("fill", color);
  });
  if (m.hidden || draft) {
    svg.style.opacity = m.hidden ? "0.45" : "0.8";
    if (m.op[0] !== "TEXT")
      svg
        .querySelectorAll("path")
        .forEach((el) =>
          el.setAttribute("stroke-dasharray", m.hidden ? "3 5" : "7 4"),
        );
  }
  const ns = svg.namespaceURI,
    label = document.createElementNS(ns, "text");
  $("ink").append(svg);
  const box = svg.getBBox();
  label.setAttribute("x", Math.max(6, Math.min(555, box.x + 4)));
  label.setAttribute("y", Math.max(15, Math.min(347, box.y + box.height + 14)));
  label.setAttribute("font-family", "sans-serif");
  label.setAttribute("font-size", "11");
  label.setAttribute("fill", color);
  label.textContent =
    (m.author || "Source unknown") +
    (draft ? " · draft" : m.hidden ? " · hidden" : "");
  svg.append(label);
}
function draftGroups() {
  const groups = [];
  let pending = [];
  for (const edit of s.edits) {
    if (edit.groups) {
      if (pending.length) groups.push(pending);
      pending = [];
      groups.push(...edit.groups);
    } else {
      const ops = edit.bundle || (edit.op ? [edit.op] : []);
      // The board's pointer gesture stores its first point explicitly; old saved bundles do too.
      if (ops[0]?.[0] === "POLYLINE") {
        const [, points] = ops[0];
        pending.push(
          ["MOVE", points[0]],
          ["POLYLINE", points.slice(1)],
          ...ops.slice(1),
        );
      } else pending.push(...ops);
    }
  }
  if (pending.length) groups.push(pending);
  return groups;
}
function draftBody() {
  return {
    kind: "turn",
    board: s.board,
    prev: projection.ordered.at(-1)?.id || s.board,
    groups: draftSession.model.chunks
      .filter((c) => c.type === "D")
      .map((c) => c.ops),
    hides: s.edits.filter((e) => e.hide).map((e) => e.hide),
    experimental: s.experiment,
  };
}
function syncDraft() {
  draftSession = engine.session(unhex(samples[mode][0].hex));
  const d = draftSession.model;
  for (const ops of draftGroups())
    d.chunks.push({ type: "D", cmode: 0, pass: 0, ops });
  if (d.chunks.length > 1) draftSession.update(d);
}
function activeFloor() {
  return s.heard && (mode === "net" || !s.remote);
}
function showCost(obj, revision) {
  if (version !== revision) return;
  latest = obj;
  const bytes = (obj?.hex.length || 0) / 2;
  const rate = s.rateWindow > 0 ? (8 * s.rateBytes) / s.rateWindow : 0;
  const est = estimate(bytes, mode, s.heard ? rate : 0, s.idDue);
  $("cost").textContent =
    `${bytes} B SCRIBE · ${est.opaque} B opaque · ${est.bursts} ${mode === "net" ? "HF burst" : "link burst"}${est.bursts === 1 ? "" : "s"}`;
  $("time").textContent = est.time + " · " + est.note;
  $("boundary").textContent =
    mode === "p2p"
      ? "Directed envelope +34 B · 512 B link burst capacity (replay)"
      : s.heard
        ? "Grant observed"
        : "ETA unknown · beacon missed";
  $("cost").parentElement.classList.toggle(
    "over",
    mode === "net" && est.bursts > 1,
  );
  $("commit").disabled =
    busy ||
    !bytes ||
    !activeFloor() ||
    projection.partial ||
    projection.opCount +
      draftGroups().flatMap((ops) => chunkMarks(ops)).length +
      s.edits.filter((e) => e.hide).length >
      256 ||
    (mode === "net" && est.bursts > 1) ||
    est.opaque > 1792;
}
function button(text, action, disabled = false) {
  const b = safeText("button", text);
  b.disabled = disabled;
  b.onclick = () => act(action);
  return b;
}
function inspect(row) {
  $("originalText").textContent =
    row.id + " · " + row.author + " (claimed) · " + row.bytes.length + " B";
  $("originalHex").value = row.hex;
  $("inspect").showModal();
}
const relationNames = [
  "reply",
  "quote",
  "annotate",
  "supersede",
  "ack",
  "forward",
  "root",
];
relationNames[HIDE] = "hide (proposed)";

function history() {
  const list = $("rows");
  list.replaceChildren();
  const rows = [...projection.ordered, ...projection.pending];
  $("historyCount").textContent =
    rows.length +
    (rows.length === 1 ? " receipt" : " receipts") +
    " · device time (UTC)";
  for (const row of rows.toReversed()) {
    const el = document.createElement("div");
    el.className = "row";
    const who = safeText("b", row.author + " · " + row.label),
      info = document.createElement("div");
    who.append(
      safeText(
        "small",
        new Date(row.received).toISOString().slice(11, 19) +
          " UTC · " +
          row.bytes.length +
          " B",
      ),
    );
    info.textContent =
      row.refs
        .map((r) => relationNames[r.rel] ?? `unknown relation ${r.rel}`)
        .join(" / ") || "Board root";
    info.append(safeText("small", row.id));
    const quotes = row.refs.filter((r) => r.rel === 1);
    if (quotes.length) {
      const details = document.createElement("details");
      details.append(safeText("summary", `${quotes.length} source rows`));
      const list = document.createElement("ol");
      for (const q of quotes) {
        const source = [...s.rows, ...(s.archive || [])].find(
          (r) => r.id === q.id,
        );
        list.append(
          safeText(
            "li",
            q.id +
              (source
                ? " · " + source.author + " (claimed)"
                : " · author unknown"),
          ),
        );
      }
      details.append(list);
      info.append(details);
    }
    if (projection.provisional.has(row.id))
      info.append(
        safeText("small", "Provisional depth " + projection.depth.get(row.id)),
      );
    const actions = document.createElement("div");
    actions.className = "actions";
    actions.append(button("Original", () => inspect(row)));
    if (s.experiment && !projection.partial) {
      const indices = projection.marks
        .filter((m) => m.row.id === row.id)
        .map((m) => m.index);
      const controlOnly =
        !indices.length && row.refs.some((r) => r.rel === HIDE);
      for (const i of controlOnly ? [0] : indices) {
        const name = controlOnly
          ? "Un-hide"
          : indices.length > 1
            ? `Hide #${i + 1}`
            : "Hide";
        actions.append(
          button(name, () => {
            s.edits.push({ hide: { id: row.id, range: [i, 1] } });
            message("Proposed control added to your local draft.");
          }),
        );
      }
    }
    el.append(
      who,
      info,
      safeText("span", projection.status.get(row.id)),
      actions,
    );
    list.append(el);
  }
}
function redraw() {
  projection = proj();
  syncDraft();
  latest = null;
  const revision = ++version;
  $("mode").value = mode;
  $("theme").textContent = document.body.classList.contains("night")
    ? "Day"
    : "Night Field";
  $("actorLabel").hidden = mode !== "net";
  $("rateLabel").hidden = mode !== "p2p";
  $("actor").value = s.actor;
  $("rateBytes").value = s.rateBytes || "";
  $("rateWindow").value = s.rateWindow || "";
  $("idDue").checked = s.idDue;
  $("rateSource").textContent =
    mode === "p2p"
      ? s.heard && s.rateBytes > 0 && s.rateWindow > 0
        ? Math.round((s.rateBytes * 8) / s.rateWindow) +
          " bit/s from last local replay transfer"
        : "Link rate unknown"
      : "Local net demo · " +
        samples.net.reduce((n, r) => n + r.hex.length / 2, 0) +
        " B · moderator authority claimed";
  $("signal").textContent = s.heard
    ? mode === "net"
      ? "Miss beacon"
      : "Miss link update"
    : mode === "net"
      ? "Replay grant beacon"
      : "Replay link update";
  $("floor").textContent = !s.heard
    ? "On air unknown"
    : mode === "net"
      ? "Grant heard · " + s.actor
      : "Turn holder · " + (s.remote ? "WA4XAB" : "K2XYZ");
  $("next").textContent = !s.heard
    ? "Next unknown · ETA unknown"
    : mode === "net"
      ? "On air unknown · next grant unknown · ETA unknown"
      : "Next by handoff · " +
        (s.remote ? "K2XYZ" : "WA4XAB") +
        " · on air unknown";
  $("observe").disabled = !s.heard;
  if (s.heard && s.airUntil > Date.now()) {
    $("floor").textContent =
      "On air · " + s.airAuthor + " (DATA heard in replay)";
    $("next").textContent =
      mode === "net"
        ? "Next grant unknown · ETA unknown"
        : "Next by handoff · " + (s.remote ? "K2XYZ" : "WA4XAB");
  }
  $("peer").hidden = mode !== "p2p";
  $("peer").disabled =
    !s.remote || !s.heard || projection.partial || projection.opCount >= 256;
  $("experiment").checked = s.experiment;
  $("ghost").checked = s.ghost;
  $("boardId").textContent = "Board " + s.board;
  $("state").textContent = projection.partial
    ? "Partial board"
    : "Current epoch";
  const visible = projection.marks.filter((m) => !m.hidden);
  $("count").textContent =
    visible.length + " visible · " + projection.opCount + "/256 ops";
  $("epochHint").textContent =
    (projection.marks.length >= 30
      ? "Snapshot recommended now. "
      : "Snapshot near 30 marks. ") + "About 50 marks / 1,792 B.";
  $("undo").disabled = !s.edits.length;
  $("join").hidden = !s.late;
  $("importDrawing").disabled = projection.partial;
  for (const id of ["snapshot", "clear"])
    $(id).disabled = projection.partial || !!s.edits.length;
  $("gapDemo").disabled = projection.partial || s.board !== samples[mode][0].id;
  $("ink").replaceChildren();
  for (const m of projection.marks) if (!m.hidden || s.ghost) paint(m);
  for (const ops of draftGroups())
    for (const mark of chunkMarks(ops))
      paint({ ...mark, author: author() }, true);
  $("roster").replaceChildren();
  for (const who of mode === "net" ? roster : roster.slice(1, 3)) {
    const item = safeText("span", "");
    item.className = "operator";
    const icon = safeText("i", glyphs[roster.indexOf(who)]);
    icon.style.color = localColor(who);
    item.append(
      icon,
      document.createTextNode(who + (who === "W1AW" ? " · NCS" : "")),
    );
    $("roster").append(item);
  }
  $("gaps").replaceChildren();
  for (const id of projection.gaps) {
    const div = safeText("p", id + " ");
    div.append(button("Request · 11 B", () => request(id)));
    $("gaps").append(div);
  }
  if (s.requested.length)
    $("gaps").append(
      safeText(
        "small",
        s.requested.length + " explicit request(s) in local log",
      ),
    );
  history();
  $("commit").disabled = true;
  if (!s.edits.length) showCost(null, revision);
  else {
    $("cost").textContent = "Measuring draft…";
    write(draftBody())
      .then((obj) => showCost(obj, revision))
      .catch((e) => {
        if (revision === version) {
          showCost(null, revision);
          message(e.message);
        }
      });
  }
  persist();
}
async function act(fn) {
  if (busy) return;
  busy = true;
  try {
    await fn();
  } catch (e) {
    message(e.message);
  } finally {
    busy = false;
    redraw();
  }
}
function add(obj, who, label) {
  const row = { ...obj, author: who, label, received: Date.now() };
  admit(row);
  s.rows.push(sourceFile(row));
}
async function request(id) {
  const packet = await write({ kind: "fetch", target: id });
  s.requested.push({ id, hex: packet.hex, at: Date.now() });
  const from = s.archive?.find((r) => r.id === id) || fixtures[mode].get(id);
  if (from) {
    add(from, from.author, from.label);
    if (id === s.board) s.late = false;
  }
  message(
    from
      ? "Replayed one local response · " + packet.size + " B request"
      : "Request recorded locally · source unavailable",
  );
}
function shape(kind, a, b, dragged) {
  const [x, y] = a,
    dx = b[0] - x,
    dy = b[1] - y;
  if (kind === "Note") return ["TEXT", a, $("note").value.trim() || "Note"];
  if (kind === "Circle")
    return [
      "CIRCLE",
      a,
      dragged ? Math.max(3, Math.round(Math.hypot(dx, dy))) : 25,
    ];
  if (kind === "Rectangle")
    return [
      "RECT",
      dragged ? [Math.min(x, b[0]), Math.min(y, b[1])] : a,
      dragged ? Math.max(3, Math.abs(dx)) : 72,
      dragged ? Math.max(3, Math.abs(dy)) : 38,
    ];
  if (kind === "Route")
    return [
      "POLYLINE",
      [a, [x + 20, y - 15], [x + 46, y + 7], dragged ? b : [x + 84, y - 12]],
    ];
  const end = dragged ? b : [x + 64, y - 24],
    theta = Math.atan2(end[1] - y, end[0] - x);
  const wing = (angle) => [
    Math.round(end[0] - 16 * Math.cos(angle)),
    Math.round(end[1] - 16 * Math.sin(angle)),
  ];
  return ["POLYLINE", [a, end, wing(theta - 0.48), end, wing(theta + 0.48)]];
}
function place(a, b) {
  if (busy || projection.partial) return;
  if (selection === "Move draft") {
    const e = s.edits.findLast((e) => e.op);
    if (!e) {
      message("Add a local mark first.");
      return;
    }
    const p = e.op[0] === "POLYLINE" ? e.op[1][0] : e.op[1];
    const moved = structuredClone(e.op),
      delta = (q) => [q[0] + a[0] - p[0], q[1] + a[1] - p[1]];
    moved[1] = moved[0] === "POLYLINE" ? moved[1].map(delta) : delta(moved[1]);
    s.edits.push({ move: s.edits.indexOf(e), before: e.op });
    e.op = moved;
  } else
    s.edits.push({
      op: shape(selection, a, b, Math.hypot(b[0] - a[0], b[1] - a[1]) > 5),
    });
  redraw();
}
let start;
const coords = (e) => {
  const r = $("stage").getBoundingClientRect();
  return [
    Math.min(
      638,
      Math.max(2, Math.round(((e.clientX - r.left) * 640) / r.width)),
    ),
    Math.min(
      358,
      Math.max(2, Math.round(((e.clientY - r.top) * 360) / r.height)),
    ),
  ];
};
$("stage").onpointerdown = (e) => {
  start = coords(e);
  $("stage").setPointerCapture(e.pointerId);
};
$("stage").onpointerup = (e) => {
  if (start) place(start, coords(e));
  start = null;
};
$("stage").onpointercancel = () => {
  start = null;
};
$("stage").onkeydown = (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    place([320, 180], [320, 180]);
  }
};
for (const t of tools) {
  const b = safeText("button", t);
  b.setAttribute("aria-pressed", String(t === selection));
  b.onclick = () => {
    selection = t;
    for (const v of $("tools").children)
      v.setAttribute("aria-pressed", String(v === b));
    $("noteBox").hidden = t !== "Note";
  };
  $("tools").append(b);
}
$("importDrawing").onchange = () =>
  act(async () => {
    const input = $("importDrawing"),
      file = input.files[0];
    input.value = "";
    if (!file || projection.partial) return;
    checkInputSize(file.size);
    const doc = engine.session(new Uint8Array(await file.arrayBuffer())).model;
    const groups = doc.chunks
      .filter((c) => c.type === "D" && c.ops.length)
      .map((c) => c.ops);
    if (
      !groups.length ||
      doc.libset !== 1 ||
      doc.chunks.some((c) => !["H", "D"].includes(c.type)) ||
      groups.some((ops) => ops.some((op) => !boardOps.has(op[0]))) ||
      !groups.some((ops) => chunkMarks(ops).length)
    )
      throw Error(
        "Choose a standalone V1 vector drawing using the standard libraries.",
      );
    const body = draftBody();
    await write({ ...body, groups: [...body.groups, ...groups] });
    s.edits.push({ groups });
    message("Drawing added to the local draft in board grid units.");
  });
for (const who of roster) $("actor").add(new Option(who, who));
$("undo").onclick = () =>
  act(() => {
    const last = s.edits.pop();
    if (last?.before) s.edits[last.move].op = last.before;
  });
$("commit").onclick = () =>
  act(() => {
    if (!latest || !activeFloor() || $("commit").disabled) return;
    add(latest, author(), "Local turn");
    s.edits = [];
    if (mode === "p2p") {
      s.remote = true;
      s.idDue = false;
    } else s.heard = false;
    message("Turn frozen in local replay.");
  });
$("peer").onclick = () =>
  act(async () => {
    const body = draftBody();
    body.groups = [[shape("Circle", [425, 117], [425, 117], false)]];
    body.hides = [];
    add(await write(body), "WA4XAB", "Peer turn");
    s.remote = false;
  });
$("bundle").onclick = () =>
  act(() => {
    s.edits.push({ bundle: samples.bundle });
    message("Three study marks added to local draft.");
  });
$("experiment").onchange = () =>
  act(() => {
    s.experiment = $("experiment").checked;
  });
$("ghost").onchange = () =>
  act(() => {
    s.ghost = $("ghost").checked;
  });
$("observe").onclick = () =>
  act(() => {
    s.airAuthor = mode === "net" ? s.actor : s.remote ? "WA4XAB" : "K2XYZ";
    s.airUntil = Date.now() + 3000;
    setTimeout(redraw, 3100);
  });
$("signal").onclick = () =>
  act(() => {
    s.heard = !s.heard;
    s.airUntil = 0;
  });
for (const id of ["rateBytes", "rateWindow"])
  $(id).oninput = () => {
    s[id] = Math.max(0, Number($(id).value) || 0);
    redraw();
  };
$("idDue").onchange = () =>
  act(() => {
    s.idDue = $("idDue").checked;
  });
$("actor").onchange = () =>
  act(() => {
    s.actor = $("actor").value;
    s.heard = false;
  });
$("theme").onclick = () =>
  act(() => {
    document.body.classList.toggle("night");
  });
$("mode").onchange = () =>
  act(() => {
    mode = $("mode").value;
    s = states[mode];
    message("");
  });
$("late").onclick = () =>
  act(() => {
    s.archive = [...(s.archive || []), ...s.rows];
    s.rows = [];
    if (s.board === samples[mode][0].id) s.board = fixtures[mode].snapshot;
    s.edits = [];
    s.late = true;
    s.requested = [];
    message("Snapshot advertised. Choose Fetch snapshot to request it.");
  });
$("fetchSnapshot").onclick = () => act(() => request(s.board));
$("gapDemo").onclick = () =>
  act(() => {
    const missing = samples[mode][1].id;
    s.archive = [
      ...(s.archive || []),
      ...s.rows.filter((r) => r.id === missing),
    ];
    s.rows = s.rows.filter((r) => r.id !== missing);
    message("One fictional receipt is missing.");
  });
for (const [id, clear] of [
  ["snapshot", false],
  ["clear", true],
])
  $(id).onclick = () =>
    act(async () => {
      const obj = await write(snapshotBody(projection, s.board, clear));
      add(obj, author(), clear ? "Cleared epoch" : "Epoch snapshot");
      s.board = obj.id;
      message("New local epoch. Prior originals remain in the archive.");
    });
$("reverse").onclick = () =>
  act(() => {
    s.rows.reverse();
    message("Replayed the same receipts in reverse order.");
  });
$("lookupBtn").onclick = () =>
  act(() => {
    const id = $("lookup").value.trim().toLowerCase(),
      found = [...s.rows, ...(s.archive || [])].find((r) => r.id === id);
    if (found) inspect(admit(found));
    else message("Original not held on this device.");
  });
$("closeInspect").onclick = () => $("inspect").close();
redraw();
