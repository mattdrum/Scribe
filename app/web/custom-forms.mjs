import {answerLines, removeReview, reviewedForms, stageResponse, stagedResponse} from "./form-bulletin.mjs";
import {bindStation, designAnswers, profileAnswers} from "./station.mjs";
import { FILE_CAP, MAX_FIELDS, answersOf, controls, demo, makeForm, readForm, schemaOf } from "./custom-form-model.mjs";

import {LEGACY_KEY, SAVED_CAP, openReceivedResponse, responseShelfWithWarning} from "./response-store.mjs";
import {KEY, LIB_MAX, LIB_CAP, libraryEntries} from "./saved-library.mjs";

const $ = id => document.getElementById(id);
const embedded = window.frameElement?.id === "desktop-forms" ? window.frameElement : null;
if (embedded) {
  document.body.classList.add("embedded-forms");
  const beforeReplace = event => { if (!leave()) event.preventDefault(); };
  window.addEventListener("pageshow", () => embedded.addEventListener("replaceform", beforeReplace));
  window.addEventListener("pagehide", () => embedded.removeEventListener("replaceform", beforeReplace));
}
const nativeAndroid = Boolean(window.__TAURI_INTERNALS__) && /Android/u.test(navigator.userAgent);
let activeResponseId = null;
let activeReviewToken;
let responseIndex = [];
let schema = null;
let responseVersion = null;
let draftMetadata = null;
let receivedDesign = null;
let designRows = [];
let generation = 0;
let answerReaders = [];
let dirty = false;
let previewReturn = null;

function el(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}
function input(type, value = "", max) {
  const node = el("input");
  node.type = type;
  if (type === "checkbox") node.checked = value === true;
  else node.value = value;
  if (max) node.maxLength = max;
  return node;
}
function labeled(text, node) {
  const label = el("label", text + " ");
  if (node.type === "checkbox") label.className = "check";
  label.append(node);
  return label;
}
function select(items, value) {
  const node = el("select");
  for (const [key, name] of items) {
    const option = el("option", name);
    option.value = key;
    node.append(option);
  }
  node.value = value;
  return node;
}
function button(text, action) {
  const node = el("button", text);
  node.type = "button";
  node.addEventListener("click", action);
  return node;
}
function scene(name) {
  for (const id of ["home", "design", "fill", "preview", "saved"]) $(id).hidden = id !== name;
  $("status").hidden = name === "preview";
  $("design-library").hidden = name !== "home" && name !== "design";
  $("open-saved").hidden = name === "saved";
  if (name === "home") listReviews();
  window.scrollTo(0, 0);
}
function status(message) { $(previewReturn ? "preview-status" : "status").textContent = message; }
function action(fn) {
  return async () => {
    try { await fn(); } catch (error) {
      status(error.message);
      $(previewReturn ? "preview-status" : "status").scrollIntoView({ block: "nearest" });
    }
  };
}
function leave() {
  if (dirty && !window.confirm("Discard changes that haven’t been saved?")) return false;
  dirty = false;
  return true;
}
window.addEventListener("beforeunload", event => {
  if (dirty) { event.preventDefault(); event.returnValue = true; }
});
for (const id of ["design", "fill"]) $(id).addEventListener("input", event => { if (event.target.id !== "field-choice") dirty = true; });

function pickField(index) {
  for (const [i, record] of designRows.entries()) {
    record.row.hidden = i !== index;
    if (i === index) record.row.querySelectorAll("[data-growing]").forEach(grow);
  }
  $("field-choice").selectedIndex = index;
}
function validateButtons(ids, check) {
  let reason = "";
  try { check(); } catch (error) { reason = error.message; }
  for (const id of ids) {
    $(id).disabled = Boolean(reason);
    $(id).dataset.reason = reason;
  }
}
function designActions() {
  $("add-field").disabled = designRows.length >= MAX_FIELDS;
  $("add-field").dataset.reason = "A form can hold up to 24 fields";
  validateButtons(["save-design", "export-design", "preview-design", "fill-design"], () => schemaOf(draft()));
}
function answerActions() {
  validateButtons(["save-response", "store-response", "review-filled", "store-preview-response", "prepare-bulletin", "save-preview-response"],
    () => answersOf(schema, currentAnswers()));
}
$("design").addEventListener("input", designActions);
$("fill").addEventListener("input", answerActions);
function fieldOptions(index) {
  designActions();
  $("field-choice").replaceChildren(...designRows.map(({name}, i) =>
    new Option(`${i + 1}. ${name.value || "Untitled field"}`)));
  pickField(index);
}
$("field-choice").onchange = event => pickField(event.target.selectedIndex);

