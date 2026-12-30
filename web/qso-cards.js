import artStyles from "./art-catalog.mjs";
import { artSlotNames, restoreArt } from "./art-styles.mjs";
import { dateField } from "./date-field.mjs";
import { airtime, LIB2, declareSymbolLibrary, objectOps } from "./model.js";
import { emptyRequired, requiredFields } from "./send-check.mjs";
import { designSlots, fillDesignSlots } from "./station.mjs";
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

const artDemo = { ...demo, call: "K2XYZ", their_call: "W1AW", name: "DEMO STATION",
  grid: "FN31PR", their_grid: "FN31PR", freq: "14.250" };
const artLabels = {
  antenna: "Antenna", rig: "Radio", park: "Park", summit: "Summit", category: "Category",
  power: "Power (W)", battery: "Battery (%)", latlon: "Coordinates", serial_s: "Serial sent",
  snr_s: "SNR sent", snr_r: "SNR received", qrp: "QRP",
};

export function exampleCard(api, layout, theme = layout.default_theme) {
  const values = layout.ref ? artDemo : demo;
  const slots = Object.fromEntries(layout.slots.filter(key => key in values).map(key => [key, values[key]]));
  return api.starter_card(JSON.stringify({template: layout.id, theme, ...layout.ref, slots, by_ref: true}));
}

export function exampleSvg(api, layout, theme) {
  return api.svg(exampleCard(api, layout, theme));
}

const contactFields = ["Callsign", "UTC", "Band", "Mode", "Sent", "Received"];

