import { openEngine, unhex } from "./core.mjs";
import { checkInputSize } from "./receive-input.mjs";
import {
  project,
  boardOps,
  chunkMarks,
  drawingOps,
  snapshotBody,
  mayHide,
  estimate,
  HIDE,
} from "./model.mjs";

import {
  newSession,
  presentStations,
  station,
  receiveClock,
  receiveJoin,
  receiveAssignment,
  nextAssignment,
  admitTurn,
  hostStation,
  hearStation,
  expireStations,
  joinCall,
  acceptSnapshotTurn,
  snapshotSender,
  designateSender,
  silenceLimit,
} from "./session.mjs";

const $ = (id) => document.getElementById(id);
$("hide-relation").textContent = "(relation " + HIDE + ")";
const engine = await openEngine();
const samples = await (await fetch("./samples")).json();
const deskTime = receiveClock(samples.monotonicMs);
const cache = new Map(),
  fixtures = {},
  key = "scribe.board.replay.1";
for (const events of Object.values(samples.joins))
  for (const event of events) event.call = joinCall(engine.admit(event).doc);
function joinedRoster(mode, at) {
  const session = newSession();
  for (const j of samples.joins[mode]) {
    receiveJoin(session, engine.admit(j), j.binding, at);
    const issuer = hostStation(session) ?? { number: 1, binding: j.binding };
    if (!receiveAssignment(session, engine.admit(j.assignment), issuer, at))
      throw Error("Invalid host assignment in the board fixture.");
  }
  return session;
}
for (const m of ["p2p", "net"]) {
  const roster = joinedRoster(m, 0);
  for (const row of samples[m]) {
    const evidence = admitTurn(
      roster,
      { number: row.src, binding: row.binding },
      row.received - samples[m][0].received,
    );
    if (!evidence) throw Error("Unknown station binding in the board fixture.");
    Object.assign(row, evidence);
  }
}
const calls = samples.joins.net.map((j) => j.call);
const tools = ["Arrow", "Circle", "Note", "Rectangle", "Route", "Move draft"];
const glyphs = ["◆", "●", "▲", "■", "✚"];
const colors = ["#804071", "#126250", "#8a4d13", "#245892", "#713d34"];
const nightColors = ["#e6add9", "#9de4b9", "#ffd08e", "#a9c9fc", "#f4ac9f"];
const safeText = (tag, text) =>
  Object.assign(document.createElement(tag), { textContent: text });
const sourceFile = (row) =>
  Object.fromEntries(
    [
      "id",
      "hex",
      "refs",
      "author",
      "hostCall",
      "src",
      "binding",
      "sequence",
      "admittedAt",
      "rosterIncomplete",
      "label",
      "received",
      "originObserved",
      "audit",
    ].map((k) => [k, row[k]]),
  );