function addField(field = { id: "", label: "", type: "text", required: false }) {
  if (designRows.length >= MAX_FIELDS) throw new Error("This form already has 24 fields.");
  const row = el("fieldset");
  const number = ++generation;
  row.append(el("legend", `Field ${number}`));
  const key = input("text", field.id, 32);
  const name = input("text", field.label, 100);
  const initialName = name.value;
  const type = select(Object.entries(controls), field.type);
  const roleLabel = $("field-role").content.firstElementChild.cloneNode(true);
  const role = roleLabel.querySelector("select");
  role.value = field.role ?? 0;
  const required = input("checkbox", field.required);
  const note = el("p", "Enter one choice per row, as key | label.");
  const options = el("textarea");
  options.rows = 3;
  options.maxLength = 2048;
  options.value = (field.options ?? []).map(o => `${o.id} | ${o.label}`).join("\n");
  const initialOptions = options.value;
  options.dataset.growing = "";
  const optionsLabel = labeled("Choices", options);
  const allowText = input("checkbox", field.allowText);
  const allowLabel = labeled("Allow a written answer", allowText);
  function refreshFields() {
    const show = ["many", "one", "combo"].includes(type.value);
    optionsLabel.hidden = note.hidden = !show;
    allowLabel.hidden = type.value !== "combo";
    if (show) grow(options);
  }
  type.addEventListener("change", refreshFields);
  options.addEventListener("input", () => grow(options));
  const record = { row, name,
    read() {
      const base = { id: key.value, label: name.value === initialName ? field.label : name.value, type: type.value, required: required.checked,
        role: Number(role.value) };
      if (["many", "one", "combo"].includes(base.type)) {
        base.options = field.options && options.value === initialOptions ? field.options : options.value.split(/\r?\n/u).filter(line => line.trim()).map(line => {
          const divider = line.indexOf("|");
          if (divider < 1) throw new Error(`${base.label}: enter choices as key | label.`);
          return { id: line.slice(0, divider).trim(), label: line.slice(divider + 1).trim() };
        });
      }
      if (base.type === "combo") base.allowText = allowText.checked;
      return base;
    },
  };
  const remove = button("Remove field", () => {
    const index = designRows.indexOf(record);
    designRows = designRows.filter(item => item !== record);
    row.remove();
    fieldOptions(Math.min(index, designRows.length - 1));
    dirty = true;
  });
  remove.className = "remove-field";
  const settings = el("div");
  settings.className = "field-settings";
  settings.append(labeled("Field label", name), labeled("Field key", key), labeled("Control", type),
    roleLabel, labeled("Required", required));
  const choices = el("div");
  choices.className = "field-options";
  choices.append(note, optionsLabel, allowLabel);
  row.append(settings, choices, remove);
  name.addEventListener("input", () => {
    const index = designRows.indexOf(record);
    $("field-choice").options[index].text = `${index + 1}. ${name.value || "Untitled field"}`;
  });
  designRows.push(record);
  $("design-fields").append(row);
  refreshFields();
}

