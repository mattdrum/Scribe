import catalog from "./picker-catalog.json" with { type: "json" };
import { defaultMarkerSize, defaultsOf, groups, kindsOf, previewDoc, pushRecentLine, recentLines, sliderToWire, wireToSlider } from "./line-styles.mjs";
import { specKey } from "./picker-store.mjs";

const lineKinds = new Map(catalog.lineKinds.map(kind => [kind.id, kind]));

export function mountLinePicker(chip, { api, getDoc, storage, getStyle, getWidth, commitStyle, commitWidth, closePops, placePop }) {
  const previews = new Map();
  const current = () => getStyle() || { kind: 0 };
  let panel, syncPanel, chipKey;

  function preview(spec) {
    const key = specKey(spec);
    if (!previews.has(key)) {
      const svg = api.svg(api.encode(JSON.stringify(previewDoc(spec))));
      previews.set(key, svg);
    }
    return previews.get(key);
  }

  function refresh() {
    const spec = { ...current(), width: getWidth() };
    const key = specKey(spec);
    if (key !== chipKey) {
      chip.innerHTML = preview(spec);
      chip.title = `Line style · ${lineKinds.get(spec.kind)?.name ?? spec.kind}`;
      chip.setAttribute("aria-label", chip.title);
      chipKey = key;
    }
    syncPanel?.();
  }

  function close() {
    panel?.remove();
    panel = syncPanel = null;
    chip.setAttribute("aria-expanded", "false");
  }

  function open() {
    if (panel) { close(); return; }
    if (!getDoc()) return;
    closePops();
    const pop = document.createElement("div");
    panel = pop;
    pop.id = "line-pop";
    pop.setAttribute("role", "dialog");
    pop.setAttribute("aria-label", "Line style");

    const grid = () => Object.assign(document.createElement("div"), { className: "line-grid" });
    const recent = grid();
    recent.id = "line-recent";
    const recentLabel = Object.assign(document.createElement("div"), { textContent: "Recent" });
    pop.append(recentLabel, recent);

    function select(spec) {
      if (commitStyle(spec)) {
        pushRecentLine(storage, spec);
        renderRecent();
      }
      refresh();
    }
    function cell(id, title, spec, choose) {
      const button = Object.assign(document.createElement("button"), { type: "button", id, title });
      button.setAttribute("aria-label", title);
      button.innerHTML = preview(spec);
      button.onclick = choose;
      return button;
    }
    function renderRecent() {
      recent.replaceChildren();
      for (const [i, spec] of recentLines(storage).entries()) {
        const kind = lineKinds.get(spec.kind);
        if (!kind) continue;
        recent.append(cell(`line-recent-${i}`, kind.name, spec, () => select(spec)));
      }
    }
    function section(id, title, expanded, populate) {
      const details = Object.assign(document.createElement("details"), { id, open: expanded });
      const summary = Object.assign(document.createElement("summary"), { id: id + "-toggle", textContent: title });
      const cells = grid();
      details.append(summary, cells);
      pop.append(details);
      function fill() {
        if (details.open && !cells.childElementCount) {
          populate(cells);
          syncPanel?.();
        }
      }
      details.ontoggle = fill;
      fill();
    }

    renderRecent();
    for (const [i, group] of groups().entries()) {
      section("line-group-" + i, group, i === 0, cells => {
        for (const { id, name } of kindsOf(group)) {
          const button = cell(`line-group-${i}-kind-${id}`, name, { kind: id }, () => {
            const { markers } = current();
            select(markers ? { kind: id, markers } : { kind: id });
          });
          button.dataset.kind = id;
          cells.append(button);
        }
      });
    }

    const sliders = {};
    for (const [key, label] of [["width", "Width"], ["size", "Pattern size"], ["spacing", "Spacing"], ["marker-size", "Marker size"]]) {
      const id = "line-" + key;
      const row = document.createElement("label");
      row.htmlFor = id;
      row.className = "line-slider";
      const input = Object.assign(document.createElement("input"), { type: "range", id, title: label });
      const output = document.createElement("output");
      output.htmlFor = id;
      row.append(label, input, output);
      pop.append(row);
      sliders[key] = { input, output };
      input.oninput = () => { output.value = displayedValue(key); };
      input.onchange = () => {
        const value = Number(input.value);
        if (key === "width") { commitWidth(value); refresh(); return; }
        const spec = current();
        if (key === "marker-size") {
          const markers = { ...spec.markers };
          if (displayedValue(key) === defaultMarkerSize(current(), getWidth())) {
            delete markers.start_size;
            delete markers.end_size;
          } else {
            markers.start_size = markers.end_size = sliderToWire(value);
          }
          select({ ...spec, markers });
        } else {
          const param = lineKinds.get(spec.kind)?.controls[key];
          if (!param) return;
          const params = { ...spec.params, [param]: sliderToWire(value) };
          if (params[param] === defaultsOf(spec.kind)[param]) delete params[param];
          select({ ...spec, params });
        }
      };
    }
    for (const side of ["start", "end"]) {
      section("line-marker-" + side, side === "start" ? "Start marker" : "End marker", false, cells => {
        const field = side + "_type";
        for (const { id, name } of catalog.markers) {
          const button = cell(`line-marker-${side}-${id}`, name, { kind: 0, markers: { [field]: id } }, () => {
            const spec = current();
            select({ ...spec, markers: { ...spec.markers, [field]: id } });
          });
          button.dataset.marker = field;
          button.dataset.type = id;
          cells.append(button);
        }
      });
    }

    // Explicit marker sizes have a 64-half-unit wire limit. The automatic size can be larger.
    function displayedValue(key) {
      const value = Number(sliders[key].input.value);
      return key === "marker-size" && value > 32 ? defaultMarkerSize(current(), getWidth()) : value;
    }
    function setSlider(key, value, disabled, max) {
      const { input, output } = sliders[key];
      input.disabled = disabled;
      input.min = key === "width" ? 1 : 0.5;
      input.step = key === "width" ? 1 : 0.5;
      input.max = max;
      input.value = value;
      output.value = disabled ? "" : displayedValue(key);
      input.setAttribute("aria-valuetext", output.value);
    }
    syncPanel = () => {
      const spec = current(), controls = lineKinds.get(spec.kind)?.controls;
      const defaults = defaultsOf(spec.kind), width = getWidth();
      setSlider("width", width, !!controls?.width.startsWith("none"), Math.max(width, 24));
      for (const key of ["size", "spacing"]) {
        const param = controls?.[key];
        const value = wireToSlider(spec.params?.[param] ?? defaults[param] ?? 1);
        setSlider(key, value, !param, Math.max(64, value));
      }
      const size = spec.markers?.start_size ?? spec.markers?.end_size;
      const auto = defaultMarkerSize(spec, width);
      setSlider("marker-size", size == null ? Math.min(auto, 32.5) : wireToSlider(size), false, auto > 32 ? 32.5 : 32);
      for (const button of pop.querySelectorAll("[data-kind]"))
        button.setAttribute("aria-pressed", String(Number(button.dataset.kind) === spec.kind));
      for (const button of pop.querySelectorAll("[data-marker]"))
        button.setAttribute("aria-pressed", String(Number(button.dataset.type) === (spec.markers?.[button.dataset.marker] ?? 0)));
    };
    syncPanel();
    placePop(pop, chip);
    pop.style.maxHeight = `min(34rem, calc(100dvh - ${pop.offsetTop + 8}px))`;
    pop.addEventListener("keydown", event => {
      if (event.key !== "Escape") return;
      event.preventDefault();
      event.stopPropagation();
      close();
      chip.focus();
    });
    pop.querySelector("summary").focus({ preventScroll: true });
    chip.setAttribute("aria-expanded", "true");
  }

  chip.addEventListener("click", open);
  refresh();
  return { refresh, close };
}
