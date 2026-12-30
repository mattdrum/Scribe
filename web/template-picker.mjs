import artStyles from "./art-catalog.mjs";
import { artLayout, restoreArt, stages } from "./art-styles.mjs";
import { exampleCard, exampleSvg, families, familyOf } from "./qso-cards.js";

const groups = [
  ["QSO stages", Object.keys(stages)],
  ["Activations", ["pota", "sota"]],
  ["Contest and DX", ["contest", "dx", "sat"]],
  ["Greetings and reports", ["holiday", "swl", "ft8", "eyeball"]],
];
const specialtyArt = {
  pota: ["pota-activation"], sota: ["sota-summit"], contest: ["field-day-ops"],
  dx: ["island-dxpedition", "new-years-dx", "sstv-world-dx"], sat: ["29", "sstv-iss-ariss"],
  holiday: ["christmas-shack", "new-years-dx", "july-fourth", "thanksgiving-harvest", "halloween-cw", "easter-spring", "memorial-day"],
};
const stageOf = key => Object.hasOwn(stages, key) ? key : key === "holiday" ? "QSL" : "CQ";
const templateOf = family => ["classic", "minimal"].includes(family) ? "QSL" : family;
const paperStyle = design => design.key.replace(/-[lp]\b/, "");
const labelOf = key => families[key] ?? key;
const starKey = "scribe.starred-families.v1";

function storedStars() {
  try {
    const keys = JSON.parse(localStorage.getItem(starKey));
    return Array.isArray(keys) ? keys : [];
  } catch { return []; }
}

export function starredFamilies() {
  return storedStars().flatMap(k => k === "QSL" ? ["classic", "minimal"] : [k]);
}

function catalog(templates, allowedIds) {
  const result = new Map();
  for (const key of groups.flatMap(([, keys]) => keys)) {
    const entries = [];
    const papers = new Map();
    for (const t of templates) {
      if (templateOf(familyOf(t)) !== key || (allowedIds && !allowedIds.includes(t.id))) continue;
      const id = paperStyle(t);
      if (!papers.has(id)) papers.set(id, []);
      papers.get(id).push(t);
    }
    for (const [id, views] of papers) {
      const name = views[0].label.replace(/ \((landscape|portrait)\)$/i, "");
      entries.push({ id, name, title: name, views, first: views[0] });
    }
    if (!allowedIds) for (const art of artStyles) {
      if (!Object.hasOwn(stages, key) && !specialtyArt[key]?.includes(art.slug)) continue;
      entries.push({ art, name: art.short, title: art.name, first: artLayout(art, stageOf(key), false) });
    }
    if (entries.length) result.set(key, entries);
  }
  return result;
}

