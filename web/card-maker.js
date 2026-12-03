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
    if (!source) return api.encode(JSON.stringify(made));
    const doc = structuredClone(source);
    if (expanded) doc.chunks[0].ops.push(...made.chunks[0].ops);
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
    const kind = label(extras, "Artwork", element("select"));
    kind.add(new Option("Text", "text"));
    for (const item of library.filter((i) => Number.isInteger(i.id) && !i.hex))
      kind.add(new Option(item.name, String(item.id)));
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
      addition = {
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
    restore(doc) {
      close();
      if (
        !doc ||
        doc.chunks[0]?.type !== "H" ||
        !isRef(doc.chunks[1] || {}) ||
        doc.chunks.slice(2).some((c) => c.type !== "D")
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
      const ops = id === "text"
        ? [["TSIZE", size], ["TEXT", p, text]]
        : [["USE", item.id, p, size]];
      pin(source, item);
      source.chunks.push({ type: "D", pass: 0, cmode: 0, ops });
      addition = null;
      document.querySelector("#remove-card-addition").disabled = false;
      update();
    },
  };
}
