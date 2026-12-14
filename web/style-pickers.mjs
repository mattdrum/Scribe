import catalog from "./picker-catalog.json" with { type: "json" };
import { defaultMarkerSize, defaultsOf, groups, kindsOf, previewDoc, pushRecentLine, recentLines, sliderToWire, wireToSlider } from "./line-styles.mjs";
import { previewDoc as texturePreviewDoc, textureGroups, recentTextures, pushRecentTexture } from "./texture-fills.mjs";
import { specKey } from "./picker-store.mjs";
import { cssOf, gradientAngle, gradientCss, gradientGeometry, parseHex } from "./document-colors.js";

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

    const catalogue = Object.assign(document.createElement("div"), { className: "picker-groups" });
    const grid = () => Object.assign(document.createElement("div"), { className: "line-grid" });
    const recent = grid();
    recent.id = "line-recent";
    const recentLabel = Object.assign(document.createElement("div"), { textContent: "Recent" });
    catalogue.append(recentLabel, recent);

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
    function section(parent, id, title, expanded, populate) {
      const details = Object.assign(document.createElement("details"), { id, open: expanded });
      const summary = Object.assign(document.createElement("summary"), { id: id + "-toggle", textContent: title });
      const cells = grid();
      details.append(summary, cells);
      parent.append(details);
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
      section(catalogue, "line-group-" + i, group, i === 0, cells => {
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
      section(pop, "line-marker-" + side, side === "start" ? "Start marker" : "End marker", false, cells => {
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

    pop.append(catalogue);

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
    pop.addEventListener("keydown", event => {
      if (event.key !== "Escape") return;
      event.preventDefault();
      event.stopPropagation();
      close();
      chip.focus();
    });
    catalogue.querySelector("summary").focus({ preventScroll: true });
    chip.setAttribute("aria-expanded", "true");
  }

  chip.addEventListener("click", open);
  refresh();
  return { refresh, close };
}

export function mountGradientPicker(host, { getStyle, getBounds, commitStyle }) {
  const panel = Object.assign(document.createElement("div"), { id: "gradient-picker" });
  const patterns = { Straight: "LINGRAD", Round: "RADGRAD", Sweep: "CONIC" };
  panel.innerHTML = `<div class="gradient-pattern" role="group" aria-label="Pattern">
      <span>Pattern</span>${Object.keys(patterns).map(label =>
        `<button type="button" id="gradient-${label.toLowerCase()}">${label}</button>`).join("")}
    </div>
    <label for="gradient-angle" class="texture-slider">Angle
      <input id="gradient-angle" type="range" min="0" max="360">
      <output for="gradient-angle"></output>
    </label>`;
  host.replaceChildren(panel);
  const angle = panel.querySelector("#gradient-angle");
  let style;

  function setGeometry(kind) {
    Object.assign(style, { kind }, gradientGeometry(kind, Number(angle.value), getBounds()));
  }
  const buttons = [...panel.querySelectorAll("button")];
  for (const button of buttons) {
    button.onclick = () => {
      const kind = patterns[button.textContent];
      if (style.kind !== kind) setGeometry(kind);
      commitStyle(style);
      sync();
    };
  }
  // Preview throughout a drag. Commit on release so each gesture is one undo step.
  function edit(input, update) {
    input.oninput = () => { update(); render(); };
    input.onchange = () => { update(); commitStyle(style); sync(); };
  }
  edit(angle, () => setGeometry(style.kind));
  const controls = ["Start", "End"].map((label, i) => {
    const id = "gradient-" + label.toLowerCase();
    const row = Object.assign(document.createElement("div"), { className: "gradient-stop" });
    row.innerHTML = `<label for="${id}-color">${label}</label>
      <span class="gradient-swatch"><input type="color" id="${id}-color" aria-label="${label} colour"></span>
      <button type="button" id="${id}-none" aria-label="${label} None">None</button>
      <input type="range" id="${id}-opacity" min="0" max="100" aria-label="${label} opacity" title="${label} opacity">
      <output for="${id}-opacity"></output>`;
    panel.append(row);
    const color = row.querySelector('[type="color"]'), opacity = row.querySelector('[type="range"]');
    const none = row.querySelector("button"), output = row.querySelector("output");
    const stop = () => style.stops.at(i ? -1 : 0);
    edit(color, () => {
      const s = stop();
      const { r, g, b } = parseHex(color.value);
      Object.assign(s, { r, g, b, a: s.a || 255, none: false });
    });
    function setAlpha(alpha) {
      const s = stop(), other = style.stops.at(i ? 0 : -1);
      if (!alpha && other.none) Object.assign(other, { r: s.r, g: s.g, b: s.b });
      Object.assign(s, { a: alpha, none: alpha === 0 });
    }
    edit(opacity, () => setAlpha(Math.round(Number(opacity.value) * 255 / 100)));
    none.onclick = () => { setAlpha(stop().none ? 255 : 0); commitStyle(style); sync(); };
    return () => {
      const s = stop();
      color.value = cssOf(s.r, s.g, s.b);
      color.style.opacity = s.a / 255;
      none.setAttribute("aria-pressed", String(!!s.none));
      opacity.value = Math.round(s.a * 100 / 255);
      output.value = opacity.value + "%";
    };
  });
  const preview = Object.assign(document.createElement("div"), { id: "gradient-preview", title: "Preview" });
  panel.append(preview);
  function render() {
    for (const button of buttons) button.setAttribute("aria-pressed", String(patterns[button.textContent] === style.kind));
    angle.disabled = style.kind === "RADGRAD";
    angle.nextElementSibling.value = angle.value + "°";
    for (const update of controls) update();
    preview.style.setProperty("--gradient", gradientCss(style, style.slots));
  }
  function sync() {
    const next = getStyle();
    // Small shapes quantize several slider degrees to the same wire coordinates.
    if (next.kind !== "RADGRAD" && (next.kind !== style?.kind || gradientAngle(next) !== gradientAngle(style))) {
      angle.value = Math.round(gradientAngle(next));
    }
    style = next;
    render();
  }
  angle.value = 90;
  sync();
  return sync;
}

const texturePreviews = new Map();
const textureId = spec => spec.kind === "texture" ? "preset-" + spec.preset
  : spec.kind === "hatch" ? "hatch-" + spec.style : spec.kind;

export function textureImage(api, spec) {
  // Size gradients to the preview card. Each SVG image has its own pattern ID namespace.
  const { name, geometry, ...docSpec } = spec;
  if (spec.kind === "texture") docSpec.opts ??= {};
  const key = specKey(docSpec);
  if (!texturePreviews.has(key)) {
    const svg = api.svg(api.encode(JSON.stringify(texturePreviewDoc(docSpec))));
    if (texturePreviews.size >= 256) texturePreviews.delete(texturePreviews.keys().next().value);
    texturePreviews.set(key, "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg));
  }
  return texturePreviews.get(key);
}

export function mountTexturePicker(host, { api, storage, getStyle, commitStyle, commitTransform, getOpacity, commitOpacity, placePop, close }) {
  const panel = Object.assign(document.createElement("div"), { id: "texture-picker" });
  const groups = textureGroups();
  const items = new Map(groups.flatMap(group => group.items.map(item => [textureId(item), item])));
  const grid = () => Object.assign(document.createElement("div"), { className: "texture-grid" });
  const recent = grid();
  recent.id = "texture-recent";
  const catalogue = Object.assign(document.createElement("div"), { className: "picker-groups" });
  catalogue.append(Object.assign(document.createElement("p"), { className: "pop-label", textContent: "Recent" }), recent);
  host.replaceChildren(panel);
  panel.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      close();
    } else if (event.key === "Enter" && event.target.tagName === "SUMMARY") event.stopPropagation();
  });

  function cell(id, spec) {
    const item = items.get(textureId(spec));
    const button = Object.assign(document.createElement("button"), { type: "button", id, title: item.name });
    button.dataset.paint = textureId(item);
    button.setAttribute("aria-label", item.name);
    button.append(Object.assign(document.createElement("img"), { src: textureImage(api, spec), alt: "" }));
    button.onclick = async () => {
      if (await commitStyle(spec)) remember(spec);
    };
    return button;
  }
  function renderRecent() {
    recent.replaceChildren();
    for (const [i, spec] of recentTextures(storage).entries()) {
      if (items.has(textureId(spec))) recent.append(cell("texture-recent-" + i, spec));
    }
  }
  function remember(spec) {
    pushRecentTexture(storage, spec);
    renderRecent();
    refresh();
  }

  const sections = groups.map(({ name, items }, i) => {
    const id = "texture-group-" + i;
    const details = Object.assign(document.createElement("details"), { id, open: i === 0 });
    const summary = Object.assign(document.createElement("summary"), { id: id + "-toggle", textContent: name });
    const cells = grid();
    details.append(summary, cells);
    catalogue.append(details);
    let previous;
    function populate(colours) {
      if (!details.open) return;
      const coloured = items[0].kind !== "texture";
      const key = coloured ? specKey(colours) : name;
      if (key === previous) return;
      cells.replaceChildren(...items.map(item => cell("texture-" + textureId(item), coloured ? { ...item, ...colours } : item)));
      previous = key;
    }
    details.ontoggle = () => { if (panel.isConnected) { refresh(); placePop(); } };
    return populate;
  });

  const sliders = [
    ["ox", "offset-x", "Offset X", -128, 128, 0], ["oy", "offset-y", "Offset Y", -128, 128, 0],
    ["angleDeg", "rotation", "Rotation", 0, 360, 0], ["scalePct", "scale", "Scale", 1, 400, 100],
  ].map(([key, suffix, label, min, max, initial]) => {
    const id = "texture-" + suffix;
    const row = Object.assign(document.createElement("label"), { htmlFor: id, className: "texture-slider" });
    const input = Object.assign(document.createElement("input"), { type: "range", id, title: label, min, max });
    const output = document.createElement("output");
    output.htmlFor = id;
    function display() {
      output.value = input.value + (key === "scalePct" ? "%" : key === "angleDeg" ? "°" : "");
    }
    input.oninput = display;
    input.onchange = async () => {
      if (await commitTransform(key, Number(input.value))) {
        const { spec, transform } = getStyle();
        if (spec) remember({ ...spec, ...transform });
      }
    };
    row.append(label, input, output);
    panel.append(row);
    return (spec, transform) => {
      const value = Math.round(transform[key] ?? initial);
      input.min = Math.min(min, value);
      input.max = Math.max(max, value);
      input.value = value;
      input.disabled = !spec;
      display();
    };
  });

  let syncOpacity = () => {};
  function refresh() {
    syncOpacity();
    const { spec, transform, colours } = getStyle();
    for (const populate of sections) populate(colours);
    for (const sync of sliders) sync(spec, transform);
    for (const b of panel.querySelectorAll("[data-paint]"))
      b.setAttribute("aria-pressed", String(!!spec && b.dataset.paint === textureId(spec)));
  }
  panel.append(catalogue);
  renderRecent();
  if (getOpacity && commitOpacity) {
    const row = Object.assign(document.createElement("label"), { htmlFor: "texture-opacity", className: "texture-slider" });
    const input = Object.assign(document.createElement("input"), { type: "range", id: "texture-opacity", title: "Opacity", min: 0, max: 100 });
    const output = document.createElement("output");
    output.htmlFor = input.id;
    const show = () => { output.value = input.value + "%"; };
    input.oninput = show;
    input.onchange = async () => { await commitOpacity(Number(input.value)); syncOpacity(); };
    row.append("Opacity", input, output);
    panel.append(row);
    syncOpacity = () => { input.value = Math.round(getOpacity()); show(); };
  }
  refresh();
  placePop();
  panel.querySelector("summary").focus({ preventScroll: true });
  return refresh;
}