export function createTemplatePicker(api, host = document.body) {
  const { templates, themes } = JSON.parse(api.starter_palette());
  const dialog = document.createElement("dialog");
  dialog.className = "template-picker";
  dialog.setAttribute("role", "dialog");
  dialog.setAttribute("aria-modal", "true");
  dialog.setAttribute("aria-label", "Choose a card look");
  dialog.innerHTML = `
    <section><h2>Template</h2><label>Find a template<input type="search" autofocus></label>
      <div class="picker-families"></div></section>
    <section><svg class="picker-preview" role="img" aria-label="Card preview"><image width="100%" height="100%"/></svg>
      <h3>Style</h3><div class="picker-strip" role="group" aria-label="Style"></div>
      <h3>Orientation</h3><div role="group" aria-label="Orientation"></div>
      <h3>Color Theme</h3><div class="picker-strip" role="group" aria-label="Color Theme"></div>
      <label title="Play and send this animation (+3 bytes)"><input type="checkbox"> Animate</label>
      <div class="row"><button type="button" class="primary">Use this</button>
        <button type="button">Cancel</button></div></section>`;
  const search = dialog.querySelector("input");
  const grid = dialog.querySelector(".picker-families");
  const preview = dialog.querySelector(".picker-preview");
  const [styles, orientation, colors] = dialog.querySelectorAll('[role="group"]');
  const [use, cancel] = dialog.querySelectorAll(".row button");
  const animation = dialog.querySelector('[type="checkbox"]');
  let timer;
  const cache = new Map();
  let available, key, entry, layout, theme, options, starKeys;
  // An SVG image keeps the renderer's gradient and clip IDs local to each card.
  function artwork(design, color) {
    const key = design.id + "/" + (design.ref ? JSON.stringify(design.ref) : color);
    if (!cache.has(key)) {
      if (cache.size >= 80) cache.delete(cache.keys().next().value);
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

  function updatePreview() {
    clearInterval(timer);
    animation.parentElement.hidden = !layout?.canAnimate;
    animation.checked = !!layout?.animated;
    const image = preview.firstElementChild;
    if (!layout) return image.removeAttribute("href");
    if (!layout.animated) return image.setAttribute("href", artwork(layout, theme));
    const bytes = exampleCard(api, layout);
    const start = performance.now();
    let duration = Infinity;
    function frame() {
      const view = JSON.parse(api.receiver(bytes, ((performance.now() - start) % duration) / 1000));
      duration = view.timeline?.duration_ms || Infinity;
      image.setAttribute("href", "data:image/svg+xml;charset=utf-8," + encodeURIComponent(view.svg));
    }
    frame();
    timer = setInterval(frame, 100);
  }

  function showGroup(container, visible) {
    container.hidden = container.previousElementSibling.hidden = !visible;
  }

  function setArt(portrait, variant) {
    layout = artLayout(entry.art, stageOf(key), portrait, animation.checked, variant);
    updatePreview();
  }

  function showColors() {
    clear(colors);
    const palettes = entry.art ? entry.art.palettes : themes;
    showGroup(colors, palettes?.length > 1);
    if (colors.hidden) return;
    for (const p of palettes) {
      const design = entry.art ? artLayout(entry.art, layout.stage, layout.portrait, false, p.variant) : layout;
      const button = choice(design, p.id, p.label, () => {
        if (entry.art) {
          setArt(layout.portrait, p.variant);
          mark(colors, "data-art-variant", layout.artVariant);
        } else {
          theme = p.id;
          mark(colors, "data-theme-id", theme);
          updatePreview();
        }
      });
      if (entry.art) button.dataset.artVariant = p.variant;
      else button.dataset.themeId = p.id;
      colors.append(button);
    }
    if (entry.art) mark(colors, "data-art-variant", layout.artVariant);
    else mark(colors, "data-theme-id", theme);
  }

  function selectStyle(next, design, color) {
    entry = next;
    layout = design;
    theme = entry.art ? undefined : color ?? design.default_theme;
    mark(styles, "data-paper", entry.id);
    mark(styles, "data-art", entry.art?.index);
    orientation.replaceChildren();
    showGroup(orientation, !!entry.art || entry.views.length > 1);
    if (!orientation.hidden) for (const portrait of [false, true]) {
      const label = portrait ? "Portrait" : "Landscape";
      const view = entry.views?.find(t => t.orientation === label.toLowerCase());
      const button = document.createElement("button");
      button.textContent = label;
      button.dataset.portrait = portrait;
      if (view) button.dataset.templateId = view.id;
      button.onclick = () => {
        if (entry.art) setArt(portrait, layout.artVariant);
        else { layout = view; updatePreview(); }
        mark(orientation, "data-portrait", portrait);
        showColors();
      };
      orientation.append(button);
    }
    mark(orientation, "data-portrait", layout.portrait ?? (layout.orientation === "portrait"));
    showColors();
    updatePreview();
  }

  function centerSelectedStyle() {
    const tile = styles.querySelector('[aria-pressed="true"]');
    if (tile) styles.scrollLeft += tile.getBoundingClientRect().left - styles.getBoundingClientRect().left
      - (styles.clientWidth - tile.offsetWidth) / 2;
  }

  function chooseTemplate(nextKey, selected, design, color) {
    key = nextKey;
    const entries = available.get(key);
    selected ??= entries[0];
    clear(styles);
    for (const item of entries) {
      const t = item.first;
      const button = choice(t, t.default_theme, item.name, () => {
        if (entry === item) return;
        const portrait = layout.portrait ?? (layout.orientation === "portrait");
        const view = item.art ? artLayout(item.art, stageOf(key), portrait, animation.checked)
          : item.views.find(v => v.orientation === (portrait ? "portrait" : "landscape")) ?? t;
        selectStyle(item, view, theme);
      });
      button.title = item.title;
      if (item.art) button.dataset.art = item.art.index;
      else {
        button.dataset.paper = item.id;
        if (item.views.length === 1) button.dataset.templateId = t.id;
      }
      styles.append(button);
    }
    mark(grid, "data-family", key);
    selectStyle(selected, design ?? selected.first, color);
    centerSelectedStyle();
  }

  animation.onchange = () => setArt(layout.portrait, layout.artVariant);

  function listFamilies() {
    const starred = new Set(starKeys.map(templateOf));
    const query = search.value.trim().toLowerCase();
    clear(grid);
    for (const [title, keys] of [["Starred", [...starred]], ...groups]) {
      const tiles = document.createElement("div");
      tiles.className = "picker-tiles";
      for (const k of keys) {
        if (title !== "Starred" && starred.has(k)) continue;
        const entries = available.get(k);
        if (!entries) continue;
        const label = labelOf(k);
        const matchesTemplate = (k + " " + label).toLowerCase().includes(query);
        const match = matchesTemplate ? entries[0] : entries.find(item => {
          const labels = item.views?.map(view => view.label) ?? [];
          return [item.name, item.title, item.art?.slug, ...labels].join(" ").toLowerCase().includes(query);
        });
        if (!match) continue;
        const tile = document.createElement("div");
        const first = match.first;
        const button = choice(first, first.default_theme, label, () => {
          const next = matchesTemplate && entry?.art
            ? entries.find(item => item.art === entry.art) ?? match : match;
          if (key === k && (matchesTemplate || entry === next)) return;
          const design = next.art && next.art === entry?.art
            ? artLayout(next.art, stageOf(k), layout.portrait, layout.animated, layout.artVariant) : next.first;
          chooseTemplate(k, next, design);
        });
        button.dataset.family = k;
        const star = document.createElement("button");
        star.type = "button";
        star.className = "picker-star";
        star.textContent = starred.has(k) ? "★" : "☆";
        star.setAttribute("aria-label", "Star " + label);
        star.setAttribute("aria-pressed", String(starred.has(k)));
        star.onclick = () => {
          if (starred.has(k)) starKeys = starKeys.filter(stored => templateOf(stored) !== k);
          else starKeys.push(k);
          try { localStorage.setItem(starKey, JSON.stringify(starKeys)); } catch { /* Storage may be disabled. */ }
          listFamilies();
          grid.querySelector(`[data-family="${k}"] + button`).focus();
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
    mark(grid, "data-family", key);
  }
  function finish(used) {
    if (!dialog.open) return;
    try {
      if (used) options.onUse({ layout, theme });
      else options.onCancel?.();
    } finally {
      clearInterval(timer);
      dialog.close();
      dialog.remove();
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
      available = catalog(templates, allowedIds);
      starKeys = storedStars();
      search.value = "";
      const restored = !allowedIds && restoreArt(artStyles, current);
      const paper = templates.find(t => t.id === current?.template && (!allowedIds || allowedIds.includes(t.id)));
      key = restored ? restored.stage : paper ? templateOf(familyOf(paper)) : available.keys().next().value;
      listFamilies();
      use.disabled = !key;
      if (key) {
        const selected = available.get(key).find(item => restored ? item.art === restored.artStyle : item.views?.includes(paper));
        const color = paper && themes.some(t => t.id === current.theme) ? current.theme : undefined;
        chooseTemplate(key, selected, restored || paper, color);
      } else {
        layout = undefined;
        clear(styles);
        clear(colors);
        showGroup(colors, false);
        showGroup(orientation, false);
        updatePreview();
      }
      host.append(dialog);
      dialog.showModal();
      dialog.scrollTop = grid.parentElement.scrollTop = 0;
      search.focus();
      centerSelectedStyle();
    },
    close() { finish(false); },
    get isOpen() { return dialog.open; },
  };
}
