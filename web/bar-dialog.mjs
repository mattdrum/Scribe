import { CHART_COLOURS, chartNumber } from "./chart-data.mjs";
import { defaultBarAxis } from "./bar-shapes.mjs";
import { decodeBarStyle, encodeBarStyle, MAX_STYLE_BYTES } from "./bar-style.mjs";
import { writeFileBytes } from "./core.js";
import { readFileBytes } from "./receive-input.mjs";
import { cssOf, parseHex } from "./document-colors.js";

// Work on a copy so Cancel preserves the last explicitly kept preview.
export function openBarDialog({ table, grid, draft, keep, preview, download, apply }) {
  const { series } = table;
  const get = id => document.getElementById("bar-" + id);
  const dialog = get("dialog"), point = get("point"), caption = get("caption");
  let labels;
  const save = get("download");
  const saveStyle = get("save-style"), loadStyle = get("load-style"), file = get("style-file");
  const status = get("style-status");
  let revision = 0;
  const back = get("back");
  let bytes, valid;
  const axis = defaultBarAxis(series);
  const special = text => /[–·]/.test(text);
  const fixedText = [table.title, table.x, table.y].some(special) || series.some(s => special(s.name));
  const count = Math.max(...series.map(s => s.vals.length));
  function controls(container, type) {
    const host = get(container);
    host.replaceChildren();
    return series.map(({ name }, s) => {
      const input = document.createElement("input"), label = document.createElement("label");
      input.type = type;
      input.setAttribute("aria-label", (type === "color" ? "Colour for " : "Annotation for ") + name);
      if (type === "text") input.maxLength = 256;
      label.append(name, input);
      host.append(label);
      return input;
    });
  }
  const colours = controls("colours", "color");
  const notes = controls("annotations", "text");
  function populate(options) {
    for (const key of Object.keys(axis)) get(key).value = options?.[key] ?? axis[key];
    get("ascii").checked = options?.ascii ?? false;
    get("grid").checked = options?.grid ?? grid;
    get("legend").checked = options?.legend ?? series.length > 1;
    colours.forEach((input, s) => { input.value = cssOf(...(options?.colours[s] ?? CHART_COLOURS[s])); });
    labels = new Map(options?.labels);
    point.replaceChildren(...Array.from({ length: count }, (_, i) =>
      new Option(String(i + 1) + (labels.has(i) ? " •" : ""), String(i + 1))));
    point.selectedIndex = options?.point ?? 0;
    showPoint();
    syncAscii();
  }
  function syncAscii() {
    get("ascii-option").hidden = !fixedText && ![...labels.values()].some(
      item => special(item.caption) || item.annotations.some(special));
  }
  function showPoint() {
    const i = point.selectedIndex;
    const entry = labels.get(i);
    caption.value = entry?.caption || "";
    notes.forEach((input, s) => {
      const value = series[s].vals[i];
      input.disabled = value == null;
      input.placeholder = value == null ? "No bar" : "Label for " + value;
      input.value = entry?.annotations[s] || "";
    });
  }
  function readOptions() {
    const i = point.selectedIndex;
    const entry = { caption: caption.value.trim(), annotations: notes.map(input => input.value.trim()) };
    if (entry.caption || entry.annotations.some(Boolean)) labels.set(i, entry);
    else labels.delete(i);
    point.options[i].textContent = String(i + 1) + (labels.has(i) ? " •" : "");
    syncAscii();
    return {
      min: chartNumber(get("min").value), max: chartNumber(get("max").value), step: chartNumber(get("step").value),
      legend: get("legend").checked, grid: get("grid").checked, ascii: get("ascii").checked, labels,
      colours: colours.map(input => {
        const { r, g, b } = parseHex(input.value);
        return [r, g, b];
      }),
    };
  }
  function showPreview(options, result) {
    get("preview").innerHTML = result.svg;
    bytes = result.bytes;
    get("size").textContent = ".sbrd · " + bytes.length.toLocaleString("en-US") + " bytes";
    valid = options;
    back.disabled = save.disabled = saveStyle.disabled = false;
    get("error").hidden = true;
    get("apply").disabled = false;
  }
  function render(commit = false) {
    try {
      const options = readOptions();
      if (commit) {
        apply(options);
        dialog.close();
        return;
      }
      showPreview(options, preview(options));
    } catch (err) {
      // The current drawing may lack palette or frame space even when the
      // standalone preview fits. Keep a valid download in that case.
      if (!commit) {
        bytes = null;
        valid = null;
        back.disabled = save.disabled = saveStyle.disabled = true;
        get("size").textContent = "";
        get("preview").replaceChildren();
      }
      get("error").textContent = err.message;
      get("error").hidden = false;
      get("apply").disabled = true;
    }
  }
  dialog.oninput = event => {
    if (event.target === file) return;
    revision++;
    status.textContent = "";
    if (event.target === point) showPoint();
    else render();
  };
  saveStyle.onclick = async () => {
    if (!valid) return;
    const request = ++revision;
    try {
      const saved = await writeFileBytes("bar-chart.style.json", encodeBarStyle(series, valid, point.selectedIndex), "application/json");
      // Android resolves false when the user cancels its document picker.
      if (saved !== false && revision === request) status.textContent = "Style saved.";
    } catch (err) {
      if (revision === request) status.textContent = err.message;
    }
  };
  loadStyle.onclick = () => file.click();
  file.onchange = async () => {
    const source = file.files[0];
    file.value = "";
    if (!source) return;
    const request = ++revision;
    try {
      if (source.size > MAX_STYLE_BYTES) throw Error("Choose a style file up to 32 KiB.");
      const data = await readFileBytes(source, MAX_STYLE_BYTES);
      if (revision !== request || !dialog.open) return;
      const options = decodeBarStyle(data, series);
      // Validate the range, text limits and layout against the current data
      // before touching the controls or the last downloadable preview.
      const result = preview(options);
      populate(options);
      showPreview(options, result);
      status.textContent = "Style loaded.";
    } catch (err) {
      if (revision === request) status.textContent = "Style unchanged. " + err.message;
    }
  };
  get("cancel").onclick = () => dialog.close();
  back.onclick = () => {
    if (!valid) return;
    keep({ ...valid, point: point.selectedIndex });
    dialog.close();
  };
  save.onclick = async () => {
    if (!bytes) return;
    const current = bytes;
    save.disabled = true;
    try {
      get("error").hidden = true;
      await download(current);
    } catch (err) {
      if (bytes === current) {
        get("error").textContent = err.message;
        get("error").hidden = false;
      }
    } finally {
      if (bytes === current) save.disabled = false;
    }
  };
  get("apply").onclick = () => render(true);
  dialog.onclose = () => {
    revision++;
    saveStyle.onclick = loadStyle.onclick = file.onchange = null;
    bytes = null;
    back.onclick = save.onclick = null;
    dialog.onclose = dialog.oninput = get("apply").onclick = get("cancel").onclick = null;
    get("preview").replaceChildren();
  };
  status.textContent = "";
  populate(draft);
  dialog.showModal();
  render();
}
