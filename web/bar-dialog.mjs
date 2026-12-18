import { CHART_COLOURS, chartNumber } from "./chart-data.mjs";
import { defaultBarAxis } from "./bar-shapes.mjs";
import { cssOf, parseHex } from "./document-colors.js";

// Work on a copy so Cancel preserves the last explicitly kept preview.
export function openBarDialog({ table, grid, plainPaper, draft, keep, preview, download, apply }) {
  const { series } = table;
  const get = id => document.getElementById("bar-" + id);
  const dialog = get("dialog"), point = get("point"), caption = get("caption");
  const labels = new Map(draft?.labels);
  const save = get("download");
  const back = get("back");
  let bytes, valid;
  get("paper-note").hidden = !plainPaper;
  const axis = defaultBarAxis(series);
  for (const key of Object.keys(axis)) get(key).value = draft?.[key] ?? axis[key];
  get("ascii").checked = draft?.ascii ?? false;
  const special = text => /[–·]/.test(text);
  const fixedText = [table.title, table.x, table.y].some(special) || series.some(s => special(s.name));
  get("grid").checked = draft?.grid ?? grid;
  get("legend").checked = draft?.legend ?? series.length > 1;
  const count = Math.max(...series.map(s => s.vals.length));
  point.replaceChildren(...Array.from({ length: count }, (_, i) =>
    new Option(String(i + 1) + (labels.has(i) ? " •" : ""), String(i + 1))));
  point.selectedIndex = draft?.point ?? 0;
  function controls(container, type) {
    const host = get(container);
    host.replaceChildren();
    return series.map(({ name }, s) => {
      const input = document.createElement("input"), label = document.createElement("label");
      input.type = type;
      input.setAttribute("aria-label", (type === "color" ? "Colour for " : "Annotation for ") + name);
      if (type === "color") input.value = cssOf(...(draft?.colours[s] ?? CHART_COLOURS[s]));
      else input.maxLength = 256;
      label.append(name, input);
      host.append(label);
      return input;
    });
  }
  const colours = controls("colours", "color");
  const notes = controls("annotations", "text");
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
    get("ascii-option").hidden = !fixedText && ![...labels.values()].some(
      item => special(item.caption) || item.annotations.some(special));
    return {
      min: chartNumber(get("min").value), max: chartNumber(get("max").value), step: chartNumber(get("step").value),
      legend: get("legend").checked, grid: get("grid").checked, ascii: get("ascii").checked, labels,
      colours: colours.map(input => {
        const { r, g, b } = parseHex(input.value);
        return [r, g, b];
      }),
    };
  }
  function render(commit = false) {
    try {
      const options = readOptions();
      if (commit) {
        apply(options);
        dialog.close();
        return;
      }
      const result = preview(options);
      get("preview").innerHTML = result.svg;
      bytes = result.bytes;
      get("size").textContent = ".sbrd · " + bytes.length.toLocaleString("en-US") + " bytes";
      valid = options;
      back.disabled = save.disabled = false;
      get("error").hidden = true;
      get("apply").disabled = false;
    } catch (err) {
      // The current drawing may lack palette or frame space even when the
      // standalone preview fits. Keep a valid download in that case.
      if (!commit) {
        bytes = null;
        valid = null;
        back.disabled = save.disabled = true;
        get("size").textContent = "";
        get("preview").replaceChildren();
      }
      get("error").textContent = err.message;
      get("error").hidden = false;
      get("apply").disabled = true;
    }
  }
  dialog.oninput = event => {
    if (event.target === point) showPoint();
    else render();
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
    bytes = null;
    back.onclick = save.onclick = null;
    dialog.onclose = dialog.oninput = get("apply").onclick = get("cancel").onclick = null;
    get("preview").replaceChildren();
  };
  showPoint();
  dialog.showModal();
  render();
}
