import { airtime, LIB2, declareSymbolLibrary, objectOps } from "./model.js";
import { emptyRequired, requiredFields } from "./send-check.mjs";
import { signatureWarning } from "./document-session.mjs";

export const families = {classic:"Classic QSL", minimal:"Minimal QSL", contest:"Contest", pota:"Parks on the Air",
  sota:"Summits on the Air", dx:"DX", sat:"Satellite", holiday:"Holiday", swl:"Shortwave listener",
  ft8:"FT8", eyeball:"In-person contact"};
export const demo = {call:"DEMO1", their_call:"DEMO2", name:"Alex", their_name:"Sam", grid:"FN31", their_grid:"EM85",
  date:"2026-06-13", utc:"1430", band:"20 m", mode:"SSB", rst_s:"59", rst_r:"57", qth:"Sample Ridge",
  park_ref:"EX-0001", summit_ref:"EX/AA-001", event:"Field meetup", venue:"Example Hall", satellite:"DemoSat",
  greeting:"Thanks for the contact", contest:"Summer Sprint", freq:"14.230", power_w:"5", year:"2026",
  rig_text:"Field radio", ant_text:"Dipole", heard:"DEMO2", pass_utc:"1430", score:"120", message:"Hello from the field",
  qsos:[["DEMO2","1430","20 m","SSB","59","57"],["DEMO3","1505","40 m","CW","579","599"]]};
export const familyOf = layout => layout.family ?? layout.key.split("-")[0];

export function bindHeaderCalls(spec, msg) {
  if (msg?.from !== undefined) spec.slots.call ??= msg.from;
  const contact = msg?.to?.find(entry => entry.call !== undefined);
  if (contact) spec.slots.their_call ??= contact.call;
  return spec;
}

export function exampleSvg(api, layout, theme = layout.default_theme) {
  const slots = Object.fromEntries(layout.slots.filter(key => key in demo).map(key => [key, demo[key]]));
  return api.svg(api.starter_card(JSON.stringify({template: layout.id, theme, slots, by_ref: true})));
}

const contactFields = ["Callsign", "UTC", "Band", "Mode", "Sent", "Received"];

