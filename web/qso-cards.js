import { airtime, LIB2, declareSymbolLibrary, objectOps } from "./model.js";
import { emptyRequired, requiredFields } from "./send-check.mjs";

const families = {classic:"Classic QSL", minimal:"Minimal QSL", contest:"Contest", pota:"Parks on the Air",
  sota:"Summits on the Air", dx:"DX", sat:"Satellite", holiday:"Holiday", swl:"Shortwave listener",
  ft8:"FT8", eyeball:"In-person contact"};
const demo = {call:"DEMO1", their_call:"DEMO2", name:"Alex", their_name:"Sam", grid:"FN31", their_grid:"EM85",
  date:"2026-06-13", utc:"1430", band:"20 m", mode:"SSB", rst_s:"59", rst_r:"57", qth:"Sample Ridge",
  park_ref:"EX-0001", summit_ref:"EX/AA-001", event:"Field meetup", venue:"Example Hall", satellite:"DemoSat",
  greeting:"Thanks for the contact", contest:"Summer Sprint", freq:"14.230", power_w:"5", year:"2026",
  rig_text:"Field radio", ant_text:"Dipole", heard:"DEMO2", pass_utc:"1430", score:"120", message:"Hello from the field",
  qsos:[["DEMO2","1430","20 m","SSB","59","57"],["DEMO3","1505","40 m","CW","579","599"]]};
const contactFields = ["Callsign", "UTC", "Band", "Mode", "Sent", "Received"];