function showDesign(value, metadata = {}) {
  draftMetadata = metadata;
  receivedDesign = value.received ? value : null;
  closePreview(false);
  $("title").value = value.title;
  $("tags").value = metadata.tags || metadata.meta?.KEYWORDS || "";
  $("favorite").checked = metadata.favorite ?? false;
  $("design-fields").replaceChildren();
  scene("design");
  designRows = [];
  generation = 0;
  for (const field of value.fields) addField(field);
  if (!designRows.length) addField();
  fieldOptions(0);
  $("design-title").focus({ preventScroll: true });
}
function draft() {
  const title = $("title").value;
  const original = receivedDesign?.title;
  return { ...(receivedDesign && {received: true}),
    title: original?.replace(/[\r\n]/gu, "") === title ? original : title, fields: designRows.map(row => row.read()) };
}
function grow(node) {
  if (node.clientWidth === 0) return;
  node.style.height = "auto";
  node.style.height = `${node.scrollHeight + node.offsetHeight - node.clientHeight}px`;
}
window.addEventListener("resize", () => document.querySelectorAll("[data-growing]").forEach(grow));

function drawAnswer(field, value) {
  const box = el("fieldset");
  box.append(el("legend", field.label + (field.required ? " (required)" : "")));
  let read;
  switch (field.type) {
    case "boolean": {
      const choices = el("div");
      choices.className = "choices";
      const yes = input("radio"), no = input("radio");
      yes.name = no.name = "answer-" + field.id;
      yes.checked = value === true;
      no.checked = value === false;
      const clear = button("Clear", () => {
        yes.checked = no.checked = false;
        clear.hidden = true;
        dirty = true;
        yes.focus();
      });
      clear.className = "choice-reset";
      clear.hidden = value === undefined;
      choices.addEventListener("change", () => { clear.hidden = false; });
      choices.append(labeled("Yes", yes), labeled("No", no), clear);
      box.append(choices);
      read = () => yes.checked ? true : no.checked ? false : undefined;
      break;
    }
    case "many": {
      const choices = el("div");
      choices.className = "choices";
      const none = input("checkbox", value?.length === 0);
      const selected = new Set(value);
      const checks = field.options.map(({id, label}) => {
        const check = input("checkbox", selected.has(id));
        check.onchange = () => { if (check.checked) none.checked = false; };
        choices.append(labeled(label, check));
        return [id, check];
      });
      if (!field.required) {
        choices.append(labeled("None selected", none));
        none.onchange = () => { if (none.checked) checks.forEach(([, check]) => { check.checked = false; }); };
      }
      box.append(choices);
      read = () => {
        const selected = checks.filter(([, check]) => check.checked).map(([id]) => id);
        return selected.length || none.checked ? selected : undefined;
      };
      break;
    }
    case "one": case "combo": {
      const choices = [["", "Unanswered"], ...field.options.map(o => [o.id, o.label])];
      if (field.allowText) choices.push(["#other", "Write my own answer"]);
      const widget = select(choices, typeof value === "string" ? value :
        value?.choice ?? (value?.text !== undefined ? "#other" : ""));
      widget.setAttribute("aria-label", "Choose an answer");
      box.append(widget);
      const custom = input("text", value?.text ?? "", 240);
      const label = labeled("Written answer", custom);
      if (field.allowText) box.append(label);
      const sync = () => { label.hidden = widget.value !== "#other"; };
      widget.addEventListener("change", sync);
      sync();
      read = () => !widget.value ? undefined : field.type === "one" ? widget.value :
        widget.value === "#other" ? { text: custom.value } : { choice: widget.value };
      break;
    }
    default: {
      const widget = field.type === "long" || /[\r\n]/u.test(value ?? "") ? el("textarea") : input("text");
      widget.maxLength = schema.received ? 8192 : field.type === "long" ? 2048 : 240;
      widget.value = value ?? "";
      if (field.type === "long") widget.dataset.growing = "";
      let edited = false;
      widget.addEventListener("input", () => {
        edited = true;
        if (field.type === "long") grow(widget);
      });
      widget.setAttribute("aria-label", field.label);
      box.append(widget);
      // A textarea displays CR and CRLF as LF. Only use that display value
      // after an explicit edit to this field; other field edits do not count.
      read = () => !edited && value !== undefined ? value :
        widget.value.trim() ? widget.value : undefined;
    }
  }
  $("answer-fields").append(box);
  return [field.id, read];
}
const DEFAULTS = "scribe.form-defaults.v1";
function storedDefaults() {
  const raw = localStorage.getItem(DEFAULTS) || "{}";
  if (raw.length > SAVED_CAP) throw Error("Saved defaults exceed the device limit.");
  const data = JSON.parse(raw);
  if (!data || typeof data !== "object" || Array.isArray(data)) throw Error("Saved defaults could not be read.");
  const saved = data[responseVersion];
  if (saved) {
    const defaults = designAnswers(schema, saved);
    if (Object.keys(defaults).length !== Object.keys(saved).length) {
      data[responseVersion] = defaults;
      localStorage.setItem(DEFAULTS, JSON.stringify(data));
    }
  }
  return data;
}
function updateDefaults(forget) {
  const all = storedDefaults();
  if (forget) delete all[responseVersion];
  else all[responseVersion] = designAnswers(schema, currentAnswers());
  const data = JSON.stringify(all);
  if (Object.keys(all).length > LIB_MAX || new TextEncoder().encode(data).length > SAVED_CAP) {
    throw Error("The defaults library is full. Clear an older form’s defaults first.");
  }
  localStorage.setItem(DEFAULTS, data);
  $("forget-answers").disabled = !Object.keys(all[responseVersion] ?? {}).length;
  status(forget ? "Saved defaults cleared." : "Defaults saved for new copies of this form version.");
}
$("remember-answers").onclick = action(() => updateDefaults(false));
$("forget-answers").onclick = action(() => updateDefaults(true));
bindStation(() => status("Station details saved. They apply to new forms."));
function showFill(doc, metadata = null, savedId = null, reviewToken = undefined, includeRecord = true) {
  closePreview(false);
  schema = doc.schema;
  activeResponseId = savedId;
  activeReviewToken = reviewToken;
  $("include-form-data").checked = includeRecord;
  responseVersion = doc.schemaHash;
  draftMetadata = metadata;
  scene("fill");
  $("fill-title").textContent = schema.title || "Custom form";
  $("form-version").textContent = `Local form version ${doc.schemaHash.slice(0, 12)}`;
  $("answer-fields").replaceChildren();
  let defaults = {};
  try { defaults = storedDefaults()[responseVersion] || {}; } catch { /* A form still opens without device storage. */ }
  $("forget-answers").disabled = !Object.keys(defaults).length;
  const answers = doc.kind === "response" ? doc.answers : {...defaults, ...profileAnswers(schema)};
  answerReaders = schema.fields.map(field => drawAnswer(field, Object.hasOwn(answers, field.id) ? answers[field.id] : undefined));
  $("answer-fields").querySelectorAll("[data-growing]").forEach(grow);
  answerActions();
  $("fill-title").focus({ preventScroll: true });
}
function currentAnswers() {
  return Object.fromEntries(answerReaders.map(([key, read]) => [key, read()]).filter(([, v]) => v !== undefined));
}
function closePreview(restore = true) {
  if (!previewReturn) return;
  const { section, opener } = previewReturn;
  previewReturn = null;
  $("preview").hidden = true;
  $("preview-fields").replaceChildren();
  $("preview-status").textContent = "";
  if (restore) {
    scene(section);
    // Return to the preview button if possible, with the filled controls unchanged.
    opener.focus();
  }
}
function showPreview(value, answers, opener) {
  const filled = answers !== undefined;
  const section = filled ? "fill" : "design";
  $("preview-title").textContent = `${filled ? "Response preview" : "Blank form preview"}: ${value.title}`;
  $("preview-note").textContent = filled ? "Check your answers before saving or preparing a radio document." :
    "This is a blank form. Nothing has been saved or submitted.";
  $("preview-status").textContent = "";
  $("save-preview-response").hidden = !filled || nativeAndroid;
  $("store-preview-response").hidden = $("prepare-bulletin").hidden = !filled;
  $("close-preview").textContent = filled ? "Back to answers" : "Back to designer";
  const fields = $("preview-fields");
  fields.replaceChildren();
  for (const field of value.fields) {
    const entry = el("div");
    entry.append(el("dt", field.label + (field.required ? " (required)" : "")));
    const description = el("dd");
    const answer = answers?.[field.id];
    const choice = id => field.options.find(option => option.id === id)?.label;
    if (!filled) {
      description.append(el("span", controls[field.type] + (field.allowText ? " (write-in allowed)" : "")));
      if (field.options) {
        const list = el("ul");
        for (const option of field.options) list.append(el("li", option.label));
        description.append(list);
      }
    } else if (answer === undefined || (field.type === "combo" && answer.text !== undefined && !answer.text.trim())) {
      description.className = "unanswered";
      description.textContent = field.required ? "Required answer missing" : "Not answered";
    } else if (field.type === "boolean") description.textContent = answer ? "Yes" : "No";
    else if (field.type === "many") {
      if (!answer.length) description.textContent = field.required ? "Choose at least one option" : "None selected";
      else {
        const list = el("ul");
        for (const id of answer) list.append(el("li", choice(id)));
        description.append(list);
      }
    } else if (field.type === "one") description.textContent = choice(answer);
    else if (field.type === "combo") description.textContent = answer.text ?? choice(answer.choice);
    else description.textContent = answer;
    entry.append(description);
    fields.append(entry);
  }
  previewReturn = { section, opener };
  scene("preview");
  $("preview-title").focus({ preventScroll: true });
}

