import {PRESETS, savedSetups} from "./saved-library.mjs";
import { station } from "./station.mjs";

const $ = id => document.getElementById(id);
let api;
let pendingPreset;
// The manifest is the issued library. Override examples only at presentation.
const placeholderExamples = {
  their_name: "Field Station",
  park_ref: "K-0000",
  summit_ref: "W1/XX-001",
  iota_ref: "",
  event: "Field meetup",
  venue: "Convention Hall, Newington",
  exch_s: "001 A 72 CT",
  exch_r: "001 A 72 CT",
  operator: "K2XYZ",
  url: "",
  club: "Training Radio Club",
};
export function chooseSavedSetup(id) {
  const picker = $("preset-choice");
  if (!picker.onchange) { pendingPreset = id; return; }
  picker.value = id;
  picker.dispatchEvent(new Event("change"));
}

export function starterSpec() {
  const slots = {};
  for (const key of ["call", "name", "qth", "grid"]) {
    const value = $("slot-" + key).value.trim();
    if (value) slots[key] = value;
  }
  for (const input of document.querySelectorAll("input[data-slot]")) {
    if (input.validity.badInput) throw Error("Complete " + input.labels[0].textContent + ".");
    if (input.value.trim()) slots[input.dataset.slot] = input.value.trim();
  }
  const rows = Array.from($("qso-rows").querySelectorAll("fieldset"), row =>
    Array.from(row.querySelectorAll("input"), input => input.value.trim()));
  if (rows.length) slots.qsos = rows;
  return {template: Number($("tpl").value), theme: Number($("theme").value), by_ref: $("byref").checked,
    overrides: {accent: $("accent").value}, slots};
}

export function previewStarter() {
  if (!api?.ready() || $("templates").hidden) return;
  const selected = $("tpl").selectedOptions[0];
  $("make-card").disabled = $("template-send").disabled = true;
  $("template-picture").replaceChildren();
  if (!selected) { $("template-description").textContent = "No matching templates."; return; }
  $("template-description").textContent = selected.dataset.description;
  try {
    const bytes = api.cardOf({...starterSpec(), by_ref: false});
    $("template-picture").innerHTML = api.viewOf(bytes, 0, 0, null).svg;
    $("card-status").textContent = "";
    $("make-card").disabled = $("template-send").disabled = false;
  } catch (error) { $("card-status").textContent = error.message; }
}


