import { exampleSvg, families, familyOf } from "./qso-cards.js";

const groups = [
  ["QSL and contest", ["classic", "minimal", "contest"]],
  ["Activations", ["pota", "sota"]],
  ["DX and satellite", ["dx", "sat"]],
  ["Greetings and reports", ["holiday", "swl", "ft8", "eyeball"]],
];
const starKey = "scribe.starred-families.v1";

export function starredFamilies() {
  try {
    const keys = JSON.parse(localStorage.getItem(starKey));
    return Array.isArray(keys) ? keys : [];
  } catch { return []; }
}

export function createTemplatePicker(api, host = document.body) {
  const { templates, themes } = JSON.parse(api.starter_palette());
  const dialog = document.createElement("dialog");
  dialog.className = "template-picker";
  dialog.setAttribute("role", "dialog");
  dialog.setAttribute("aria-modal", "true");
  dialog.setAttribute("aria-label", "Choose a card look");
  dialog.innerHTML = `
    <section><label>Find a template<input type="search" autofocus></label>
      <div class="picker-families"></div></section>
    <section><svg class="picker-preview" role="img" aria-label="Card preview"><image width="100%" height="100%"/></svg>
      <h3>Style</h3><div class="picker-strip" role="group" aria-label="Style"></div>
      <h3>Theme</h3><div class="picker-strip" role="group" aria-label="Theme"></div>
      <div class="row"><button type="button" class="primary">Use this</button>
        <button type="button">Cancel</button></div></section>`;
  host.append(dialog);
  const search = dialog.querySelector("input");
  const grid = dialog.querySelector(".picker-families");
  const preview = dialog.querySelector(".picker-preview");
  const [styles, colors] = dialog.querySelectorAll(".picker-strip");
  const [use, cancel] = dialog.querySelectorAll(".row button");
  const cache = new Map();
  let allowed, layout, theme, options, starred;

  // An SVG image keeps the renderer's gradient and clip IDs local to each card.
  function artwork(design, color) {
    const key = design.id + "/" + color;
    if (!cache.has(key)) {
      cache.set(key, "data:image/svg+xml;charset=utf-8," + encodeURIComponent(exampleSvg(api, design, color)));
    }
    return cache.get(key);
  }

  const pending = new WeakMap();
  const observer = new IntersectionObserver(entries => {
    for (const { target, isIntersecting } of entries) {
      if (!isIntersecting || !dialog.open || !target.isConnected) continue;
      target.firstElementChild.setAttribute("href", artwork(...pending.get(target)));
      observer.unobserve(target);
    }
  });

  function choice(design, color, label, action) {
    const button = document.createElement("button");
    button.type = "button";
    button.onclick = action;
    button.innerHTML = '<svg class="picker-thumb" aria-hidden="true"><image width="100%" height="100%"/></svg>';
    const thumb = button.firstElementChild;
    pending.set(thumb, [design, color]);
    observer.observe(thumb);
    button.append(label);
    return button;
  }

  function clear(container) {
    for (const thumb of container.querySelectorAll(".picker-thumb")) observer.unobserve(thumb);
    container.replaceChildren();
  }

  function mark(container, attribute, value) {
    for (const button of container.querySelectorAll("[" + attribute + "]")) {
      button.setAttribute("aria-pressed", String(button.getAttribute(attribute) === String(value)));
    }
  }

  function showTheme(color) {
    theme = color;
    preview.firstElementChild.setAttribute("href", artwork(layout, theme));
    mark(colors, "data-theme-id", theme);
  }

  function showStyle(design, color) {
    layout = design;
    clear(colors);
    for (const t of themes) {
      const button = choice(layout, t.id, t.label, () => showTheme(t.id));
      button.dataset.themeId = t.id;
      colors.append(button);
    }
    colors.scrollLeft = 0;
    mark(styles, "data-template-id", layout.id);
    showTheme(color);
  }

  function showFamily(design, color) {
    const key = familyOf(design);
    clear(styles);
    for (const t of allowed.filter(t => familyOf(t) === key)) {
      const button = choice(t, t.default_theme, t.label, () => showStyle(t, theme));
      button.dataset.templateId = t.id;
      styles.append(button);
    }
    mark(grid, "data-family", key);
    showStyle(design, color);
  }

  function listFamilies() {
    const query = search.value.trim().toLowerCase();
    clear(grid);
    for (const [title, keys] of [["Starred", [...starred]], ...groups]) {
      const tiles = document.createElement("div");
      tiles.className = "picker-tiles";
      for (const key of keys) {
        if (title !== "Starred" && starred.has(key)) continue;
        const designs = allowed.filter(t => familyOf(t) === key);
        if (!designs.some(t => [families[key], t.key, t.label, t.orientation].join(" ").toLowerCase().includes(query))) continue;
        const first = designs[0];
        const tile = document.createElement("div");
        const button = choice(first, first.default_theme, families[key], () => {
          if (familyOf(layout) !== key) showFamily(first, first.default_theme);
        });
        button.dataset.family = key;
        const star = document.createElement("button");
        star.type = "button";
        star.className = "picker-star";
        star.textContent = starred.has(key) ? "★" : "☆";
        star.setAttribute("aria-label", "Star " + families[key]);
        star.setAttribute("aria-pressed", String(starred.has(key)));
        star.onclick = () => {
          if (starred.has(key)) starred.delete(key);
          else starred.add(key);
          try { localStorage.setItem(starKey, JSON.stringify([...starred])); } catch { /* Storage may be disabled. */ }
          listFamilies();
          grid.querySelector(`[data-family="${key}"] + button`).focus();
        };
        tile.append(button, star);
        tiles.append(tile);
      }
      if (tiles.childElementCount) {
        const heading = document.createElement("h3");
        heading.textContent = title;
        grid.append(heading, tiles);
      }
    }
    if (layout) mark(grid, "data-family", familyOf(layout));
  }

  function finish(used) {
    if (!dialog.open) return;
    try {
      if (used) options.onUse({ layout, theme });
      else options.onCancel?.();
    } finally {
      dialog.close();
      observer.disconnect();
      options = null;
    }
  }
  search.oninput = listFamilies;
  dialog.onkeydown = event => event.stopPropagation();
  dialog.oncancel = event => { event.preventDefault(); finish(false); };
  cancel.onclick = () => finish(false);
  use.onclick = () => finish(true);

  return {
    open(config) {
      if (dialog.open) finish(false);
      options = config;
      const { allowedIds, current } = options;
      allowed = allowedIds ? templates.filter(t => allowedIds.includes(t.id)) : templates;
      layout = allowed.find(t => t.id === current?.template) ?? allowed[0];
      starred = new Set(starredFamilies());
      search.value = "";
      listFamilies();
      use.disabled = !layout;
      if (layout) {
        const selected = layout.id === current?.template && themes.some(t => t.id === current.theme);
        showFamily(layout, selected ? current.theme : layout.default_theme);
      } else {
        clear(styles);
        clear(colors);
        preview.firstElementChild.removeAttribute("href");
      }
      dialog.showModal();
      dialog.scrollTop = 0;
      search.focus();
    },
    close() { finish(false); },
    get isOpen() { return dialog.open; },
  };
}