// These layouts already ship in starter pack 1. A card carries its reference,
// field values, and any ordinary drawing chunks the operator adds above it.
export function qsoCards(api, { display, unlock, received, changeLook, layoutControls, openSession, currentSession, availability, profile }) {
  const palette = JSON.parse(api.starter_palette());
  const layouts = palette.templates;
  const form = document.getElementById("qso-form");
  const designerTitle = document.title;
  const unlockButton = document.getElementById("customize");
  document.getElementById("change-look").onclick = changeLook;
  unlockButton.onclick = () => {
    if (received()) unlock(make(true, { blank: true }), "Custom card", true);
    else if (update()) unlock(make(true), layout.label);
  };
  const fields = new Map();
  let session, layout, spec, additions, kept, libraryHeader, pending, message, placeButton, removeButton;
  let cost, setAccent;

  function costs(compact) {
    const expanded = make(true);
    const describe = b => b.length+" bytes · "+airtime(b.length).seconds.toFixed(2)+" s";
    cost.textContent = "By reference "+describe(compact)+" / Expanded "+describe(expanded);
  }
  function contacts() {
    const host = document.createElement("div");
    form.append(host);
    function render() {
      host.replaceChildren();
      (spec.slots.qsos || []).forEach((values,i) => {
        const row = document.createElement("fieldset");
        const legend = document.createElement("legend");
        legend.textContent = "Contact "+(i+1); row.append(legend);
        contactFields.forEach((title,j) => {
          const label = document.createElement("label"), input = document.createElement("input");
          label.textContent = title; input.value = values[j]; input.placeholder = demo.qsos[0][j];
          input.oninput = () => { values[j] = input.value.trim(); update(); };
          label.append(input); row.append(label);
        });
        const remove = document.createElement("button");
        remove.textContent = "Remove contact";
        remove.onclick = () => { spec.slots.qsos.splice(i,1); if (!spec.slots.qsos.length) delete spec.slots.qsos; render(); update(); };
        row.append(remove); host.append(row);
      });
    }
    render();
    button("Add contact", () => { (spec.slots.qsos ||= []).push(["","","","","",""]); render(); update(); host.lastChild.querySelector("input").focus(); });
  }
  function field(title, input) {
    const label = document.createElement("label");
    input.setAttribute("aria-label", title);
    label.append(title, input);
    form.append(label);
    return input;
  }
  function button(title, action) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = title;
    b.onclick = action;
    form.append(b);
    return b;
  }
  function valid(ok) {
    unlockButton.disabled = !ok;
    if (placeButton) placeButton.disabled = !ok;
    if (removeButton) removeButton.disabled = !ok || !additions?.length;
    availability(ok);
  }
  function close() {
    if (spec) {
      const radioCall = document.getElementById("radio-call");
      if (form.contains(radioCall)) document.getElementById("radio-send").before(radioCall.closest("label"));
      document.body.classList.remove("qso-mode");
      document.title = designerTitle;
      layoutControls();
    }
    pending = null;
    spec = session = null;
    document.getElementById("choose-look").hidden = false;
    form.replaceChildren();
    fields.clear();
    valid(true);
  }
  function make(expanded, { apply = false, blank = false } = {}) {
    // A blank DATE or UTC cell shows the current UTC date and time.
    const slots = blank ? {} : { ...spec.slots };
    if (!blank) {
      const now = new Date().toISOString();
      if (layout.slots.includes("date") && !slots.date) slots.date = now.slice(0, 10);
      if (layout.slots.includes("utc") && !slots.utc) slots.utc = now.slice(11, 16).replace(":", "");
    }
    const bytes = api.starter_card(JSON.stringify({...spec, slots, by_ref: !expanded}));
    const doc = JSON.parse(api.decode_json(bytes));
    if (libraryHeader) Object.assign(doc, structuredClone(libraryHeader));
    // Regeneration writes an alpha starter card; keep a received grammar-2 canvas palette in its header.
    if (kept.palette) { const h = doc.chunks.find(c => c.type === "H"); if (h && !h.ops.length) h.ops = structuredClone(kept.palette); }
    // Edits to a filled card keep its reply link and author.
    doc.caps |= kept.caps;
    doc.chunks.splice(1, 0, ...structuredClone(kept.before));
    for (const chunk of additions) {
      for (const op of chunk.ops) if (op[0] === "USE") declareSymbolLibrary(doc, op[1]);
      doc.chunks.push(chunk);
    }
    doc.chunks.push(...structuredClone(kept.after));
    if (blank) doc.caps &= ~(1024 | 16384 | 131072); // SIG/HASH, REF and starter reference
    // A received grammar-2 card stays grammar 2, keeping its message header.
    if (kept.grammar2 && doc.chunks[0]?.type === "H") {
      const [h, ...rest] = doc.chunks;
      Object.assign(doc, { grammar: 2, version: 2, nocrc: false, chunks: rest, canvas: { w: h.w, h: h.h, bg: h.bg, npal: 0, ops: h.ops } });
      if (kept.msg && !blank) doc.msg = structuredClone(kept.msg);
    }
    doc.chunks = doc.chunks.filter(c => {
      if (c.type === "p") return !blank;
      if (c.type !== "r") return true;
      c.ops = c.ops.filter(op => {
        if (op[0] !== "META") return false; // SIG and HASH cover the received bytes.
        if (blank) op[1] = op[1].filter(([key]) => key !== 3);
        return op[1].length > 0;
      });
      return c.ops.length > 0;
    });
    const target = session ??= openSession(bytes);
    if(!apply)return target.preview(doc);
    let declined = false;
    target.update(doc, { confirmEdit: message => { const ok = globalThis.confirm(message) === true; declined = !ok; return ok; } });
    if (declined) throw Object.assign(Error("Edit canceled."), { declined: true });
    return target.encode();
  }
  function update() {
    const previous = structuredClone(spec.slots);
    try {
      for (const [name, input] of fields) {
        if (input.validity.badInput) throw Error("Complete the " + input.labels[0].textContent + " field.");
        if (input.value.trim()) spec.slots[name] = input.value.trim();
        else delete spec.slots[name];
      }
      const compact = make(false, { apply: true });
      costs(compact);
      display(compact,session);
      message.textContent = "";
      valid(true);
      return true;
    } catch (error) {
      if (error.declined) {
        spec.slots = previous;
        for (const [name, input] of fields) input.value = previous[name] ?? "";
        message.textContent = "";
        valid(true);
        return false;
      }
      pending = null;
      valid(false);
      const text = String(error.message || error).replace(/^ERR:/, ""), bad = /"(\w+)": invalid (\w+) value/.exec(text);
      const names = { rst: "Sent and Received reports", rst_s: "Signal report sent", rst_r: "Signal report received", utc: "UTC", band: "Band", mode: "Mode", call: "Callsign" };
      const field = bad && (bad[1] === "qsos" ? bad[2] : bad[1]);
      message.textContent = bad ? "Check the contact's " + (names[field] || field) + "." : text;
      return false;
    }
  }
  function choose(design, { restored, doc, theme, carriedSlots, carriedRecords } = {}) {
    close();
    layout = design;
    session = restored ? currentSession() : null;

    document.body.classList.add("qso-mode");
    document.title = "SCRIBE · Fill";
    layoutControls();
    spec = restored || { template: layout.id, slots: carriedSlots || {}, overrides: {} };
    if (!restored) {
      setTheme(theme);
      const station = profile?.();
      for (const name of ["call", "name", "grid"]) {
        if (layout.slots.includes(name) && station?.[name] && !spec.slots[name]) spec.slots[name] = station[name];
      }
    }
    document.getElementById("choose-look").hidden = true;
    const refAt = doc ? doc.chunks.findIndex(c => c.type === "x" && c.ext_id === 67) : -1;
    const rest = doc ? doc.chunks.slice(refAt + 1) : [];
    additions = rest.filter(c => c.type === "D");
    kept = carriedRecords ?? {caps: (doc?.caps ?? 0) & (32 | 16384), palette: doc?.canvas?.ops?.length ? doc.canvas.ops : undefined, grammar2: doc?.grammar === 2, msg: doc?.msg, before: doc ? doc.chunks.slice(doc.canvas ? 0 : 1, refAt) : [], after: rest.filter(c => c.type !== "D")};
    libraryHeader = doc && {libset: doc.libset, libs: doc.libs, caps: doc.caps};
    cost = document.createElement("output"); cost.id = "template-cost"; form.append(cost);
    const titles = { call: "Your callsign", their_call: "Contact callsign", rst_s: "Signal report sent", rst_r: "Signal report received" };
    const names = [...new Set([...Object.keys(titles), ...layout.slots])].filter(n => layout.slots.includes(n));
    for (const name of names) {
      const s = palette.slots.find(s => s.name === name);
      // Some recipes also name companion records such as equipment, outside the typed slots.
      if (!s) continue;
      if (s.type === "qsos") { contacts(); continue; }
      const input = field(titles[name] || s.label, document.createElement("input"));
      if (s.type === "date") { input.type = "date"; input.min = "2020-01-01"; }
      input.value = spec.slots[name] ?? "";
      input.placeholder = demo[name] || "";
      input.dataset.slot = name;
      fields.set(name, input);
      input.oninput = update;
    }
    const accent = field("Custom accent color", document.createElement("input"));
    accent.type = "color";
    setAccent = () => { accent.value = spec.overrides.accent || palette.themes.find(t => t.id === (spec.theme ?? layout.default_theme)).accent; };
    setAccent();
    accent.oninput = () => { if (kept) kept.palette = undefined; spec.overrides.accent = accent.value; update(); };
    button("Use theme accent", () => { if (kept) kept.palette = undefined; delete spec.overrides.accent; setAccent(); update(); });
    const symbol = field("Library symbol", document.createElement("select"));
    for (const [id, name] of LIB2) symbol.add(new Option(name, id));
    const stroke = field("Symbol color", document.createElement("select"));
    // Paint references are one-based. Pack 1 reserves slots 16–27 for theme roles.
    for (const [paint, title] of [[19, "Theme ink"], [21, "Theme accent"], [24, "Theme heading text"], [1, "Black"], [2, "White"]])
      stroke.add(new Option(title, paint));
    placeButton = button("Place symbol", () => {
      pending = {id: Number(symbol.value), paint: Number(stroke.value)};
      message.textContent = "Tap the card where the symbol should go.";
      document.getElementById("view").scrollIntoView({block: "center"});
    });
    removeButton = button("Remove last addition", () => { additions.pop(); pending = null; update(); });
    message = document.createElement("p");
    message.setAttribute("role", "status");
    form.append(message);
    removeButton.disabled = !additions.length;
    if (restored) costs(session.encode());
    if (!restored) {
      document.getElementById("filename").value = layout.label;
      update();
    }
  }
  function setTheme(theme) {
    if (theme == null || theme === layout.default_theme) delete spec.theme;
    else spec.theme = theme;
  }
  return {
    close,
    get label() { return layout?.label; },
    current() { return spec && { template: layout.id, theme: spec.theme ?? layout.default_theme }; },
    start(design, theme, change = false) {
      if (change && spec && layout.id === design.id) {
        if (theme !== (spec.theme ?? layout.default_theme)) {
          if (kept) kept.palette = undefined;
          setTheme(theme);
          setAccent();
          update();
        }
        return;
      }
      // Changing the layout of a signed card removes its signature: ask first.
      if (change && spec && (session ?? currentSession?.())?.signed && globalThis.confirm(signatureWarning) !== true) return;
      const carriedSlots = change && spec ? Object.fromEntries(
        design.slots.filter(name => name in spec.slots).map(name => [name, spec.slots[name]])
      ) : null;
      choose(design, { theme, carriedSlots, carriedRecords: change && (kept?.before.length || kept?.after.length || kept?.grammar2) ? { ...kept, palette: undefined } : undefined });
    },
    focusField(target) {
      const text = target.closest("text")?.textContent ?? target.closest("path")?.querySelector("title")?.textContent;
      const inputs = [...form.querySelectorAll("input[data-slot], fieldset input")];
      const field = inputs.find(input => text && input.value === text)
        ?? inputs.find(input => !input.value.trim())
        ?? fields.get("message") ?? fields.get("notes") ?? fields.get("greeting");
      field?.focus();
    },
    get active() { return !!spec; },
    missing() {
      if (!spec) return [];
      const names = new Map([...fields].map(([name, input]) => [input, name]));
      const required = requiredFields({ kind: "template", slots: layout.slots });
      const missing = emptyRequired(
        [...form.querySelectorAll("input")].map(input => ({ name: names.get(input), value: input.value })),
        required,
      );
      return missing.map(name => fields.get(name));
    },
    restore(doc) {
      const at = doc.chunks.findIndex(c => c.type === "x" && c.ext_id === 67), ref = doc.chunks[at];
      // An on-air trimmed by-reference card may carry no canvas; the template supplies it.
      const canvasFree = !doc.canvas && at === 0;
      const head = doc.canvas || (canvasFree ? null : doc.chunks[0]);
      const records = c => c.type === "r" && c.ops.every(op => ["META", "SIG", "HASH"].includes(op[0]));
      const headed = doc.canvas ? at >= 0 : canvasFree || (head?.type === "H" && !head.ops.length && at >= 1);
      if (doc.form !== "file" || !headed ||
          doc.chunks.slice(doc.canvas || canvasFree ? 0 : 1, at).some(c => c.type !== "p" && !records(c)) ||
          doc.chunks.slice(at + 1).some(c => c.type !== "D" && c.type !== "p" && !records(c))) return;
      try {
        const restored = JSON.parse(api.starter_read(ref.data.$hex));
        const layout = layouts.find(t => t.id === restored.template);
        if (!layout) return;
        const made = JSON.parse(api.decode_json(api.starter_card(JSON.stringify(restored))));
        const [generated, encodedRef] = [made.canvas || made.chunks[0], made.chunks.find(c => c.type === "x" && c.ext_id === 67)];
        // Keep the received card in the receiver when JS numbers cannot preserve a header varint.
        if (encodedRef.data.$hex !== ref.data.$hex) return;
        if (!head || ["w", "h", "bg"].every(key => head[key] === generated[key])) choose(layout, { restored: bindHeaderCalls(restored, doc.msg), doc });
      } catch { /* Other references open in the regular receiver. */ }
    },
    place(point) {
      if (pending === null) return;
      if (point.some((value, axis) => value < 0 || value >= layout.size[axis])) {
        message.textContent = "Tap inside the card to place the symbol.";
        return;
      }
      additions.push({type: "D", pass: 0, cmode: 0, ops: objectOps(...point, 0, [["STROKE", pending.paint], ["USE", pending.id, [0, 0], 16]])});
      pending = null;
      update();
    },
  };
}
