import { LIB2, declareSymbolLibrary, objectOps } from "./model.js";

// These layouts already ship in starter pack 1. A card carries its reference,
// field values, and any ordinary drawing chunks the operator adds above it.
export function qsoCards(api, { display, unlock, blank }) {
  const palette = JSON.parse(api.starter_palette());
  const layouts = palette.templates.filter(t => ["minimal-l", "minimal-p", "classic-l-nomap"].includes(t.key));
  const picker = document.getElementById("qso-layout");
  const form = document.getElementById("qso-form");
  const fields = new Map();
  let layout, spec, additions, libraryHeader, pending, message, unlockButton, placeButton, removeButton;

  for (const t of layouts) picker.add(new Option(t.label, t.id));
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
    for (const id of ["save", "export", "save-new"]) document.getElementById(id).disabled = !ok;
    if (unlockButton) unlockButton.disabled = !ok;
    if (placeButton) placeButton.disabled = !ok;
    if (removeButton) removeButton.disabled = !ok || !additions?.length;
  }
  function close() {
    pending = null;
    spec = null;
    picker.value = "";
    form.replaceChildren();
    fields.clear();
    document.body.classList.remove("qso-mode");
    valid(true);
  }
  function make(expanded) {
    const bytes = api.starter_card(JSON.stringify({...spec, by_ref: !expanded}));
    const doc = JSON.parse(api.decode_json(bytes));
    if (libraryHeader) Object.assign(doc, structuredClone(libraryHeader));
    for (const chunk of additions) {
      for (const op of chunk.ops) if (op[0] === "USE") declareSymbolLibrary(doc, op[1]);
      doc.chunks.push(chunk);
    }
    return api.encode(JSON.stringify(doc));
  }
  function update() {
    try {
      for (const [name, input] of fields) {
        if (input.validity.badInput) throw Error("Complete the " + input.labels[0].textContent + " field.");
        if (input.value.trim()) spec.slots[name] = input.value.trim();
        else delete spec.slots[name];
      }
      display(make(false));
      message.textContent = "";
      valid(true);
      return true;
    } catch (error) {
      pending = null;
      valid(false);
      message.textContent = String(error.message || error);
      return false;
    }
  }
  function choose(design, restored, doc) {
    close();
    layout = design;
    picker.value = layout.id;
    document.body.classList.add("qso-mode");
    spec = restored || { template: layout.id, slots: {}, overrides: {} };
    additions = doc?.chunks.slice(2) || [];
    libraryHeader = doc && {libset: doc.libset, libs: doc.libs, caps: doc.caps};
    const help = document.createElement("p");
    help.textContent = "The base artwork is locked. Fill in the contact and choose a theme. Tap Place symbol, then tap the card. Open the template in the editor to change the base artwork.";
    form.append(help);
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
      const input = field(titles[name] || s.label, document.createElement("input"));
      if (s.type === "date") { input.type = "date"; input.min = "2020-01-01"; }
      input.value = spec.slots[name] ?? "";
      input.placeholder = s.example;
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
    theme.onchange = () => { spec.theme = Number(theme.value); setAccent(); update(); };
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
    if (!restored) {
      document.getElementById("filename").value = layout.label;
      update();
    }
  }
  picker.onchange = () => {
    const layout = layouts.find(t => t.id === Number(picker.value));
    if (layout) choose(layout);
    else blank();
  };
  return {
    close,
    get active() { return !!spec; },
    restore(doc) {
      const [head, ref, ...rest] = doc.chunks;
      if (doc.form !== "file" || head?.type !== "H" || head.ops.length || ref?.type !== "x" || ref.ext_id !== 67 ||
          rest.some(c => c.type !== "D")) return;
      try {
        const restored = JSON.parse(api.starter_read(ref.data.$hex));
        const layout = layouts.find(t => t.id === restored.template);
        if (!layout) return;
        const generated = JSON.parse(api.decode_json(api.starter_card(JSON.stringify(restored)))).chunks[0];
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