// Art uses the same slot editor as starter cards, with a reference-only preview and save.
export function qsoCards(api, { display, unlock, changeLook, layoutControls, openSession, currentSession, availability, profile, designProfile, headerBytes }) {
  const palette = JSON.parse(api.starter_palette());
  const layouts = palette.templates;
  const form = document.getElementById("qso-form");
  const designerTitle = document.title;
  const unlockButton = document.getElementById("customize");
  document.getElementById("change-look").onclick = changeLook;
  unlockButton.onclick = () => {
    unlock(make(true, { design: true }), layout.label);
  };
  const fields = new Map();
  let session, layout, spec, additions, kept, libraryHeader, libraryMeta, pending, message, placeButton, removeButton;
  let cost, setAccent, expandedSession;

  function updateCost() {
    if (!spec || !session) return;
    const describe = bytes => bytes ? bytes.length + " bytes · " + airtime(bytes.length).seconds.toFixed(2) + " s" : "—";
    cost.textContent = "By reference " + describe(headerBytes(session, designProfile()))
      + (expandedSession ? " / Expanded " + describe(headerBytes(expandedSession)) : "");
  }
  function costs() {
    if (!layout.ref) expandedSession = openSession(make(true));
    updateCost();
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
    unlockButton.hidden = false;
    placeButton = removeButton = pending = null;
    spec = session = expandedSession = null;
    document.getElementById("choose-look").hidden = false;
    form.replaceChildren();
    fields.clear();
    valid(true);
  }
  function make(expanded, { apply = false, design = false, approved = false } = {}) {
    // A blank DATE or UTC cell shows the current UTC date and time.
    const slots = design ? designSlots(spec.slots) : { ...spec.slots };
    if (!design && !layout.ref) {
      const now = new Date().toISOString();
      if (layout.slots.includes("date") && !slots.date) slots.date = now.slice(0, 10);
      if (layout.slots.includes("utc") && !slots.utc) slots.utc = now.slice(11, 16).replace(":", "");
    }
    const bytes = api.starter_card(JSON.stringify({...spec, slots, by_ref: !expanded}));
    const doc = JSON.parse(api.decode_json(bytes));
    if (libraryHeader) Object.assign(doc, structuredClone(libraryHeader));
    // The outer canvas can also define colors used by the author's added artwork.
    if (kept.palette?.length) doc.canvas.ops.push(...structuredClone(kept.palette));
    doc.caps = Number(BigInt(doc.caps) | BigInt(kept.caps));
    doc.chunks.unshift(...structuredClone(kept.before));
    for (const chunk of additions) {
      for (const op of chunk.ops) if (op[0] === "USE") declareSymbolLibrary(doc, op[1]);
      doc.chunks.push(chunk);
    }
    doc.chunks.push(...structuredClone(kept.after));
    if (design) doc.caps = Number(BigInt(doc.caps) & ~131072n);
    if (kept.msg) doc.msg = structuredClone(kept.msg);
    if (design) return doc;
    doc.chunks = doc.chunks.filter(c => {
      if (c.type !== "r") return true;
      c.ops = c.ops.filter(op => op[0] !== "SIG" && op[0] !== "HASH");
      return c.ops.length > 0;
    });
    const target = session ??= openSession(bytes, libraryMeta);
    if(!apply)return target.preview(doc);
    let declined = false;
    target.update(doc, { confirmEdit: message => { const ok = approved || globalThis.confirm(message) === true; declined = !ok; return ok; } });
    if (declined) throw Object.assign(Error("Edit canceled."), { declined: true });
    return target.encode();
  }
  function slotKey(name, slots) {
    return layout.ref ? (artSlotNames(name).find(key => Object.hasOwn(slots, key)) ?? name) : name;
  }
  function update(name, approved = false) {
    const previous = structuredClone(spec.slots);
    try {
      const input = fields.get(name);
      if (input?.validity.badInput) throw Error("Complete the " + input.labels[0].textContent + " field.");
      if (input && input.value !== String(spec.slots[slotKey(name, spec.slots)] ?? "")) {
        const value = input.value.trim();
        if (layout.ref) {
          for (const key of artSlotNames(name)) delete spec.slots[key];
        }
        // Named SOTA associations have a legacy text slot. The typed slot takes an index.
        const key = layout.ref && name === "summit" && /^(?=[A-Z0-9]*[A-Z])[A-Z0-9]+\/[A-Z]{2}-\d{3}$/.test(value)
          ? "summit_ref" : name;
        if (value) spec.slots[key] = value;
        else delete spec.slots[key];
      }
      const compact = make(false, { apply: true, approved: approved === true });
      costs();
      display(compact,session);
      message.textContent = "";
      valid(true);
      return true;
    } catch (error) {
      if (error.declined) {
        spec.slots = previous;
        for (const [name, input] of fields) input.value = previous[slotKey(name, previous)] ?? "";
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
  function choose(design, { restored, doc, theme, carriedSlots, carriedRecords, meta, previousSession } = {}) {
    close();
    layout = design;
    session = restored ? currentSession() : previousSession;
    libraryMeta = meta;

    document.body.classList.add("qso-mode");
    document.title = "SCRIBE · Fill";
    layoutControls();
    spec = restored || { template: layout.id, ...layout.ref, slots: carriedSlots || {}, overrides: {} };
    if (!restored) {
      setTheme(theme);
      const station = profile?.();
      for (const name of ["call", "name", "qth", "grid"]) {
        if (layout.slots.includes(name) && station?.[name] && !spec.slots[name]) spec.slots[name] = station[name];
      }
    }
    document.getElementById("choose-look").hidden = true;
    const refAt = doc ? doc.chunks.findIndex(c => c.type === "x" && c.ext_id === 67) : -1;
    const rest = doc ? doc.chunks.slice(refAt + 1) : [];
    additions = rest.filter(c => c.type === "D");
    kept = carriedRecords ?? {caps: (doc?.caps ?? 0) & (32 | 16384), palette: doc?.canvas?.ops, msg: doc?.msg, before: doc ? doc.chunks.slice(doc.chunks[0]?.type === "H" ? 1 : 0, refAt) : [], after: rest.filter(c => c.type !== "D")};
    libraryHeader = doc && {libset: doc.libset, libs: doc.libs, caps: doc.caps};
    cost = document.createElement("output"); cost.id = "template-cost"; form.append(cost);
    const titles = { call: "Your callsign", their_call: "Contact callsign", rst_s: "Signal report sent", rst_r: "Signal report received" };
    const names = [...new Set([...Object.keys(titles), ...layout.slots])].filter(n => layout.slots.includes(n));
    for (const name of names) {
      const s = palette.slots.find(s => s.name === name)
        ?? (layout.ref && artLabels[name] && { label: artLabels[name] });
      // Some recipes also name companion records such as equipment, outside the typed slots.
      if (!s) continue;
      if (s.type === "qsos") { contacts(); continue; }
      const input = field(titles[name] || s.label, document.createElement(name === "qrp" ? "select" : "input"));
      if (name === "qrp") input.append(new Option("", ""), new Option("Yes", "1"), new Option("No", "0"));
      input.value = spec.slots[slotKey(name, spec.slots)] ?? "";
      input.placeholder = (layout.ref ? artDemo : demo)[name] || "";
      input.dataset.slot = name;
      if (s.type === "date") dateField(input);
      fields.set(name, input);
      input.oninput = () => update(name);
    }
    unlockButton.hidden = !!layout.ref;
    if (!layout.ref) customization();
    message = document.createElement("p");
    message.setAttribute("role", "status");
    form.append(message);
    if (restored) costs();
    if (!restored) {
      document.getElementById("filename").value = layout.label;
      update(undefined, Boolean(previousSession?.signed));
    }
  }
  function customization() {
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
    removeButton.disabled = !additions.length;
  }
  function setTheme(theme) {
    if (theme == null || theme === layout.default_theme) delete spec.theme;
    else spec.theme = theme;
  }
  return {
    close, updateCost,
    get label() { return layout?.label; },
    current() { return spec && { template: layout.id, ...layout.ref, theme: spec.theme ?? layout.default_theme }; },
    start(design, theme, change = false) {
      if (change && layout.ref && layout.id === design.id && layout.ref.style === design.ref?.style) {
        const before = new Map(layout.ref.switches), after = new Map(design.ref.switches);
        const changed = [13, 14].filter(key => before.get(key) !== after.get(key));
        if (!changed.length) return;
        const doc = session.model;
        const ref = doc.chunks.find(c => c.type === "x" && c.ext_id === 67);
        const received = JSON.parse(api.starter_read(ref.data.$hex));
        const switches = (received.switches ?? []).filter(([key]) => !changed.includes(key));
        for (const key of changed) if (after.has(key)) switches.push([key, after.get(key)]);
        // Keep every other received switch verbatim, including explicit defaults.
        received.switches = received.received_switches = switches;
        const card = api.starter_card(JSON.stringify(received));
        ref.data = JSON.parse(api.decode_json(card)).chunks.find(c => c.ext_id === 67).data;
        if (session.update(doc)) {
          this.restore(session.model);
          display(session.encode(), session);
        }
        return;
      }
      if (change && spec && !layout.ref && !design.ref && layout.id === design.id) {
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
        design.slots.flatMap(name => {
          const names = design.ref || layout.ref ? artSlotNames(name) : [name];
          const key = names.find(key => Object.hasOwn(spec.slots, key));
          if (!design.ref && name === "power_w" && key === "power") {
            const whole = /^(\d+)(?:\.0*)?$/.exec(spec.slots[key]);
            return whole ? [[name, whole[1]]] : [];
          }
          return key ? [[design.ref ? key : name, spec.slots[key]]] : [];
        })
      ) : null;
      choose(design, { theme, carriedSlots, previousSession: change ? session : undefined, meta: change ? session?.meta : undefined, carriedRecords: change && (kept?.before.length || kept?.after.length || kept?.msg) ? { ...kept, palette: undefined } : undefined });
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
      const records = c => c.type === "r" && c.ops.every(op => ["META", "SIG", "HASH", "VCARD", "GRID", "GEO"].includes(op[0]));
      const headed = doc.canvas ? at >= 0 : canvasFree || (head?.type === "H" && !head.ops.length && at >= 1);
      if (doc.form !== "file" || !headed ||
          doc.chunks.slice(doc.canvas || canvasFree ? 0 : 1, at).some(c => c.type !== "p" && !records(c)) ||
          doc.chunks.slice(at + 1).some(c => c.type !== "D" && c.type !== "p" && !records(c))) return;
      try {
        const restored = JSON.parse(api.starter_read(ref.data.$hex));
        const layout = restoreArt(artStyles, restored) ?? layouts.find(t => t.id === restored.template);
        if (!layout) return;
        const made = JSON.parse(api.decode_json(api.starter_card(JSON.stringify(restored))));
        const [generated, encodedRef] = [made.canvas ?? made.chunks[0], made.chunks.find(c => c.type === "x" && c.ext_id === 67)];
        // Keep the received card in the receiver when JS numbers cannot preserve a header varint.
        if (encodedRef.data.$hex !== ref.data.$hex) return;
        if (!head || ["w", "h", "bg"].every(key => head[key] === generated[key])) {
          if (!doc.msg?.from && !doc.msg?.to) restored.slots = fillDesignSlots(restored.slots, designProfile(), layout.slots);
          choose(layout, { restored: bindHeaderCalls(restored, doc.msg), doc });
        }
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
