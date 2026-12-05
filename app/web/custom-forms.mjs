import { FILE_CAP, MAX_FIELDS, controls, demo, makeForm, readForm, schemaOf } from "./custom-form-model.mjs";

const $ = id => document.getElementById(id);
const KEY = "scribe.local-custom-forms.v1";
const LIB_MAX = 24;
const SAVED_KEY = "scribe.local-custom-responses.v1";
const SAVED_MAX = 24;
const SAVED_CAP = 1024 * 1024;
const nativeAndroid = Boolean(window.__TAURI_INTERNALS__) && /Android/u.test(navigator.userAgent);
let activeResponseId = null;
const LIB_CAP = 768 * 1024;
let schema = null;
let responseVersion = null;
let draftMetadata = null;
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
  $("design-library").hidden = name !== "home" && name !== "design";
  $("form-home").hidden = name === "home";
  $("open-saved").hidden = name === "saved";
}
function status(message) { $(previewReturn ? "preview-status" : "status").textContent = message; }
function action(fn) {
  return async () => {
    try { await fn(); } catch (error) { status(error.message); }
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
for (const id of ["design", "fill"]) $(id).addEventListener("input", () => { dirty = true; });

function addField(field = { id: "", label: "", type: "text", required: false }) {
  if (designRows.length >= MAX_FIELDS) throw new Error("This form already has 24 fields.");
  const row = el("fieldset");
  const number = ++generation;
  row.append(el("legend", `Field ${number}`));
  const key = input("text", field.id, 32);
  const name = input("text", field.label, 100);
  const type = select(Object.entries(controls), field.type);
  const required = input("checkbox", field.required);
  const note = el("p", "Enter one choice per row, as key | label.");
  const options = el("textarea");
  options.rows = 3;
  options.maxLength = 2048;
  options.value = (field.options ?? []).map(o => `${o.id} | ${o.label}`).join("\n");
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
  const record = {
    read() {
      const base = { id: key.value, label: name.value, type: type.value, required: required.checked };
      if (["many", "one", "combo"].includes(base.type)) {
        base.options = options.value.split(/\r?\n/u).filter(line => line.trim()).map(line => {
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
    designRows = designRows.filter(item => item !== record);
    row.remove();
    dirty = true;
  });
  row.append(labeled("Field key", key), labeled("Field label", name), labeled("Control", type),
    labeled("Required", required), note, optionsLabel, allowLabel, remove);
  designRows.push(record);
  $("design-fields").append(row);
  refreshFields();
}

function showDesign(value, metadata = {}) {
  closePreview(false);
  $("title").value = value.title;
  $("tags").value = metadata.tags ?? "";
  $("favorite").checked = metadata.favorite ?? false;
  $("design-fields").replaceChildren();
  scene("design");
  designRows = [];
  generation = 0;
  for (const field of value.fields) addField(field);
  if (!designRows.length) addField();
  $("design-title").scrollIntoView({ block: "start" });
}
function draft() {
  return { title: $("title").value, fields: designRows.map(row => row.read()) };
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
  function put(name, control) {
    box.append(labeled(name, control));
    return control;
  }
  let read;
  switch (field.type) {
    case "boolean": {
      const answered = put("Answer this question", input("checkbox", value !== undefined));
      const yes = put("Yes (unchecked means No)", input("checkbox", value === true));
      yes.disabled = !answered.checked;
      answered.addEventListener("change", () => { yes.disabled = !answered.checked; });
      read = () => answered.checked ? yes.checked : undefined;
      break;
    }
    case "many": {
      const answered = put("Answer this question", input("checkbox", value !== undefined));
      const checks = field.options.map(({id, label}) => [id, put(label, input("checkbox", value?.includes(id)))]);
      const sync = () => { for (const [, node] of checks) node.disabled = !answered.checked; };
      answered.addEventListener("change", sync);
      sync();
      read = () => answered.checked ? checks.filter(([, node]) => node.checked).map(([id]) => id) : undefined;
      break;
    }
    case "one": case "combo": {
      const choices = [["", "Unanswered"], ...field.options.map(o => [o.id, o.label])];
      if (field.allowText) choices.push(["#other", "Write my own answer"]);
      const widget = put("Choose an answer", select(choices, typeof value === "string" ? value :
        value?.choice ?? (value?.text !== undefined ? "#other" : "")));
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
      const widget = field.type === "long" ? el("textarea") : input("text");
      widget.maxLength = field.type === "long" ? 2048 : 240;
      widget.value = value ?? "";
      if (field.type === "long") widget.dataset.growing = "";
      let edited = false;
      widget.addEventListener("input", () => {
        edited = true;
        if (field.type === "long") grow(widget);
      });
      put("Answer", widget);
      // A textarea displays CR and CRLF as LF. Only use that display value
      // after an explicit edit to this field; other field edits do not count.
      read = () => !edited && value !== undefined ? value :
        widget.value.trim() ? widget.value : undefined;
    }
  }
  $("answer-fields").append(box);
  return [field.id, read];
}
function showFill(doc, metadata = null, savedId = null) {
  closePreview(false);
  schema = doc.schema;
  activeResponseId = savedId;
  responseVersion = doc.schemaHash;
  draftMetadata = metadata;
  scene("fill");
  $("fill-title").textContent = schema.title;
  $("form-version").textContent = `Local form version ${doc.schemaHash.slice(0, 12)}`;
  $("answer-fields").replaceChildren();
  answerReaders = schema.fields.map(field => drawAnswer(field, doc.answers?.[field.id]));
  $("answer-fields").querySelectorAll("[data-growing]").forEach(grow);
  $("fill-title").focus();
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
  $("preview-note").textContent = filled ? "Review these answers before saving. You can go back and edit them." :
    "This is a blank form. Nothing has been saved or submitted.";
  $("preview-status").textContent = "";
  $("save-preview-response").hidden = !filled || nativeAndroid;
  $("store-preview-response").hidden = !filled;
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
  $("preview-title").focus();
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

function libraryEntries() {
  const raw = localStorage.getItem(KEY);
  if (!raw) return [];
  if (raw.length > LIB_CAP) throw new Error("Local form library exceeds its storage cap.");
  const rows = JSON.parse(raw);
  if (!Array.isArray(rows) || rows.length > LIB_MAX || !rows.every(row =>
    row && typeof row.title === "string" && typeof row.tags === "string" &&
    typeof row.favorite === "boolean" && /^[a-f0-9]{64}$/u.test(row.hash) &&
    typeof row.data === "string" && row.data.length <= FILE_CAP)) {
    throw new Error("Local form library is unreadable. Open a downloaded design to recover it.");
  }
  return rows;
}
function matchingMetadata(hash) {
  try { return libraryEntries().find(row => row.hash === hash); }
  catch { return undefined; } // Unavailable storage need not prevent local file editing.
}
function listLibrary() {
  const list = $("library");
  list.replaceChildren();
  const query = $("search").value.toLowerCase();
  for (const row of libraryEntries().sort((a, b) => Number(b.favorite) - Number(a.favorite))) {
    if (!`${row.title} ${row.tags}`.toLowerCase().includes(query)) continue;
    const item = el("li");
    item.append(button(`${row.favorite ? "★ " : ""}${row.title} · ${row.hash.slice(0, 12)}`, action(async () => {
      const doc = await readForm(row.data);
      if (!leave()) return;
      showDesign(doc.schema, row);
      status("Saved version opened. Edits don’t overwrite the old definition.");
    })));
    if (row.tags) item.append(document.createTextNode(" " + row.tags));
    const buttons = el("div");
    buttons.className = "actions";
    buttons.append(button(`Fill ${row.title}`, action(async () => {
      const doc = await readForm(row.data);
      if (!leave()) return;
      showFill(doc, row);
      status("");
    })));
    item.append(buttons);
    list.append(item);
  }
  if (!list.childElementCount) list.append(el("li", "No matching saved versions."));
}
$("search").addEventListener("input", action(listLibrary));
function savedResponses() {
  const raw = localStorage.getItem(SAVED_KEY);
  if (!raw) return [];
  if (raw.length > SAVED_CAP) throw new Error("Saved responses exceed the storage limit.");
  const rows = JSON.parse(raw);
  if (!Array.isArray(rows) || rows.length > SAVED_MAX || !rows.every(row =>
    row && typeof row.id === "string" && /^[a-f0-9-]{36}$/u.test(row.id) &&
    typeof row.title === "string" && row.title.length <= 100 &&
    typeof row.updated === "string" && Number.isFinite(Date.parse(row.updated)) &&
    typeof row.data === "string" && row.data.length <= FILE_CAP)) {
    throw new Error("SCRIBE couldn’t read the saved responses. Nothing was deleted.");
  }
  return rows;
}
function storeResponses(rows) {
  const json = JSON.stringify(rows);
  if (rows.length > SAVED_MAX || new TextEncoder().encode(json).length > SAVED_CAP) {
    throw new Error("Saved responses are full. Remove one you no longer need before saving a new response.");
  }
  localStorage.setItem(SAVED_KEY, json);
}
function showSaved(message = "") {
  closePreview(false);
  scene("saved");
  const list = $("saved-responses");
  list.replaceChildren();
  const rows = savedResponses();
  for (const row of rows) {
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
    buttons.append(button("Delete response", action(() => {
      if (!window.confirm(`Delete the saved response “${row.title}” from this device?`)) return;
      storeResponses(savedResponses().filter(entry => entry.id !== row.id));
      showSaved("Saved response deleted.");
    })));
    item.append(el("h2", row.title), el("p", `Saved ${time}`), buttons);
    list.append(item);
  }
  if (!rows.length) list.append(el("li", "No saved responses yet."));
  $("saved-title").focus();
  status(message);
}
function responseJson(doc) {
  const json = JSON.stringify(doc);
  if (new TextEncoder().encode(json).length > FILE_CAP) throw new Error("Response is too large to reopen. Shorten some answers before saving.");
  return json;
}
const storeResponse = action(async () => {
  const doc = await makeForm(schema, currentAnswers());
  const id = activeResponseId ?? crypto.randomUUID();
  const rows = savedResponses().filter(row => row.id !== id);
  rows.unshift({ id, title: doc.schema.title, updated: new Date().toISOString(), data: responseJson(doc) });
  // Confirm only after persistence; if storage fails, keep all live answers.
  storeResponses(rows);
  activeResponseId = id;
  dirty = false;
  showSaved("Response saved in SCRIBE. Tap Open response to check it.");
});
$("form-home").onclick = () => {
  if (!leave()) return;
  closePreview(false);
  scene("home");
  status("");
  $("home-title").focus();
};
$("back-to-scribe").onclick = event => { if (!leave()) event.preventDefault(); };
$("open-saved").onclick = action(() => { if (leave()) showSaved(); });
$("store-response").onclick = storeResponse;
$("store-preview-response").onclick = storeResponse;
$("save-response").hidden = nativeAndroid;
$("export-design").hidden = nativeAndroid;

$("fill-sample").onclick = action(async () => {
  if (!leave()) return;
  showFill(await makeForm(demo));
  status("Sample opened. Enter answers below.");
});
$("preview-design").onclick = action(() => showPreview(schemaOf(draft()), undefined, $("preview-design")));
$("preview-response").onclick = () => showPreview(schema, currentAnswers(), $("preview-response"));
$("close-preview").onclick = () => closePreview();
$("new-design").onclick = () => { if (leave()) { showDesign({ title: "", fields: [] }); status(""); } };
$("try-survey").onclick = () => { if (leave()) { showDesign(demo); status("Fictional sample opened. Save it only if you want to keep it."); } };
$("add-field").onclick = action(() => { addField(); dirty = true; });
$("fill-design").onclick = action(async () => {
  const doc = await makeForm(draft());
  if (!dirty || window.confirm("Fill this version? Download or save the design first to keep it separately.")) {
    dirty = false;
    showFill(doc, { tags: $("tags").value, favorite: $("favorite").checked });
    status("");
  }
});
$("edit-design").onclick = action(() => {
  if (!schema || !leave()) return;
  showDesign(schema, draftMetadata ?? matchingMetadata(responseVersion) ?? {});
});
$("save-design").onclick = action(async () => {
  const data = await makeForm(draft());
  const rows = libraryEntries().filter(row => row.hash !== data.schemaHash);
  if (rows.length >= LIB_MAX) throw new Error("The local library holds up to 24 versions. Download this design instead.");
  rows.unshift({ hash: data.schemaHash, title: data.schema.title, tags: $("tags").value,
    favorite: $("favorite").checked, data: JSON.stringify(data) });
  const json = JSON.stringify(rows);
  if (new TextEncoder().encode(json).length > LIB_CAP) throw new Error("The library is full. Download this design instead.");
  localStorage.setItem(KEY, json);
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
scene("home");
action(listLibrary)();
