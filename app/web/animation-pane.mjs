import {sampleTrack} from "./editor-model.mjs";
import {lintLoopSeams} from "./lint-loop-seam.mjs";

// V1 §5 exposes one eased property track per object. Key time is in 10 ms ticks.
const properties = ["Position X", "Position Y", "Rotation", "Scale", "Opacity", "Visible", "Rotation X", "Rotation Y", "Rotation Z"];
const rotation = p => [2, 6, 7, 8].includes(p);
const startOf = track => track[4][0][0];
const endOf = track => track[4].at(-1)[0];
function tracks(doc) {
  const entries = [];
  for (const [ci, chunk] of (doc?.chunks ?? []).entries()) {
    if (chunk.type !== "A") continue;
    chunk.ops.forEach((op, oi) => {
      if (op[0] === "TRACK" && op[4]?.length) entries.push({ci, oi, op});
    });
  }
  return entries.sort((a,b) => startOf(a.op) - startOf(b.op));
}
const address = e => e.ci + "." + e.oi;

export function animationPane(host, {model, change, paint, highlight, player, canvas}) {
  host.className = "animation-pane";
  host.setAttribute("aria-label", "Animation pane");
  host.innerHTML = `<h3>Animation</h3>
    <label>Animation steps<select aria-label="Animation steps" data-field="steps" size="3"></select></label>
    <div class="anim-actions"><button data-action="earlier" title="Move this track to the previous start">Move earlier</button><button data-action="later" title="Move this track to the next start">Move later</button></div>
    <div class="anim-grid">
    <label>Start (ms)<input data-field="start" type="number" min="0" step="10"></label>
    <label>Duration (ms)<input data-field="duration" type="number" min="0" step="10"></label>
    <label>Track easing<select aria-label="Track easing" data-field="ease"><option value="0">Linear</option><option value="1">Hold</option><option value="2">Smoothstep</option></select></label>
    <label><input data-field="cycle" type="checkbox"> Repeat track</label>
    <label>Keyframe<select aria-label="Keyframe" data-field="key"></select></label>
    <label><span data-value-label>Value</span><input data-field="value" type="number"></label>
    <label>Rotation angle (°)<input data-field="angle" title="Signed travel from the first to last key, expressed as a magnitude and direction" type="number" min="0" step="any"></label>
    <label>Rotation direction<select aria-label="Rotation direction" data-field="direction"><option value="1">Positive (+)</option><option value="-1">Negative (−)</option></select></label>
    </div>
    <label for="anim-time">Animation time <output></output></label><input aria-label="Animation time" id="anim-time" data-field="time" type="range" min="0" value="0" step="10">
    <div class="anim-actions"><button data-action="add" title="Insert a key at the displayed time using the current interpolated value">Add key at playhead</button></div>
    <div class="anim-actions"><button data-action="preview" title="Preview on the canvas from the current time">Preview</button><button data-action="begin" title="Preview the animation from its first frame">Preview from start</button><button data-action="stop" title="Return to the selected frame (Esc)" hidden>Stop Preview</button></div>
    <p role="status"></p>`;
  const field = name => host.querySelector('[data-field="' + name + '"]');
  const button = name => host.querySelector('[data-action="' + name + '"]');
  const status = host.querySelector('[role=status]');
  let editing = false, locked = false, selected = "", key = 0, tick = 0, total = 0;
  let entries = [], unlock = () => {}, origin, generation = 0;
  const row = () => entries.find(e => address(e) === selected);
  function frame(ms, mark = true) {
    tick = Math.min(total, Math.max(0, ms));
    field("time").value = tick;
    host.querySelector("output").value = tick + " ms";
    paint(tick / 1000);
    if (mark && row()) highlight(row().op[1], tick / 1000);
  }
  function update(doc, duration) {
    if (locked) return;
    total = duration;
    host.hidden = !editing || !total;
    if (host.hidden) return;
    entries = tracks(doc);
    const e = row() || entries[0];
    selected = e ? address(e) : "";
    const op = e?.op, keys = op?.[4] || [];
    key = Math.max(0, Math.min(key, keys.length - 1));
    const index = entries.indexOf(e);
    field("steps").replaceChildren(...entries.map((item,i) =>
      new Option((i+1) + ". " + (properties[item.op[2]] ?? "Property " + item.op[2]) + " · object " + item.op[1] + " · " + startOf(item.op)*10 + " ms", address(item))));
    field("steps").value = selected;
    for (const el of host.querySelectorAll(".anim-grid input, .anim-grid select")) el.disabled = !op;
    button("earlier").dataset.reason = "Select a track with an earlier neighbour";
    button("later").dataset.reason = "Select a track with a later neighbour";
    button("add").dataset.reason = op ? "A key already exists at this time" : "Select a property track";
    button("earlier").disabled = index <= 0;
    button("later").disabled = index < 0 || index === entries.length - 1;
    field("steps").disabled = !op;
    field("time").max = total;
    tick = Math.min(tick, total);
    field("time").value = tick;
    host.querySelector("output").value = tick + " ms";
    button("add").disabled = !op || keys.some(k=>k[0]*10 === tick);
    if (!op) {
      status.textContent = lintLoopSeams(doc).join("\n");
      return;
    }
    field("start").value = startOf(op) * 10;
    field("duration").value = (endOf(op) - startOf(op)) * 10;
    field("duration").disabled = keys.length < 2 || startOf(op) === endOf(op);
    field("ease").value = op[3] & 127;
    field("cycle").checked = Boolean(op[3] & 128);
    field("key").replaceChildren(...keys.map(([t],i) => new Option((i+1) + " · " + t*10 + " ms", i)));
    field("key").value = key;
    const angular = rotation(op[2]);
    const delta = keys.at(-1)[1] - keys[0][1];
    host.querySelector("[data-value-label]").textContent = angular ? "Key angle (°)" : "Key value";
    field("value").step = angular ? "any" : "1";
    field("value").value = angular ? keys[key][1]*360/1024 : keys[key][1];
    for (const name of ["angle","direction"]) {
      field(name).closest("label").hidden = !angular;
      field(name).disabled = !angular || keys.length < 2;
    }
    field("angle").value = Math.abs(delta)*360/1024;
    field("direction").value = delta < 0 ? "-1" : "1";
    const atKey = tick === keys[key][0]*10;
    field("value").disabled = !atKey;
    if (!atKey) field("value").dataset.reason = "Select a keyframe to edit its value";
    else delete field("value").dataset.reason;
    status.textContent = lintLoopSeams(doc).join("\n");
  }
  function synchronize() {
    const doc = model();
    const timeline = (doc?.chunks || []).filter(c=>c.type === "A").flatMap(c=>c.ops).filter(o=>o[0] === "TIMELINE").at(-1);
    update(doc, (timeline?.[1] || 0) * 10);
  }
  function selectKey(i) {
    if (!row()) return;
    key = i;
    frame(row().op[4][key][0]*10);
    synchronize();
  }
  field("steps").onchange = () => { selected = field("steps").value; selectKey(0); };
  field("key").onchange = () => selectKey(Number(field("key").value));
  field("time").oninput = () => {
    frame(Number(field("time").value));
    const match = row()?.op[4].findIndex(k=>k[0]*10 === tick) ?? -1;
    if (match >= 0) key = match;
    synchronize();
  };
  function edit(kind, shift = 0) {
    if (locked || !editing || !row()) return;
    const {ci, oi} = row();
    const other = entries[entries.indexOf(row()) + shift];
    const inputs = Object.fromEntries(["start","duration","value","angle","direction","ease"].map(n=>[n,Number(field(n).value)]));
    const cyclic = field("cycle").checked;
    const request = generation;
    const oldAddress = selected;
    const oldKey = key, oldTime = tick;
    let nextTime;
    try {
      if (["start","duration","angle","value"].includes(kind) && (!field(kind).value || !field(kind).checkValidity())) throw Error("Enter a valid timing or value.");
      status.textContent = "";
      const result = change(doc => {
        const ops = doc.chunks[ci].ops, op = ops[oi], keys = op[4];
        const first = startOf(op), last = endOf(op);
        if (shift) {
          const neighbor = doc.chunks[other.ci].ops[other.oi];
          const offset = startOf(neighbor) - first;
          for (const k of keys) k[0] += offset;
          for (const k of neighbor[4]) k[0] -= offset;
          ops[oi] = neighbor;
          doc.chunks[other.ci].ops[other.oi] = op;
          selected = address(other);
        } else if (kind === "add") {
          const t = tick/10;
          let at = keys.findIndex(([time]) => time >= t);
          if (at === -1) at = keys.length;
          if (keys[at]?.[0] === t) return;
          const value = sampleTrack(op, t);
          keys.splice(at,0,[t, Math.round(value)]);
          // START_KEY indexes the key, so an insertion also moves later audio anchors.
          for (const chunk of doc.chunks) if (chunk.type === "u") {
            for (const cue of chunk.ops) if (cue[0] === "START_KEY" && cue[1] === op[1] && cue[2] === op[2] && cue[3] >= at) cue[3]++;
          }
          key = at;
        } else if (kind === "start") {
          for (const k of keys) k[0] += inputs.start / 10 - first;
        } else if (kind === "duration") {
          const span = inputs.duration / 10;
          if (!span || last === first) throw Error("Use a positive duration for a timed track.");
          const times = keys.map(([t])=>first + Math.round((t-first)*span/(last-first)));
          if (times.some((t,i)=>i && t === times[i-1] && keys[i][0] !== keys[i-1][0]))
            throw Error("This duration would collapse distinct keys onto one tick.");
          keys.forEach((k,i)=>k[0]=times[i]);
        } else if (kind === "ease" || kind === "cycle") {
          op[3] = (kind === "ease" ? inputs.ease : op[3] & 127) | (cyclic ? 128 : 0);
        } else if (kind === "angle" || kind === "direction") {
          const end = keys[0][1] + inputs.direction * Math.round(inputs.angle * 1024/360);
          if (!Number.isSafeInteger(end)) throw Error("Angle exceeds the editable range.");
          keys.at(-1)[1] = end;
        } else {
          const value = rotation(op[2]) ? Math.round(inputs.value * 1024/360) : inputs.value;
          if (!Number.isSafeInteger(value) ||
              (op[2] === 4 && (value < 0 || value > 255)) || (op[2] === 5 && ![0,1].includes(value))) throw Error("Value outside the range for this property.");
          keys[key][1] = value;
        }
        const timeline = doc.chunks.filter(c=>c.type==="A").flatMap(c=>c.ops).filter(o=>o[0]==="TIMELINE").at(-1);
        if (timeline) for (const {op:t} of tracks(doc)) timeline[1] = Math.max(timeline[1], endOf(t));
        nextTime = keys[key][0]*10;
      });
      Promise.resolve(result).then(ok=>{
        if (request !== generation) return;
        if (ok === false) { selected = oldAddress; key = oldKey; }
        synchronize(); frame(ok === false ? oldTime : nextTime ?? oldTime);
      }).catch(error=>{ if (request === generation) status.textContent = error.message; });
    } catch (error) { selected = oldAddress; synchronize(); status.textContent = error.message; }
  }
  for (const n of ["start","duration","ease","cycle","angle","direction","value"]) field(n).onchange = () => edit(n);
  button("add").onclick = () => edit("add");
  button("earlier").onclick = () => edit("order", -1);
  button("later").onclick = () => edit("order", 1);
  function preview(fromStart) {
    if (locked || !editing || !total) return;
    locked = true;
    host.dataset.previewing = "true";
    origin = document.activeElement;
    const disabled = [], inert = [];
    button("stop").hidden = false;
    // Restrict pointer, focus and keyboard actions to Stop while the canvas runs.
    for (let el = button("stop"); el !== document.body; el = el.parentElement) {
      for (const sibling of el.parentElement.children) if (sibling !== el && !sibling.inert) {
        sibling.inert = true; inert.push(sibling);
        for (const control of [sibling,...sibling.querySelectorAll("button,input,select,textarea")]) {
          if ("disabled" in control && !control.disabled) { control.disabled=true; disabled.push(control); }
        }
      }
    }
    unlock = () => {
      for (const node of inert) node.inert = false;
      for (const control of disabled) control.disabled = false;
      locked = false; delete host.dataset.previewing; button("stop").hidden = true;
      frame(tick); synchronize(); origin?.focus({preventScroll:true});
    };
    button("stop").focus({preventScroll:true});
    if (innerWidth <= 860) canvas.scrollIntoView({block:"center"});
    try { if (!player.preview(fromStart ? 0 : tick/1000, unlock)) unlock(); }
    catch (e) { unlock(); status.textContent = e.message; }
  }
  button("preview").onclick = () => preview(false);
  button("begin").onclick = () => preview(true);
  button("stop").onclick = () => player.pause();
  window.addEventListener("keydown", event => {
    if (!locked) return;
    if (event.key === "Escape") { event.preventDefault(); event.stopImmediatePropagation(); player.pause(); }
  }, true);
  return {
    sync: synchronize,
    get locked() { return locked; },
    get time() { return editing ? tick/1000 : 0; },
    mode(value) {
      if (locked) player.pause();
      generation++;
      editing=value; tick=key=0; selected=""; status.textContent="";
      player.setEditing(value); synchronize();
    },
    mark() { if (editing && !locked && row()) highlight(row().op[1], tick/1000); },
  };
}