export function bindStarterLibrary(manifest, coreApi) {
  // A saved setup holds station overrides. Untouched fields follow My station on reuse.
  api = coreApi;
  const picker = $("preset-choice");
  const layoutFor = () => manifest.templates.find(t => t.id === Number($("tpl").value));
  const slotDefs = new Map(Object.values(manifest.slots).map(s => [s.name, s]));
  function contactRow(values) {
    const box = document.createElement("fieldset");
    box.className = "input-grid";
    const legend = document.createElement("legend");
    legend.textContent = "Contact";
    box.append(legend);
    for (const [i, title] of ["Callsign", "UTC", "Band", "Mode", "Sent", "Received"].entries()) {
      const label = document.createElement("label"), input = document.createElement("input");
      label.textContent = title; input.value = values[i] || ""; input.maxLength = 80;
      label.append(input); box.append(label);
    }
    const remove = document.createElement("button");
    remove.type = "button"; remove.textContent = "Remove contact";
    remove.onclick = () => { box.remove(); previewStarter(); };
    box.append(remove);
    $("qso-rows").insertBefore(box, $("qso-rows").lastChild);
  }
  function drawFields(values = {}) {
    const primary = $("contact-fields"), more = $("other-fields"), qsos = $("qso-rows");
    primary.replaceChildren(); more.replaceChildren(); qsos.replaceChildren();
    const names = layoutFor()?.slots || [];
    const common = ["their_call", "rst_s", "rst_r", "band", "mode", "utc"];
    const titles = {their_call: "Contact callsign", rst_s: "Report sent", rst_r: "Report received"};
    for (const name of [...new Set([...common, ...names])]) {
      const slot = slotDefs.get(name);
      if (!names.includes(name) || !slot || ["call", "name", "qth", "grid", "qsos"].includes(name)) continue;
      const label = document.createElement("label"), input = document.createElement("input");
      label.textContent = titles[name] || slot.label;
      input.dataset.slot = name; input.maxLength = 240; input.value = values[name] || "";
      input.placeholder = placeholderExamples[name] ?? slot.example ?? "";
      if (slot.type === "date") input.type = "date";
      if (["uint", "utc"].includes(slot.type)) input.inputMode = "numeric";
      if (slot.type === "freq") input.inputMode = "decimal";
      label.append(input);
      (common.includes(name) ? primary : more).append(label);
    }
    if (names.includes("qsos")) {
      const add = document.createElement("button");
      add.type = "button"; add.textContent = "Add contact";
      add.onclick = () => { contactRow([]); qsos.querySelector("fieldset:last-of-type input").focus(); previewStarter(); };
      qsos.append(add);
      for (const valuesRow of values.qsos || []) contactRow(valuesRow);
    }
    $("more-card-fields").hidden = !more.childElementCount && !qsos.childElementCount;
  }
  function renderPicker(id = "") {
    const rows = savedSetups().sort((a,b) => Number(b.favorite) - Number(a.favorite));
    picker.replaceChildren(new Option(rows.length ? "Choose a saved setup" : "No saved setups yet", ""),
      ...rows.map(row => new Option((row.favorite ? "★ " : "") + row.name, row.id)));
    picker.value = id;
    picker.closest(".preset-bar").hidden = rows.length === 0;
    $("remove-preset").hidden = !picker.value;
    $("pin-preset").setAttribute("aria-pressed", Boolean(rows.find(row => row.id === id)?.favorite));
  }
  function filterTemplates(selected) {
    const q = $("template-search").value.trim().toLowerCase();
    const items = manifest.templates.filter(t => (t.label + " " + t.key).toLowerCase().includes(q));
    $("tpl").replaceChildren(...items.map(t => {
      const option = new Option(t.label, t.id);
      option.dataset.description = t.desc;
      return option;
    }));
    if (items.some(t => t.id === Number(selected))) $("tpl").value = selected;
  }
  function report(fn) {
    return () => { try { fn(); } catch (error) { $("card-status").textContent = error.message; } };
  }
  function save(favoriteClick) {
    const spec = starterSpec();
    api.cardOf(spec);
    if (!spec.template) throw Error("Choose a template first.");
    const data = station();
    for (const key of ["call", "name", "qth", "grid"]) {
      if ($("slot-" + key).value.trim() === (data[key] || "")) delete spec.slots[key];
      else spec.slots[key] = $("slot-" + key).value.trim();
    }
    const rows = savedSetups();
    const existing = rows.find(row => row.id === picker.value);
    const name = $("preset-name").value.trim() || $("tpl").selectedOptions[0].text;
    const id = existing?.name === name ? existing.id : crypto.randomUUID();
    const favorite = favoriteClick ? !existing?.favorite : Boolean(existing?.favorite);
    const updated = [{id, name, favorite, spec}, ...rows.filter(row => row.id !== id)];
    if (updated.length > 48) throw Error("Remove a saved setup before adding another.");
    localStorage.setItem(PRESETS, JSON.stringify(updated));
    renderPicker(id);
    $("preset-name").value = name;
    $("card-status").textContent = favorite ? "Saved to favorite templates." : "Template setup saved.";
  }
  picker.onchange = report(() => {
    const row = savedSetups().find(row => row.id === picker.value);
    renderPicker(picker.value);
    if (!row) { $("preset-name").value = ""; return; }
    const { spec } = row;
    $("template-search").value = "";
    filterTemplates(spec.template);
    drawFields(spec.slots);
    $("theme").value = spec.theme;
    $("accent").value = spec.overrides.accent;
    $("byref").checked = spec.by_ref;
    const values = {...station(), ...spec.slots};
    for (const key of ["call", "name", "qth", "grid"]) $("slot-" + key).value = values[key] || "";
    $("preset-name").value = row.name;
    previewStarter();
  });
  $("save-preset").onclick = report(() => save(false));
  $("pin-preset").onclick = report(() => save(true));
  $("remove-preset").onclick = report(() => {
    if (!picker.value || !window.confirm("Remove this saved template setup?")) return;
    localStorage.setItem(PRESETS, JSON.stringify(savedSetups().filter(row => row.id !== picker.value)));
    renderPicker();
    $("preset-name").value = "";
    $("card-status").textContent = "Saved setup removed.";
  });
  filterTemplates($("tpl").value);
  drawFields();
  report(renderPicker)();
  if (pendingPreset) { chooseSavedSetup(pendingPreset); pendingPreset = null; }
  $("template-search").oninput = report(() => {
    const previous = $("tpl").value;
    filterTemplates(previous);
    if ($("tpl").value !== previous) drawFields();
    renderPicker(); $("preset-name").value = "";
    previewStarter();
  });
  $("tpl").onchange = report(() => { renderPicker(); drawFields(); $("preset-name").value = ""; previewStarter(); });
  let frame;
  document.querySelector(".template-form").addEventListener("input", event => {
    if (["template-search", "preset-name", "tpl"].includes(event.target.id)) return;
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(previewStarter);
  });
}