function download(doc) {
  const type = "application/json";
  let data = new Blob([JSON.stringify(doc, null, 2) + "\n"], { type });
  if (data.size > FILE_CAP) data = new Blob([JSON.stringify(doc)], { type });
  if (data.size > FILE_CAP) throw new Error("Local file is too large. Shorten some responses or labels.");
  const url = URL.createObjectURL(data);
  const link = el("a");
  link.download = `scribe-${doc.kind}-${doc.schemaHash.slice(0, 12)}.json`;
  link.href = url;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

function matchingMetadata(hash) {
  try { return libraryEntries().find(row => row.hash === hash); }
  catch { return undefined; } // Unavailable storage need not prevent local file editing.
}
function listLibrary() {
  const list = $("library");
  list.replaceChildren();
  const query = $("search").value.toLowerCase();
  const rows = libraryEntries();
  $("library-filter").hidden = $("pin-filter").hidden = !rows.length;
  for (const row of rows.sort((a, b) => Number(b.favorite) - Number(a.favorite))) {
    if ($("pinned-only").checked && !row.favorite) continue;
    if (!`${row.title} ${row.tags}`.toLowerCase().includes(query)) continue;
    const item = el("li");
    const info = el("div");
    const edit = button(`${row.favorite ? "★ " : ""}${row.title} · ${row.hash.slice(0, 12)}`, action(async () => {
      const doc = await readForm(row.data);
      if (!leave()) return;
      showDesign(doc.schema, row);
      status("Saved version opened. Edits don’t overwrite the old definition.");
    }));
    edit.className = "record-title";
    edit.title = "Edit saved form version";
    info.append(edit);
    if (row.tags) {
      const tags = el("p", row.tags);
      tags.className = "record-tags";
      info.append(tags);
    }
    item.append(info);
    const buttons = el("div");
    buttons.className = "actions";
    buttons.append(button(`Fill ${row.title}`, action(async () => {
      const doc = await readForm(row.data);
      if (!leave()) return;
      showFill(doc, row);
      status("");
    })));
    const pin = button(row.favorite ? "Unpin" : "Pin", action(() => {
      const saved = libraryEntries();
      const entry = saved.find(entry => entry.hash === row.hash);
      if (!entry) return listLibrary();
      entry.favorite = !entry.favorite;
      localStorage.setItem(KEY, JSON.stringify(saved));
      listLibrary();
    }));
    pin.setAttribute("aria-label", (row.favorite ? "Unpin " : "Pin ") + row.title);
    buttons.append(pin);
    item.append(buttons);
    list.append(item);
  }
  if (!list.childElementCount) list.append(el("li", "No matching saved versions."));
}
$("pinned-only").onchange = action(listLibrary);
$("search").addEventListener("input", action(listLibrary));
function describeResponse(row) {
  try {
    const doc = JSON.parse(row.data);
    const schema = schemaOf(doc.schema);
    const answers = answersOf(schema, doc.answers);
    const fields = schema.fields.filter(field => Object.hasOwn(answers, field.id));
    // Put identifying text and selected names ahead of checkboxes in the short summary.
    const rank = field => ({boolean: 2, many: 1, long: 1}[field.type] ?? 0);
    const parts = fields.sort((a, b) => rank(a) - rank(b)).map(field =>
      field.label + " · " + answerLines(field, answers[field.id]).join(", "));
    return {...row, title: schema.title, parts};
  } catch {
    // A damaged entry can still be opened for its validation error or individually removed.
    return {...row, title: row.title || "Form review", parts: []};
  }
}
function summary(parts, query = "") {
  const ordered = query ? parts.filter(part => part.toLowerCase().includes(query)) : [];
  const visible = ordered.length ? ordered : parts;
  return visible.slice(0, 2).map(part => {
    const text = part.replace(/\s+/gu, " ");
    if (text.length <= 76) return text;
    const start = Math.max(0, text.toLowerCase().indexOf(query) - 25);
    return (start ? "…" : "") + text.slice(start, start + 75) + (text.length > start + 75 ? "…" : "");
  }).join(" · ");
}
function indexSavedResponses(saved) {
  const rows = saved.map(describeResponse);
  const byTitle = new Map();
  for (const row of rows) {
    if (!byTitle.has(row.title)) byTitle.set(row.title, new Map());
    const counts = byTitle.get(row.title);
    for (const part of row.parts) counts.set(part, (counts.get(part) || 0) + 1);
  }
  for (const row of rows) {
    const counts = byTitle.get(row.title);
    row.parts.sort((a, b) => counts.get(a) - counts.get(b));
  }
  return rows;
}
async function resumeReview(token) {
  const {doc, savedId, includeRecord} = await stagedResponse(token);
  showFill(doc, null, savedId, token, includeRecord);
  history.replaceState(null, "", "?resume=" + encodeURIComponent(token));
  status("Reviewed answers restored.");
}
function listReviews() {
  const list = $("review-list");
  list.replaceChildren();
  $("recent-reviews").hidden = true;
  let rows;
  try { rows = reviewedForms(); } catch { return; }
  for (const row of rows.map(describeResponse)) {
    const item = el("li"), info = el("div"), buttons = el("div");
    info.append(el("h3", row.title), el("p", summary(row.parts)));
    buttons.className = "actions";
    buttons.append(button("Back to answers", action(() => resumeReview(row.token))),
      button("Remove review", action(() => {
        if (!window.confirm("Remove this review from the tab? Any answers you haven’t saved in SCRIBE will be lost.")) return;
        removeReview(row.token);
        listReviews();
      })));
    item.append(info, buttons);
    list.append(item);
  }
  $("recent-reviews").hidden = !rows.length;
}
function listResponses() {
  const list = $("saved-responses");
  list.replaceChildren();
  const rows = responseIndex;
  $("saved-filter").hidden = !rows.length;
  const query = $("saved-filter").hidden ? "" : $("response-search").value.trim().toLowerCase();
  const matches = rows.filter(row => row.title.toLowerCase().includes(query) ||
    row.parts.some(part => part.toLowerCase().includes(query)));
  for (const row of matches) {
    const item = el("li");
    const buttons = el("div");
    const time = new Date(row.updated).toLocaleString();
    buttons.className = "actions";
    buttons.append(button("Open response", action(async () => {
      const doc = await readForm(row.data);
      if (doc.kind !== "response") throw new Error("This item isn’t a saved response.");
      if (!leave()) return;
      showFill(doc, null, row.id);
      status("Saved response opened. Changes won’t be saved until you tap Save in SCRIBE.");
    })));
    buttons.append(button("Delete response", action(async () => {
      if (!window.confirm(`Delete “${row.title}” from this app’s saved responses?`)) return;
      const shelf = await responseShelfWithWarning(entries => entries.filter(entry => entry.id !== row.id));
      shelfChanges?.postMessage("updated");
      await showSaved("Saved response deleted.", shelf);
    })));
    buttons.lastChild.className = "remove";
    const info = el("div");
    info.append(el("h2", row.title));
    if (row.recovered) info.append(el("p", "Recovered copy from the earlier app."));
    if (row.pendingImport) info.append(el("p", "Stored in the earlier app. Free space here to finish importing."));
    if (row.parts.length) info.append(el("p", summary(row.parts, query)));
    info.append(el("p", `Saved ${time}`));
    item.append(info, buttons);
    list.append(item);
  }
  if (!matches.length) list.append(el("li", rows.length ? "No matching responses." : "No saved responses yet."));
}
let shelfRequest = 0;
async function refreshShelf(shelf) {
  const request = ++shelfRequest;
  const {rows, warning} = shelf ?? await responseShelfWithWarning();
  if (request !== shelfRequest || $("saved").hidden) return;
  $("recovery-warning").textContent = warning;
  $("recovery-warning").hidden = !warning;
  responseIndex = indexSavedResponses(rows);
  listResponses();
}
async function showSaved(message = "", shelf) {
  closePreview(false);
  scene("saved");
  $("response-search").value = "";
  await refreshShelf(shelf);
  if ($("saved").hidden) return;
  $("saved-title").focus({ preventScroll: true });
  status(message);
}
const shelfChanges = typeof BroadcastChannel === "function" ? new BroadcastChannel("scribe.saved-responses") : null;
const refreshVisibleShelf = action(() => { if (!$("saved").hidden) return refreshShelf(); });
shelfChanges?.addEventListener("message", refreshVisibleShelf);
window.addEventListener("storage", event => {
  if (event.key === LEGACY_KEY || event.key === null) refreshVisibleShelf();
});
window.addEventListener("pageshow", event => {
  if (event.persisted) refreshVisibleShelf();
});
function localFormJson(doc) {
  const json = JSON.stringify(doc);
  if (new TextEncoder().encode(json).length > FILE_CAP) throw new Error("Local form file is too large.");
  return json;
}
const storeResponse = action(async () => {
  const id = activeResponseId ??= activeReviewToken ?? crypto.randomUUID();
  const answers = currentAnswers();
  const doc = await makeForm(schema, answers);
  const row = {id, title: doc.schema.title.slice(0, 100), updated: new Date().toISOString(), data: localFormJson(doc)};
  const shelf = await responseShelfWithWarning(entries => [row, ...entries.filter(entry => entry.id !== id)]);
  shelfChanges?.postMessage("updated");
  if (activeResponseId !== id || ($("fill").hidden && $("preview").hidden)) return;
  if (JSON.stringify(currentAnswers()) !== JSON.stringify(answers)) {
    status("Earlier answers saved. Save again to keep your latest edits.");
    return;
  }
  dirty = false;
  await showSaved("Response saved in SCRIBE. Tap Open response to check it.", shelf);
});
$("form-home").onclick = () => {
  if (!leave()) return;
  closePreview(false);
  scene("home");
  status("");
  $("home-title").focus();
};
$("response-search").oninput = action(listResponses);
document.querySelector(".masthead").addEventListener("click", event => {
  if (event.target.closest("a") && !(event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) && !leave()) event.preventDefault();
});
$("open-saved").onclick = action(() => { if (leave()) return showSaved(); });
$("review-filled").onclick = $("prepare-bulletin").onclick = action(async () => {
  const doc = await makeForm(schema, currentAnswers());
  const token = stageResponse(doc, activeResponseId, activeReviewToken, $("include-form-data").checked);
  activeReviewToken = token;
  history.replaceState(null, "", "?resume=" + encodeURIComponent(token));
  dirty = false;
  if (embedded) {
    closePreview();
    embedded.dispatchEvent(new CustomEvent("reviewform", {detail: token}));
  }
  else location.assign("index.html?response=" + encodeURIComponent(token) + "&review=1#send");
});
$("store-response").onclick = storeResponse;
$("store-preview-response").onclick = storeResponse;
$("save-response").hidden = nativeAndroid;
$("export-design").hidden = nativeAndroid;

const fillSample = action(async () => {
  if (!leave()) return;
  showFill(await makeForm(demo));
  status("");
});
$("fill-sample").onclick = fillSample;
$("preview-design").onclick = action(() => showPreview(schemaOf(draft()), undefined, $("preview-design")));
$("preview-response").onclick = () => showPreview(schema, currentAnswers(), $("preview-response"));
$("close-preview").onclick = () => closePreview();
$("new-design").onclick = () => { if (leave()) { showDesign({ title: "", fields: [] }); status(""); } };
$("try-survey").onclick = () => { if (leave()) { showDesign(demo); status("Fictional sample opened. Save it only if you want to keep it."); } };
$("add-field").onclick = action(() => {
  addField();
  fieldOptions(designRows.length - 1);
  dirty = true;
  designRows.at(-1).name.focus();
});
$("fill-design").onclick = action(async () => {
  const doc = await makeForm(draft());
  if (!dirty || window.confirm("Fill this version? Download or save the design first to keep it separately.")) {
    dirty = false;
    showFill(doc, { ...draftMetadata, tags: $("tags").value, favorite: $("favorite").checked });
    status("");
  }
});
$("edit-design").onclick = action(() => {
  if (!schema || !leave()) return;
  showDesign(schema, draftMetadata ?? matchingMetadata(responseVersion) ?? {});
});
function storeDesign(data, tags, favorite, metadata) {
  const rows = libraryEntries().filter(row => row.hash !== data.schemaHash);
  if (rows.length >= LIB_MAX) throw new Error("The local library holds up to 24 versions. Download this design instead.");
  const meta = {...metadata};
  if (tags) meta.KEYWORDS = tags;
  else delete meta.KEYWORDS;
  const design = localFormJson(data);
  rows.unshift({hash: data.schemaHash, title: data.schema.title, tags, meta, favorite, data: design});
  const json = JSON.stringify(rows);
  if (new TextEncoder().encode(json).length > LIB_CAP) throw new Error("The library is full. Download this design instead.");
  localStorage.setItem(KEY, json);
}
$("save-design").onclick = action(async () => {
  storeDesign(await makeForm(draft()), $("tags").value, $("favorite").checked, draftMetadata?.meta);
  dirty = false;
  listLibrary();
  status("Design saved to this device’s library.");
});
$("export-design").onclick = action(async () => {
  download(await makeForm(draft()));
  // Downloading a definition does not persist library tags or pin state.
  status("Local design download requested.");
});
const saveResponse = action(async () => {
  download(await makeForm(schema, currentAnswers()));
  dirty = false;
  status("Local response download requested. Nothing was transmitted.");
});
$("save-response").onclick = saveResponse;
$("save-preview-response").onclick = saveResponse;
$("open-form").onchange = action(async () => {
  const file = $("open-form").files?.[0];
  $("open-form").value = "";
  if (!file) return;
  if (file.size > FILE_CAP) throw new Error("Local form files must be at most 128 KiB.");
  const doc = await readForm(await file.text());
  if (!leave()) return;
  if (doc.kind === "design") showDesign(doc.schema, matchingMetadata(doc.schemaHash));
  else showFill(doc);
  status("Local file opened. It wasn’t added to the library.");
});
const start = new URLSearchParams(location.search).get("start");
scene("home");
action(listLibrary)();
if (start === "sample") fillSample();
if (start === "saved") action(showSaved)();
if (start === "design") showDesign({ title: "", fields: [] });

const resume = new URLSearchParams(location.search).get("resume");
if (resume) action(() => resumeReview(resume))();

const version = new URLSearchParams(location.search).get("version");
if (version) action(async () => {
  const row = libraryEntries().find(entry => entry.hash === version);
  if (!row) throw Error("This saved form version is no longer on this device.");
  showFill(await readForm(row.data), row);
})();

const received = new URLSearchParams(location.search).get("received");
if (received) action(async () => {
  const doc = await openReceivedResponse(received);
  showFill(doc);
  if (!libraryEntries().some(row => row.hash === doc.schemaHash)) {
    storeDesign(await makeForm(doc.schema), "", false);
    listLibrary();
  }
})();