function admit(r) {
  const k = r.hex + "|" + r.author;
  if (!cache.has(k)) cache.set(k, engine.admit(r));
  return { ...cache.get(k), ...sourceFile(r) };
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
  const rows = structuredClone(samples[mode]);
  return {
    rows,
    board: rows[0].id,
    edits: [],
    actor: rows[1].author,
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
// Upgrade the original callsign-only replay in place. Older controls keep the
// authority available at receipt (only the net had a moderator).
for (const [m, state] of Object.entries(states)) {
  const at = deskTime();
  if (state.session) {
    if (state.clockId === samples.clockId) continue;
    // A former clock domain cannot establish a live lease on this desk.
    const actor = station(state.session, state.actor);
    state.drafts ??= {};
    if (actor) state.drafts[actor.call] = state.edits;
    state.edits = [];
    state.actor = state.peerHolder = null;
    state.heard = false;
    state.airUntil = 0;
    if (state.session.highestSequence == null) {
      // Pre-assignment rosters had no host-issued sequences. Preserve their
      // receipts and drafts; require fresh joins before granting board roles.
      state.legacyRoster = state.session.stations;
      state.session = newSession();
    } else {
      for (const p of presentStations(state.session)) p.goneAt = p.lastHeard;
      state.session.pending = [];
      state.session.host = state.session.designated = null;
    }
    state.clockId = samples.clockId;
    state.clockOffset = 0;
    state.lastTick = at;
    continue;
  }
  state.clockId = samples.clockId;
  state.session = joinedRoster(m, at);
  const original = new Map(samples[m].map((r) => [r.id, r]));
  for (const row of [...state.rows, ...(state.archive || [])]) {
    const fixture = original.get(row.id);
    row.src ??= fixture?.src;
    row.binding ??= fixture?.binding;
    row.sequence ??= fixture?.sequence;
    row.hostCall ??=
      fixture?.hostCall ?? (m === "net" ? samples.joins.net[0].call : null);
  }
  state.actor =
    presentStations(state.session).find((p) => p.call === state.actor)
      ?.number ?? null;
  const peers = presentStations(state.session);
  state.peerHolder = (state.remote ? peers[1] : peers[0]).number;
  delete state.remote;
  state.drafts = {};
  state.clockOffset = 0;
}
let s = states[mode],
  selection = "Arrow",
  projection,
  version = 0,
  latest = null,
  busy = false,
  draftSession,
  expiryTimer;
const localColor = (who) =>
  (document.body.classList.contains("night") ? nightColors : colors)[
    calls.indexOf(who)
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
  });
}
for (const m of ["p2p", "net"]) {
  const all = samples[m],
    id = all[0].id;
  const p = project(all.map(admit), id, {
    experimental: true,
  });
  const snap = await write(snapshotBody(p, id));
  fixtures[m] = new Map(
    [
      ...all,
      {
        ...snap,
        author: all[0].author,
        audit: snapshotAudit(p),
        label: "Epoch snapshot",
        received: 0,
      },
    ].map((r) => [r.id, r]),
  );
  fixtures[m].snapshot = snap.id;
}
function now() {
  s.lastTick = Math.max(s.lastTick ?? 0, deskTime() + s.clockOffset);
  return s.lastTick;
}
function member(number) {
  return station(s.session, number);
}
function author() {
  return member(s.actor)?.call;
}
function peer() {
  return presentStations(s.session).find((p) => p.number !== s.actor);
}
function selectActor(number, previous = author()) {
  if (previous) s.drafts[previous] = s.edits;
  s.actor = number;
  s.edits = s.drafts[author()] || [];
  s.heard = false;
  s.airUntil = 0;
}
function refreshPresence() {
  const previous = author();
  const gone = expireStations(s.session, now());
  if (gone.includes(s.actor)) selectActor(null, previous);
  if (gone.includes(s.peerHolder)) {
    s.peerHolder = null;
    if (mode === "p2p") s.heard = false;
  }
}
function eligibleHide(target) {
  return mayHide(author(), target?.author, hostStation(s.session)?.call);
}
function draftAllowed() {
  return s.edits.every(
    (edit) =>
      !edit.hide ||
      (s.experiment &&
        eligibleHide(projection.ordered.find((r) => r.id === edit.hide.id))),
  );
}
function snapshotAudit(p) {
  const audit = { ...p.ordered[0]?.audit };
  for (const [id, status] of p.status) audit[id] = { status, rejected: [] };
  for (const denied of p.rejections)
    audit[denied.object_id].rejected.push(denied);
  return audit;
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
  return !!author() && s.heard && (mode === "net" || s.peerHolder === s.actor);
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
    !draftAllowed() ||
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
                : " · author unknown") +
              (row.audit?.[q.id] ? " · " + row.audit[q.id].status : "") +
              (row.audit?.[q.id]?.rejected || [])
                .map(
                  (r) =>
                    " · " +
                    new Date(r.at).toISOString() +
                    " · " +
                    r.issuer +
                    " → " +
                    r.target_id +
                    " · " +
                    r.reason,
                )
                .join(""),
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
      const drawCount = drawingOps(row).length;
      const controlSlots = row.refs
        .filter((r) => r.rel === HIDE)
        .map((_, j) => drawCount + j);
      for (const i of [...indices, ...controlSlots]) {
        const name =
          i >= drawCount
            ? controlSlots.length === 1
              ? "Un-hide"
              : "Un-hide #" + (i - drawCount + 1)
            : indices.length > 1
              ? "Hide #" + (i + 1)
              : "Hide";
        actions.append(
          button(
            name,
            () => {
              if (!eligibleHide(row)) return;
              s.edits.push({ hide: { id: row.id, range: [i, 1] } });
              message("Proposed control added to your local draft.");
            },
            !eligibleHide(row),
          ),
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
  refreshPresence();
  clearTimeout(expiryTimer);
  const active = presentStations(s.session);
  if (active.length) {
    const next = Math.min(...active.map((p) => p.lastHeard + silenceLimit));
    expiryTimer = setTimeout(redraw, Math.max(1, next - now()));
  }
  projection = proj();
  syncDraft();
  latest = null;
  const revision = ++version;
  $("mode").value = mode;
  $("theme").textContent = document.body.classList.contains("night")
    ? "Day"
    : "Night Field";
  $("actorLabel").hidden = false;
  const options = active.map((p) => new Option(p.call, p.number));
  $("actor").replaceChildren(new Option("Choose station", ""), ...options);
  $("sender").replaceChildren(
    new Option("Longest present", ""),
    ...active.map((p) => new Option(p.call, p.number)),
  );
  if (s.session.needsDesignation) {
    const prompt = new Option("Choose a sender", "pending");
    prompt.disabled = true;
    $("sender").add(prompt, 0);
    $("sender").value = "pending";
  } else $("sender").value = s.session.designated?.number ?? "";
  $("sender").disabled =
    !author() || s.actor !== hostStation(s.session)?.number;
  const sender = snapshotSender(s.session);
  $("senderStatus").textContent = sender
    ? sender.call +
      (s.session.designated == null
        ? " · longest present"
        : " · designated by host")
    : !active.length
      ? "No station present"
      : s.session.needsDesignation
        ? "Sender has gone · host may confirm " +
          active[0].call +
          " or designate another station"
        : "Waiting for roster evidence";
  $("joinSender").textContent = sender
    ? "· from " + sender.call
    : "· sender unavailable";
  $("fetchSnapshot").disabled = !sender || !author() || !!s.awaiting;
  $("awaitSnapshot").hidden = !s.awaiting;
  $("responder").replaceChildren(
    ...active.map((p) => new Option(p.call, p.binding)),
  );
  $("responder").value = s.responseBinding ?? sender?.binding ?? "";
  $("snapshotTurn").disabled = !sender;
  const selectedJoin = $("joinCall").value;
  $("joinCall").replaceChildren(
    ...samples.joins[mode].map((j) => new Option(j.call, j.call)),
  );
  if (samples.joins[mode].some((j) => j.call === selectedJoin))
    $("joinCall").value = selectedJoin;
  const present = active.find((p) => p.call === $("joinCall").value);
  $("rejoin").textContent = present
    ? "Replay station ID"
    : "Replay join and host assignment";
  $("presenceTime").textContent =
    "Gone after 10 minutes on this desk’s receive clock";
  $("rateLabel").hidden = mode !== "p2p";
  $("actor").value = s.actor ?? "";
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
        " B · host authority claimed";
  $("signal").textContent = s.heard
    ? mode === "net"
      ? "Miss beacon"
      : "Miss link update"
    : mode === "net"
      ? "Replay grant beacon"
      : "Replay link update";
  const holder = member(s.peerHolder);
  const nextPeer = active.find((p) => p.number !== s.peerHolder);
  $("floor").textContent =
    !s.heard || !author()
      ? "On air unknown"
      : mode === "net"
        ? "Grant heard · " + author()
        : "Turn holder · " + (holder?.call ?? "unknown");
  $("next").textContent = !s.heard
    ? "Next unknown · ETA unknown"
    : mode === "net"
      ? "On air unknown · next grant unknown · ETA unknown"
      : "Next by handoff · " +
        (nextPeer?.call ?? "unknown") +
        " · on air unknown";
  $("observe").disabled = !s.heard || !(mode === "net" ? author() : holder);
  $("signal").disabled = !author();
  if (s.heard && s.airUntil > now()) {
    $("floor").textContent =
      "On air · " + s.airAuthor + " (DATA heard in replay)";
    $("next").textContent =
      mode === "net"
        ? "Next grant unknown · ETA unknown"
        : "Next by handoff · " + (nextPeer?.call ?? "unknown");
  }
  $("peer").hidden = mode !== "p2p";
  $("peer").disabled =
    !author() ||
    !holder ||
    s.peerHolder === s.actor ||
    !s.heard ||
    projection.partial ||
    projection.opCount >= 256;
  $("experiment").checked = s.experiment;
  $("ghost").checked = s.ghost;
  $("boardId").textContent = "Board " + s.board;
  $("state").textContent = projection.overflow
    ? "Epoch limit exceeded · showing root"
    : projection.partial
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
  $("bundle").disabled = $("importDrawing").disabled =
    !author() || projection.partial;
  for (const id of ["snapshot", "clear"])
    $(id).disabled = !author() || projection.partial || !!s.edits.length;
  $("gapDemo").disabled = projection.partial || s.board !== samples[mode][0].id;
  $("ink").replaceChildren();
  for (const m of projection.marks) if (!m.hidden || s.ghost) paint(m);
  for (const ops of draftGroups())
    for (const mark of chunkMarks(ops))
      paint({ ...mark, author: author() }, true);
  $("roster").replaceChildren();
  for (const p of s.session.stations) {
    const who = p.call;
    const item = safeText("span", "");
    item.className = "operator";
    const icon = safeText("i", glyphs[calls.indexOf(who)]);
    icon.style.color = localColor(who);
    item.append(
      icon,
      document.createTextNode(
        who +
          (p.goneAt != null
            ? " · gone"
            : p.number === hostStation(s.session)?.number
              ? " · host (claimed)"
              : ""),
      ),
    );
    $("roster").append(item);
  }
  $("gaps").replaceChildren();
  for (const id of projection.gaps) {
    const div = safeText("p", id + " ");
    div.append(button("Request · 11 B", () => request(id), !author()));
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
    refreshPresence();
    await fn();
  } catch (e) {
    message(e.message);
  } finally {
    busy = false;
    redraw();
  }
}
function add(obj, source, label) {
  const evidence = admitTurn(s.session, source, now());
  if (!evidence) throw Error("Replay a join before sending a turn.");
  const row = {
    ...obj,
    ...evidence,
    label,
    received: Date.now(),
  };
  admit(row);
  s.rows.push(sourceFile(row));
}
async function request(id) {
  const sender = id === s.board && s.late ? snapshotSender(s.session) : null;
  if (!author() || (s.late && id === s.board && (!sender || s.awaiting)))
    return;
  hearStation(s.session, member(s.actor), now());
  const packet = await write({ kind: "fetch", target: id, src: s.actor });
  s.requested.push({ id, hex: packet.hex, at: now(), from: sender?.call });
  if (sender) {
    s.awaiting = id;
    s.responseBinding = sender.binding;
    message("11 B request recorded · waiting for the snapshot sender’s turn.");
  } else {
    message(
      recover(id)
        ? "Replayed one local response · 11 B request"
        : "Request recorded locally · source unavailable",
    );
  }
}

function recover(id) {
  const from = s.archive?.find((r) => r.id === id) || fixtures[mode].get(id);
  if (!from) return false;
  // Carry original author/host evidence independently of the responding station.
  admit(from);
  s.rows.push(
    sourceFile({
      ...from,
      originObserved: from.originObserved ?? from.received,
      received: Date.now(),
    }),
  );
  return true;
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
  if (busy || !author() || projection.partial) return;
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

$("undo").onclick = () =>
  act(() => {
    const last = s.edits.pop();
    if (last?.before) s.edits[last.move].op = last.before;
  });
$("commit").onclick = () =>
  act(() => {
    if (!latest || !activeFloor() || !draftAllowed() || $("commit").disabled)
      return;
    add(latest, member(s.actor), "Local turn");
    s.edits = [];
    if (mode === "p2p") {
      s.peerHolder = peer()?.number ?? null;
      s.heard = s.peerHolder != null;
      s.idDue = false;
    } else s.heard = false;
    message("Turn frozen in local replay.");
  });
$("peer").onclick = () =>
  act(async () => {
    if (
      !member(s.peerHolder) ||
      !author() ||
      s.peerHolder === s.actor ||
      !s.heard
    )
      return;
    const body = draftBody();
    body.groups = [[shape("Circle", [425, 117], [425, 117], false)]];
    body.hides = [];
    const source = member(s.peerHolder);
    add(await write(body), source, "Peer turn");
    s.peerHolder = s.actor;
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
    const heard = hearStation(
      s.session,
      member(mode === "net" ? s.actor : s.peerHolder),
      now(),
    );
    if (!heard) return;
    s.airAuthor = heard.call;
    s.airUntil = now() + 3000;
    setTimeout(redraw, 3100);
  });
$("signal").onclick = () =>
  act(() => {
    if (!author()) return;
    s.heard = !s.heard;
    if (s.heard && mode === "p2p") s.peerHolder ??= s.actor;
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
    selectActor(Number($("actor").value) || null);
  });
$("advance").onclick = () =>
  act(() => {
    s.clockOffset += 60_000;
  });
$("joinCall").onchange = redraw;
$("responder").onchange = () => {
  s.responseBinding = Number($("responder").value);
  persist();
};
$("rejoin").onclick = () =>
  act(async () => {
    const call = $("joinCall").value;
    const current = presentStations(s.session).find((p) => p.call === call);
    if (current) {
      hearStation(s.session, current, now());
      message("Station ID heard · " + call);
      return;
    }
    const session = s.session;
    const previous = session.stations.filter((p) => p.call === call);
    const repeated =
      previous.length || s.legacyRoster?.some((p) => p.call === call);
    const join = await write({
      kind: "join",
      call,
      ...(repeated ? { board: samples[mode][0].id } : {}),
      ...(previous.length &&
      previous.at(-1).joinId !==
        samples.joins[mode].find((j) => j.call === call).id
        ? { previous: previous.at(-1).joinId }
        : {}),
    });
    const binding =
      Math.max(
        0,
        ...session.stations.map((p) => p.binding),
        ...session.pending.map((p) => p.binding),
      ) + 1;
    if (!receiveJoin(session, engine.admit(join), binding, now()))
      throw Error("A fresh join is required.");
    const spec = nextAssignment(session);
    const issuer = hostStation(session) ?? { number: spec.number, binding };
    const assignment = await write({ kind: "assign", join: join.id, ...spec });
    const participant = receiveAssignment(
      session,
      engine.admit(assignment),
      issuer,
      now(),
    );
    if (!participant) throw Error("Waiting for a current host assignment.");
    if (!author()) selectActor(participant.number);
    message(
      call +
        " joined · " +
        join.hex.length / 2 +
        " B join · " +
        assignment.hex.length / 2 +
        " B assignment · sequence " +
        participant.sequence,
    );
  });
$("sender").onchange = () =>
  act(() => {
    const number = Number($("sender").value);
    designateSender(
      s.session,
      member(s.actor),
      number ? member(number) : null,
      now(),
    );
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
    s.awaiting = null;
    s.requested = [];
    message("Snapshot advertised. Choose Fetch snapshot to request it.");
  });
$("fetchSnapshot").onclick = () => act(() => request(s.board));
$("snapshotTurn").onclick = () =>
  act(() => {
    if (!s.awaiting) return;
    const source = s.session.stations.find(
      (p) => p.binding === Number($("responder").value),
    );
    if (!acceptSnapshotTurn(s.session, source, now())) {
      const copy = fixtures[mode].get(s.awaiting);
      s.archive ??= [];
      if (copy && !s.archive.some((r) => r.id === copy.id))
        s.archive.push(sourceFile(copy));
      message(
        "Snapshot sender not designated · still waiting for the current sender.",
      );
      return;
    }
    if (!recover(s.awaiting)) {
      message("Snapshot unavailable locally.");
      return;
    }
    s.requested.at(-1).servedBy = source.call;
    s.awaiting = null;
    s.late = false;
    message("Snapshot served by " + source.call + " · original retained.");
  });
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
      const source = member(s.actor);
      const obj = await write(snapshotBody(projection, s.board, clear));
      if (!clear) obj.audit = snapshotAudit(projection);
      add(obj, source, clear ? "Cleared epoch" : "Epoch snapshot");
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