// Compare the receiver's output with a local preview that hides the tracked object.
// Marking real SVG primitives this way also handles projected 3D and symbol instances.
export function highlightObject(svg, hiddenSVG) {
  if (!svg) return;
  const shapes = "path,line,polyline,polygon,rect,circle,ellipse,text,image,use";
  const other = new DOMParser().parseFromString(hiddenSVG, "image/svg+xml");
  const counts = new Map();
  // HTML and XML serializers spell empty SVG elements differently.
  const signature = el => JSON.stringify([el.localName, ...Array.from(el.attributes, a=>[a.name,a.value]), el.textContent]);
  for (const el of other.querySelectorAll(shapes)) { const id = signature(el); counts.set(id, (counts.get(id) || 0)+1); }
  for (const el of svg.querySelectorAll(shapes)) {
    const id = signature(el), n = counts.get(id) || 0;
    if (n) counts.set(id,n-1);
    else if (!el.closest("defs,.scribe-verification,.scribe-notice")) {
      el.animate([{filter:"drop-shadow(0 0 2px #ffc47b)"},{filter:"drop-shadow(0 0 2px #ffc47b)"}], {duration:1,fill:"forwards"}).id="animation-selection";
    }
  }
}
export function hiddenObject(doc, id) {
  const a = doc.chunks.filter(c=>c.type === "A").at(-1);
  if (a) a.ops.push(["TRACK", id, 5, 1, [[0,0]]]);
  return doc;
}
