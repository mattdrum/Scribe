import { matchesSymbol, searchTerms } from "./symbol-search.js";
import { blankDoc, effectParts, nextUserId, objectBounds } from "./model.js";
import { businessContact } from "./card-records.js";
import { gradientFill } from "./fills.js";
// A library card consists of a standard TPLREF and ordinary drawing chunks above it.

function element(tag, text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}
function label(parent, text, control) {
  const wrap = element("label", text);
  control.setAttribute("aria-label", text);
  wrap.append(control);
  parent.append(wrap);
  return control;
}
function button(parent, text, handler) {
  const node = element("button", text);
  node.type = "button";
  node.onclick = handler;
  parent.append(node);
  return node;
}
function category(pack, template) {
  if (pack === 2)
    return [
      "On-air cards",
      "Reception reports",
      "Reception reports",
      "Business cards",
      "QSO cards",
      "Station information",
      "Station information",
    ][template.id - 1];
  if (/Holiday|meetup/.test(template.label)) return "Greetings and meetups";
  if (/SWL/.test(template.label)) return "Reception reports";
  return "QSO cards";
}

export function cardMaker(api, library, { show, unlock, pin, blank }) {
  const host = document.querySelector("#templates");
  const picker = element("select"),
    form = element("form");
  picker.setAttribute("aria-label", "Template");
  picker.add(new Option("Choose a template…", ""));
  form.onsubmit = (event) => event.preventDefault();
  host.append(picker, form);
  const palette = JSON.parse(api.starter_palette());
  const groups = new Map(),
    catalog = new Map();
  for (const [pack, data] of [
    [1, palette],
    [2, palette.station],
  ]) {
    for (const layout of data.templates) {
      const group = category(pack, layout),
        key = pack + "-" + layout.id;
      if (!groups.has(group)) {
        const node = element("optgroup");
        node.label = group;
        groups.set(group, node);
        picker.append(node);
      }
      groups.get(group).append(new Option(layout.label, key));
      catalog.set(key, { pack, layout, themes: data.themes });
    }
  }
  let current, source, spec, addition, notice, validity;
  const fields = new Map();
  let newFile = false;
  function setValid(valid) {
    for (const id of ["save", "export", "save-new"])
      document.getElementById(id).disabled = !valid;
    if (validity) validity.disabled = !valid;
  }
  function close() {
    current = null;
    source = null;
    addition = null;
    picker.value = "";
    form.replaceChildren();
    setValid(true);
    document.body.classList.remove("template-mode");
  }
  function bytes(expanded) {
    const made = JSON.parse(
      api.decode_json(
        api.starter_card(JSON.stringify({ ...spec, by_ref: !expanded })),
      ),
    );
    const contact = expanded && businessContact(spec);
    if (contact?.length) {
      made.chunks.push({type:"r", ops:[["VCARD", contact]]});
      made.caps |= 32;
    }
    if (!source) return api.encode(JSON.stringify(made));
    const doc = structuredClone(source);
    // Drop a previous backdrop's pins when the new card and its additions no longer use them.
    const pins = made.chunks[0].ops
      .filter((op) => op[0] === "REQLIB")
      .map((op) => op[1]);
    const uses = doc.chunks
      .slice(2)
      .flatMap((c) => c.ops.filter((op) => op[0] === "USE").map((op) => op[1]));
    const sources = uses.map(id => effectParts(id)?.source ?? id);
    doc.chunks[0].ops = doc.chunks[0].ops.filter((op) => {
      if (op[0] !== "REQLIB" || pins.includes(op[1])) return true;
      if (op[1] === 14) return uses.some((id) => id >= 268435456);
      if (op[1] === 15) return sources.some(id => id >= 20710 && id <= 20760);
      if (op[1] === 13) return sources.some(id => id >= 20000 && id <= 20708);
      return true;
    });
    // Carry dependencies introduced by the chosen backdrop into a reopened card.
    for (const op of made.chunks[0].ops) {
      if (
        (expanded || op[0] === "REQLIB") &&
        !doc.chunks[0].ops.some(
          (old) => JSON.stringify(old) === JSON.stringify(op),
        )
      )
        doc.chunks[0].ops.push(op);
    }
    doc.caps |= made.caps;
    doc.chunks.splice(doc.chunks.findIndex(isRef), 1, ...made.chunks.slice(1));
    return api.encode(JSON.stringify(doc));
  }
  function isRef(chunk) {
    return chunk.type === "x" && chunk.ext_id === 67;
  }
  function update() {
    try {
      for (const [name, { input, type }] of fields) {
        const value = input.value.trim();
        if (!value) delete spec.slots[name];
        else
          spec.slots[name] =
            type === "qsos"
              ? value
                  .split(/\r?\n/)
                  .map((row) => row.split(",").map((x) => x.trim()))
              : value;
      }
      const result = bytes(false);
      show(result, current.layout.label, newFile);
      newFile = false;
      setValid(true);
      notice.textContent = "";
      return true;
    } catch (error) {
      notice.textContent = String(error.message || error);
      setValid(false);
      return false;
    }
  }
  function select(key, restored = null, doc = null) {
    newFile = !restored;
    current = catalog.get(key);
    source = doc ? structuredClone(doc) : null;
    addition = null;
    fields.clear();
    const { layout, themes, pack } = current;
    picker.value = key;
    form.replaceChildren();
    document.body.classList.add("template-mode");
    spec = restored || {
      pack_id: pack,
      template: layout.id,
      theme: null,
      slots: {},
      overrides: {},
    };
    form.append(
      element(
        "p",
        "Fill in the fields and choose a theme. The base artwork is locked.",
      ),
    );
    for (const [i, name] of layout.slots.entries()) {
      const schema = palette.slots.find((s) => s.name === name);
      if (!schema) continue;
      const input = element(schema.type === "qsos" ? "textarea" : "input");
      if (layout.inputs) input.maxLength = 80;
      const caption = layout.inputs?.[i]?.[0] || schema.label;
      const example = layout.inputs?.[i]?.[1] || schema.example;
      if (!restored && layout.inputs) spec.slots[name] = example;
      if (schema.type === "date") {
        input.type = "date";
        input.min = "2020-01-01";
      }
      if (schema.type === "qsos") {
        input.placeholder = "W1AW, 1432, 20 m, CW, 599, 579";
        input.value = (spec.slots[name] || [])
          .map((row) => row.join(", "))
          .join("\n");
        label(
          form,
          caption +
            " (one contact per line: call, UTC, band, mode, sent, received)",
          input,
        );
      } else {
        input.placeholder = example;
        input.value = spec.slots[name] || "";
        label(form, caption, input);
      }
      fields.set(name, { input, type: schema.type });
      input.oninput = update;
    }
    const theme = label(form, "Theme", element("select"));
    for (const t of themes) theme.add(new Option(t.label, t.id));
    theme.value = spec.theme || layout.default_theme;
    theme.onchange = () => {
      spec.theme = Number(theme.value);
      update();
    };
    const flag = label(form, "Background flag", element("select"));
    flag.add(new Option("No flag", ""));
    for (const [pack, title] of [[13, "Countries and territories"], [15, "U.S. states"]]) {
      const group = element("optgroup");
      group.label = title;
      const items = library.filter(item => item.code && item.requires?.[0] === pack);
      for (const item of items.sort((a, b) => a.name.localeCompare(b.name)))
        group.append(new Option(item.name, item.id));
      flag.append(group);
    }
    flag.value = spec.flag || "";
    const opacity = label(form, "Flag opacity (%)", element("input"));
    opacity.type = "number";
    opacity.min = 0;
    opacity.max = 100;
    opacity.value = Math.round(((spec.flag_opacity ?? 64) * 100) / 255);
    opacity.disabled = !flag.value;
    opacity.oninput = () => {
      if (opacity.value && opacity.checkValidity()) {
        spec.flag_opacity = Math.round((Number(opacity.value) * 255) / 100);
        update();
      }
    };
    const fade = label(form, "Flag opacity style", element("select"));
    ["Uniform", "Left to right", "Top to bottom", "Center to edges"].forEach(
      (name, i) => fade.add(new Option(name, i)),
    );
    fade.value = spec.flag_direction || 0;
    const last = label(form, "Flag end opacity (%)", element("input"));
    last.type = "number";
    last.min = 0;
    last.max = 100;
    last.value = Math.round(((spec.flag_end ?? 0) * 100) / 255);
    function flagState() {
      fade.disabled = opacity.disabled = !flag.value;
      last.disabled = !flag.value || fade.value === "0";
    }
    flag.onchange = () => {
      spec.flag = flag.value ? Number(flag.value) : null;
      flagState();
      update();
    };
    fade.onchange = () => {
      spec.flag_direction = Number(fade.value);
      flagState();
      update();
    };
    last.oninput = () => {
      if (last.value && last.checkValidity()) {
        spec.flag_end = Math.round((Number(last.value) * 255) / 100);
        update();
      }
    };
    flagState();
    const colors = element("details");
    colors.append(element("summary", "Custom colors"));
    form.append(colors);
    for (const [role, title, initial] of [
      ["accent", "Accent color", "#145653"],
      ["accent2", "Second accent color", "#20648c"],
    ]) {
      const input = element("input");
      input.type = "color";
      input.value = spec.overrides[role] || initial;
      label(colors, title, input);
      input.oninput = () => {
        spec.overrides[role] = input.value;
        update();
      };
    }
    button(colors, "Use theme colors", () => {
      spec.overrides = {};
      select(key, spec, source);
      update();
    });
    const extras = element("fieldset");
    extras.append(element("legend", "Add artwork"));
    form.append(extras);
    const artworkSearch = label(extras, "Find artwork or equipment", element("input"));
    artworkSearch.type = "search";
    artworkSearch.placeholder = "Name, model or part number";
    const kind = label(extras, "Artwork", element("select"));
    function choices() {
      const terms = searchTerms(artworkSearch.value);
      kind.replaceChildren(new Option("Text", "text"));
      for (const item of library) {
        if (!Number.isInteger(item.id) || (!terms.length && item.equipment && !item.legacy)) continue;
        if (matchesSymbol(item,terms)) kind.add(new Option(item.name, String(item.id)));
      }
      if (terms.length && kind.options.length > 1) kind.selectedIndex = 1;
    }
    choices();
    artworkSearch.oninput = () => { choices(); kind.onchange(); };
    const words = label(extras, "Text to add", element("input"));
    const size = label(extras, "Artwork size", element("input"));
    size.type = "number";
    size.min = 1;
    size.max = 255;
    size.value = 22;
    kind.onchange = () => {
      words.parentNode.hidden = kind.value !== "text";
      addition = null;
    };
    const appearance = element("details");
    appearance.append(element("summary", "Artwork appearance"));
    extras.append(appearance);
    const effect = label(appearance, "Artwork effect", element("select"));
    for (const [value, name] of [
      ["uniform", "Uniform opacity"],
      ["opacity", "Opacity gradient"],
      ["color", "Color gradient"],
    ])
      effect.add(new Option(name, value));
    const orientation = label(
      appearance,
      "Artwork gradient direction",
      element("select"),
    );
    for (const [value, name] of [
      ["horizontal", "Left to right"],
      ["vertical", "Top to bottom"],
      ["radial", "Center to edges"],
    ])
      orientation.add(new Option(name, value));
    function percent(name, value) {
      const input = label(appearance, name, element("input"));
      input.type = "number";
      input.min = 0;
      input.max = 100;
      input.value = value;
      return input;
    }
    const first = percent("Artwork opacity (%)", 100),
      end = percent("Artwork end opacity (%)", 0);
    const c1 = label(appearance, "Artwork first color", element("input")),
      c2 = label(appearance, "Artwork second color", element("input"));
    c1.type = c2.type = "color";
    c1.value = "#12364d";
    c2.value = "#ea8c62";
    effect.onchange = () => {
      orientation.disabled = end.disabled = effect.value === "uniform";
      c1.disabled = c2.disabled = effect.value !== "color";
    };
    effect.onchange();
    button(extras, "Place on card", () => {
      if (!update()) return;
      if (kind.value === "text" && !words.value.trim()) {
        notice.textContent = "Enter the text to place.";
        return;
      }
      if (!size.checkValidity() || !size.value) {
        notice.textContent = "Choose a size from 1 to 255.";
        return;
      }
      if (
        !first.value ||
        !first.checkValidity() ||
        (!end.disabled && (!end.value || !end.checkValidity()))
      ) {
        notice.textContent = "Enter opacity from 0 to 100.";
        return;
      }
      addition = {
        effect: effect.value,
        direction: orientation.value,
        first: Math.round((first.valueAsNumber * 255) / 100),
        last: Math.round((end.valueAsNumber * 255) / 100),
        c1: c1.value,
        c2: c2.value,
        id: kind.value,
        text: words.value.trim(),
        size: Number(size.value),
      };
      notice.textContent = "Tap the preview where the artwork should go.";
      document.querySelector("#view").scrollIntoView({ block: "nearest" });
    });
    const remove = button(extras, "Remove last addition", () => {
      const index = source?.chunks.findLastIndex((c) => c.type === "D");
      if (index >= 0) {
        source.chunks.splice(index, 1);
        update();
      }
    });
    remove.disabled = !source?.chunks.some((c) => c.type === "D");
    remove.id = "remove-card-addition";
    notice = element("p");
    notice.setAttribute("role", "status");
    form.append(notice);
    validity = button(form, "Open template in editor", () => {
      if (update()) unlock(bytes(true), layout.label);
    });
    setValid(true);
    if (!restored) update();
  }
  picker.onchange = () => {
    if (picker.value) select(picker.value);
    else blank();
  };
  return {
    close,
    get active() {
      return !!current;
    },
    get contact() { return current ? businessContact(spec) : null; },
    changeRecords(change) {
      if (!source) source = JSON.parse(api.decode_json(bytes(false)));
      const proposed = structuredClone(source);
      change(proposed);
      const previous = source;
      source = proposed;
      if (!update()) { source = previous; throw Error(notice.textContent); }
    },
    restore(doc) {
      close();
      if (
        !doc ||
        doc.chunks[0]?.type !== "H" ||
        !isRef(doc.chunks[1] || {}) ||
        doc.chunks.slice(2).some((c) => c.type !== "D" &&
          (c.type !== "r" || c.ops.some(([op]) => op === "SIG" || op === "HASH")))
      )
        return;
      try {
        const r = JSON.parse(api.starter_read(doc.chunks[1].data.$hex)),
          key = r.pack_id + "-" + r.template;
        if (catalog.has(key)) select(key, r, doc);
      } catch {
        /* Unknown references stay in the receiver. */
      }
    },
    place(position) {
      if (!addition) return;
      const { id, text, size } = addition,
        p = position.map(Math.round);
      if (!source) source = JSON.parse(api.decode_json(bytes(false)));
      const item = library.find((i) => i.id === Number(id) && !i.hex);
      let ops;
      if (addition.effect === "uniform") {
        ops =
          id === "text"
            ? [
                ["TSIZE", size],
                ["TEXT", p, text],
              ]
            : [["USE", item.id, p, size]];
        if (addition.first !== 255) ops.unshift(["ALPHA", addition.first]);
      } else {
        const sourceId = id === "text" ? nextUserId(source) : item.id;
        if (sourceId == null) {
          notice.textContent = "This file has no free short symbol ID.";
          return;
        }
        const art =
          id === "text"
            ? [
                ["TSIZE", size],
                ["TEXT", [0, 0], text],
              ]
            : [["USE", item.id, [0, 0], 16]];
        const box = objectBounds(art, source);
        const paintDoc = blankDoc(),
          tint = addition.effect === "color";
        const paint = gradientFill(
          paintDoc,
          addition.direction,
          tint ? addition.c1 : "#ffffff",
          tint ? addition.c2 : "#ffffff",
          [box.x, box.y, box.w, box.h],
          addition.first,
          addition.last,
        );
        ops = [...paintDoc.chunks[0].ops];
        if (id === "text") ops.push(["SYMDEF", sourceId, art]);
        ops.push([
          "USE",
          268435456 + (sourceId * 2 + Number(tint)) * 65536 + paint - 1,
          p,
          id === "text" ? 16 : size,
        ]);
        pin(source, { requires: [14, 1, "9c41dffe"] });
      }
      pin(source, item);
      source.chunks.push({ type: "D", pass: 0, cmode: 0, ops });
      addition = null;
      document.querySelector("#remove-card-addition").disabled = false;
      update();
    },
  };
}