// These layouts already ship in starter pack 1. A card carries its reference,
// field values, and any ordinary drawing chunks the operator adds above it.
export function qsoCards(api, { display, unlock, blank, openSession, currentSession, availability, profile }) {
  const palette = JSON.parse(api.starter_palette());
  const layouts = palette.templates;
  const picker = document.getElementById("qso-layout");
  const form = document.getElementById("qso-form");
  const fields = new Map();
  let session, layout, spec, additions, kept, libraryHeader, pending, message, unlockButton, placeButton, removeButton;
  let carriedSlots = null;

  const search = document.getElementById("template-search");
  let cost;
  function options() {
    const current = spec?.template;
    picker.replaceChildren(new Option("Choose a design…", ""));
    const groups = new Map();
    for (const t of layouts) {
      const name = families[t.key.split("-")[0]] || "Other";
      if (t.id !== current && !(t.label+" "+t.key+" "+name+" "+t.orientation).toLowerCase().includes(search.value.trim().toLowerCase())) continue;
      if (!groups.has(name)) {
        const group = document.createElement("optgroup");
        group.label = name;
        groups.set(name, group);
        picker.append(group);
      }
      groups.get(name).append(new Option(t.label,t.id));
    }
    picker.value = current ?? "";
  }
  search.oninput = options;
  options();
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
    if (unlockButton) unlockButton.disabled = !ok;
    if (placeButton) placeButton.disabled = !ok;
    if (removeButton) removeButton.disabled = !ok || !additions?.length;
    availability(ok);
  }
  function close() {
    pending = null;
    spec = session = null;
    picker.value = "";
    form.replaceChildren();
    fields.clear();
    document.body.classList.remove("qso-mode");
    valid(true);
  }
  function make(expanded,apply=false) {
    // A blank DATE or UTC cell shows the current UTC date and time.
    const now = new Date().toISOString(), slots = { ...spec.slots };
    if (layout.slots.includes("date") && !slots.date) slots.date = now.slice(0, 10);
    if (layout.slots.includes("utc") && !slots.utc) slots.utc = now.slice(11, 16).replace(":", "");
    const bytes = api.starter_card(JSON.stringify({...spec, slots, by_ref: !expanded}));
    const doc = JSON.parse(api.decode_json(bytes));
    if (libraryHeader) Object.assign(doc, structuredClone(libraryHeader));
    // A reply link (REF) and author records ride along unchanged.
    doc.caps |= kept.caps;
    doc.chunks.splice(1, 0, ...structuredClone(kept.before));
    for (const chunk of additions) {
      for (const op of chunk.ops) if (op[0] === "USE") declareSymbolLibrary(doc, op[1]);
      doc.chunks.push(chunk);
    }
    doc.chunks.push(...structuredClone(kept.after));
    const target = session ??= openSession(bytes);
    if(!apply)return target.preview(doc);
    target.update(doc);
    return target.encode();
  }
  function update() {
    try {
      for (const [name, input] of fields) {
        if (input.validity.badInput) throw Error("Complete the " + input.labels[0].textContent + " field.");
        if (input.value.trim()) spec.slots[name] = input.value.trim();
        else delete spec.slots[name];
      }
      const compact = make(false,true);
      costs(compact);
      display(compact,session);
      message.textContent = "";
      valid(true);
      return true;
    } catch (error) {
      pending = null;
      valid(false);
      const text = String(error.message || error).replace(/^ERR:/, ""), bad = /"(\w+)": invalid (\w+) value/.exec(text);
      const names = { rst: "Sent and Received reports", rst_s: "Signal report sent", rst_r: "Signal report received", utc: "UTC", band: "Band", mode: "Mode", call: "Callsign" };
      const field = bad && (bad[1] === "qsos" ? bad[2] : bad[1]);
      message.textContent = bad ? "Check the contact's " + (names[field] || field) + "." : text;
      return false;
    }
  }
  function choose(design, restored, doc) {
    close();
    layout = design;
    session = restored ? currentSession() : null;

    document.body.classList.add("qso-mode");
    spec = restored || { template: layout.id, slots: carriedSlots || {}, overrides: {} };
    if (!restored) {
      const station = profile?.();
      for (const name of ["call", "name", "grid"]) {
        if (layout.slots.includes(name) && station?.[name] && !spec.slots[name]) spec.slots[name] = station[name];
      }
    }
    options();
    const refAt = doc ? doc.chunks.findIndex(c => c.type === "x" && c.ext_id === 67) : -1;
    const rest = doc ? doc.chunks.slice(refAt + 1) : [];
    additions = rest.filter(c => c.type === "D");
    kept = {caps: (doc?.caps ?? 0) & (32 | 16384), before: doc ? doc.chunks.slice(1, refAt) : [], after: rest.filter(c => c.type !== "D")};
    libraryHeader = doc && {libset: doc.libset, libs: doc.libs, caps: doc.caps};
    const help = document.createElement("p");
    help.textContent = "The base artwork is locked. Fill in the contact and choose a theme. Tap Place symbol, then tap the card. Open the template in the editor to change the base artwork.";
    form.append(help);
    const sampleSlots = Object.fromEntries(layout.slots.filter(k => k in demo).map(k => [k,demo[k]]));
    const example = document.createElement("details");
    example.open = false;
    const caption = document.createElement("summary"); caption.textContent = "Filled example";
    const image = document.createElement("img");
    image.alt = layout.label+" with fictional contact details";
    image.src = "data:image/svg+xml;charset=utf-8,"+encodeURIComponent(api.svg(api.starter_card(JSON.stringify({template:layout.id,slots:sampleSlots,by_ref:true}))));
    example.append(caption,image); form.append(example);
    cost = document.createElement("output"); cost.id = "template-cost"; form.append(cost);
    const titles = { call: "Your callsign", their_call: "Contact callsign", rst_s: "Signal report sent", rst_r: "Signal report received" };
    const names = [...new Set([...Object.keys(titles), ...layout.slots])].filter(n => layout.slots.includes(n));
    const preview = document.createElement("a");
    preview.href = "#view";
    preview.textContent = "View card";
    form.append(preview);
    for (const name of names) {
      const s = palette.slots.find(s => s.name === name);
      // Some recipes also name companion records such as equipment, outside the typed slots.
      if (!s) continue;
      if (s.type === "qsos") { contacts(); continue; }
      const input = field(titles[name] || s.label, document.createElement("input"));
      if (s.type === "date") { input.type = "date"; input.min = "2020-01-01"; }
      input.value = spec.slots[name] ?? "";
      input.placeholder = demo[name] || "";
      fields.set(name, input);
      input.oninput = update;
    }
    const theme = field("Theme", document.createElement("select"));
    for (const t of palette.themes) theme.add(new Option(t.label, t.id));
    theme.value = spec.theme ?? layout.default_theme;
    const accent = field("Custom accent color", document.createElement("input"));
    accent.type = "color";
    const setAccent = () => { accent.value = spec.overrides.accent || palette.themes.find(t => t.id === Number(theme.value)).accent; };
    setAccent();
    theme.onchange = () => { if (Number(theme.value) === layout.default_theme) delete spec.theme; else spec.theme = Number(theme.value); setAccent(); update(); };
    accent.oninput = () => { spec.overrides.accent = accent.value; update(); };
    button("Use theme accent", () => { delete spec.overrides.accent; setAccent(); update(); });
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
    unlockButton = button("Open template in editor", () => {
      if (update()) unlock(make(true), layout.label);
    });
    removeButton.disabled = !additions.length;
    if (restored) costs(session.encode());
    if (!restored) {
      document.getElementById("filename").value = layout.label;
      update();
    }
  }
  picker.onchange = () => {
    const layout = layouts.find(t => t.id === Number(picker.value));
    // Carry the entered field values over to the next design where it has the same field.
    const kept = spec && structuredClone(spec.slots);
    if (layout) {
      carriedSlots = kept ? Object.fromEntries(layout.slots.filter(name => name in kept).map(name => [name, kept[name]])) : null;
      choose(layout);
      carriedSlots = null;
    }
    else blank();
  };
  return {
    close,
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
      const [head] = doc.chunks;
      const at = doc.chunks.findIndex(c => c.type === "x" && c.ext_id === 67), ref = doc.chunks[at];
      const metaOnly = c => c.type === "r" && c.ops.every(op => op[0] === "META");
      if (doc.form !== "file" || head?.type !== "H" || head.ops.length || at < 1 ||
          doc.chunks.slice(1, at).some(c => c.type !== "p") ||
          doc.chunks.slice(at + 1).some(c => c.type !== "D" && !metaOnly(c))) return;
      try {
        const restored = JSON.parse(api.starter_read(ref.data.$hex));
        const layout = layouts.find(t => t.id === restored.template);
        if (!layout) return;
        const [generated, encodedRef] = JSON.parse(api.decode_json(api.starter_card(JSON.stringify(restored)))).chunks;
        // Keep the received card in the receiver when JS numbers cannot preserve a header varint.
        if (encodedRef.data.$hex !== ref.data.$hex) return;
        if (["w", "h", "bg"].every(key => head[key] === generated[key])) choose(layout, restored, doc);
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
