const $ = (id) => document.getElementById(id);
const signatures = new Set(["approved_signature", "replied_signature"]);

export function bindForms(api) {
  const dialog = $("form-editor");
  const fields = $("form-fields");
  const readback = $("form-readback");
  const picker = $("form-select");
  const inputs = new Map();
  let schema, form, parent, staged, mode, expandedRow, restoreScroll = 0, dirty = false;
  const bytesForField = new TextEncoder();

  function schemaOf() {
    schema ||= api.schema();
    if (!schema?.forms?.length) throw new Error("Typed form editor unavailable. Reload to get the matching viewer core.");
    return schema;
  }

  function resize(el) {
    if (!el.getClientRects().length) return;
    const border = el.offsetHeight - el.clientHeight;
    el.style.height = "auto";
    el.style.height = Math.max(el.scrollHeight + border, 112) + "px";
  }
  function exitExpand() {
    if (!expandedRow) return;
    const input = expandedRow.querySelector("textarea");
    expandedRow = null;
    input.closest(".ics-field")?.classList.remove("ics-focus");
    dialog.classList.remove("ics-expanded");
    $("form-collapse").hidden = true;
    resize(input);
    dialog.scrollTop = restoreScroll;
    input.focus({preventScroll:true});
  }
  function reset() {
    exitExpand();
    fields.replaceChildren();
    inputs.clear();
    readback.replaceChildren();
    $("form-feedback").textContent = "";
    $("form-issue").textContent = "";
    staged = null;
    dirty = false;
  }
  function list(values, labels) {
    readback.replaceChildren();
    for (const { key, label } of labels) {
      if (!values[key]) continue;
      const name = document.createElement("dt");
      name.textContent = key === "approved_name" ? "Approval reported by (unverified)" :
        signatures.has(key) ? label + " (reported, not verified)" : label;
      const value = document.createElement("dd");
      if (Array.isArray(values[key])) {
        const table = labels.find(f => f.key === key);
        for (const [index, row] of values[key].entries()) {
          const entry = document.createElement("section");
          const h = document.createElement("strong");
          h.textContent = `Row ${index + 1}`;
          entry.append(h);
          for (const col of table?.cols || []) {
            if (!row[col.key]) continue;
            const p = document.createElement("p");
            p.textContent = col.label + ": " + row[col.key];
            entry.append(p);
          }
          value.append(entry);
        }
      } else {
        value.textContent = values[key];
      }
      readback.append(name, value);
    }
  }
  function show(which) {
    $("form-inputs").hidden = which !== "edit";
    $("form-preview").hidden = which === "edit";
    $("form-save").hidden = which !== "preview";
    $("form-back").hidden = which !== "preview";
    $("form-draft-reply").hidden = which !== "read" || !parent?.reply4;
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
    for (const el of fields.querySelectorAll("textarea")) resize(el);
  }
  function report(error) {
    $("form-issue").textContent = error instanceof Error ? error.message : String(error);
    if (!dialog.open) dialog.showModal();
  }
  function makeInput(f, id, nested = false) {
    const row = document.createElement("div");
    row.className = "ics-field";
    const label = document.createElement("label");
    label.htmlFor = id;
    label.textContent = f.label;
    if (["time","datetime"].includes(f.type)) label.textContent += " · UTC";
    if (f.type === "latlon") label.textContent += " · latitude, longitude";
    if (f.type === "freq") label.textContent += " · MHz";
    if (!nested && !f.required && !f.label.includes("Optional")) label.textContent += " (optional)";
    // Optional booleans have three semantic states. A plain unchecked box
    // must not silently turn a missing answer into an explicit No.
    if (f.type === "enum:yes_no" && f.choices?.length === 2) {
      const panel = document.createElement("fieldset");
      const caption = document.createElement("legend");
      caption.textContent = f.label;
      const include = document.createElement("input");
      include.type = "checkbox";
      include.id = id + "-include";
      const includeLabel = document.createElement("label");
      includeLabel.htmlFor = include.id;
      includeLabel.append(include, " Include answer");
      const answer = document.createElement("input");
      answer.type = "checkbox";
      answer.id = id;
      answer.disabled = true;
      const answerLabel = document.createElement("label");
      answerLabel.htmlFor = answer.id;
      const status = document.createElement("span");
      status.textContent = "Not answered";
      answerLabel.append(answer, status);
      const yes = f.choices.find(c => c.label === "Yes");
      const no = f.choices.find(c => c.label === "No");
      function change() {
        dirty = true;
        answer.disabled = !include.checked;
        status.textContent = !include.checked ? "Not answered" : answer.checked ? "Yes" : "No";
      }
      include.onchange = answer.onchange = change;
      panel.className = "form-booleans";
      panel.append(caption,includeLabel,answerLabel);
      return {
        row: panel,
        input: { get value() {
          const choice = include.checked && (answer.checked ? yes : no);
          return choice ? String(choice.id) : "";
        }},
      };
    }
    const input = document.createElement(f.long ? "textarea" : f.choices ? "select" : "input");
    input.id = id;
    input.required = !nested && f.required;
    if (f.choices) {
      input.add(new Option("Select…", ""));
      for (const choice of f.choices) input.add(new Option(choice.label, String(choice.id)));
    } else if (f.long) {
      input.rows = 4;
      input.addEventListener("input", () => resize(input));
    } else {
      input.type = f.type === "date" ? "date" : f.type === "time" ? "time" :
        f.type === "datetime" ? "datetime-local" : "text";
      if (f.type === "int") input.inputMode = "numeric";
      if (f.type === "freq") input.inputMode = "decimal";
      if (f.type === "latlon") input.placeholder = "35.12345, -82.12345";
      if (input.type === "date" || input.type === "datetime-local") {
        input.min = input.type === "date" ? "2020-01-01" : "2020-01-01T00:00";
      }
      if (input.type === "text") input.maxLength = schemaOf().maxFieldBytes;
    }
    input.addEventListener("input", () => {
      dirty = true;
      const maxFieldBytes = schemaOf().maxFieldBytes;
      const tooLong = bytesForField.encode(input.value).length > maxFieldBytes;
      input.setCustomValidity(tooLong ? `This field exceeds the ${maxFieldBytes}-byte editor limit.` : "");
    });
    row.append(label, input);
    if (f.long) {
      const expand = document.createElement("button");
      expand.type = "button";
      expand.textContent = f.key === "reply" ? "Expand reply" : f.key === "message" ? "Expand message" : "Expand";
      expand.className = "ics-expand";
      expand.onclick = () => {
        restoreScroll = dialog.scrollTop;
        expandedRow = row;
        row.classList.add("ics-focus");
        dialog.classList.add("ics-expanded");
        $("form-collapse").hidden = false;
        resize(input);
        dialog.scrollTop = 0;
        input.focus({preventScroll:true});
      };
      row.append(expand);
    }
    return { row, input };
  }

  function makeTable(f) {
    const panel = document.createElement("fieldset");
    const caption = document.createElement("legend");
    caption.textContent = f.label;
    const container = document.createElement("div");
    const add = document.createElement("button");
    add.type = "button";
    add.textContent = "Add row · " + f.label;
    const rows = [];
    let serial = 0;
    function refresh() {
      rows.forEach((row,i) => { row.legend.textContent = `Row ${i + 1}`; });
      add.disabled = rows.length >= schemaOf().maxRows;
    }
    add.onclick = () => {
      if (rows.length >= schemaOf().maxRows) return;
      const section = document.createElement("fieldset");
      const legend = document.createElement("legend");
      section.append(legend);
      const cells = new Map();
      const next = serial++;
      for (const col of f.cols) {
        const {row,input} = makeInput(col, `ics-${f.key}-${next}-${col.key}`, true);
        cells.set(col.key,input);
        section.append(row);
      }
      const remove = document.createElement("button");
      remove.type = "button";
      remove.textContent = "Remove row";
      const entry = {legend,cells};
      remove.onclick = () => {
        const i = rows.indexOf(entry);
        if (i >= 0) rows.splice(i,1);
        section.remove();
        dirty = true;
        refresh();
      };
      section.append(remove);
      rows.push(entry);
      container.append(section);
      dirty = true;
      refresh();
      for (const cell of cells.values()) if (cell.tagName === "TEXTAREA") resize(cell);
    };
    panel.append(caption, container, add);
    return {panel, values: () => rows.map(({cells}) => fieldValues(cells)).filter(row => Object.keys(row).length)};
  }

  function fieldValues(controls) {
    const values = Object.create(null);
    for (const [key, control] of controls) {
      const value = typeof control.values === "function" ? control.values() : control.value;
      if (value.length) values[key] = value;
    }
    return values;
  }

  function begin(kind, original = null, formId = 1) {
    const { forms } = schemaOf();
    form = forms.find(f => f.id === (original?.form ?? formId));
    if (!form || (kind === "reply" && !form.hasReply)) throw new Error("That form workflow is unavailable.");
    reset();
    parent = original;
    mode = kind;
    $("form-title").textContent = mode === "reply" ? "Reply to " + form.code.replace("ICS ", "ICS-") : "Fill a form · " + form.code;
    $("form-hint").textContent = mode === "reply" ?
      "Your reply is saved separately. The opened original is unchanged." :
      "Edit the fields, then preview. Nothing is transmitted.";
    $("form-original").hidden = !original;
    $("form-original").textContent = original ? "Original: " + (original.fields.subject || form.code) : "";
    $("form-selector").hidden = mode === "reply";
    picker.replaceChildren(...forms.map(d => new Option(d.code + " · " + d.title, String(d.id))));
    picker.value = String(form.id);
    for (const f of form.fields.filter(row => row.writable && row.reply === (mode === "reply"))) {
      if (f.type === "table") {
        const {panel,values}=makeTable(f);
        inputs.set(f.key,{values});
        fields.append(panel);
      } else {
        const {row,input}=makeInput(f,"ics-" + f.key);
        inputs.set(f.key,input);
        fields.append(row);
      }
    }
    show("edit");
  }
  picker.onchange = () => {
    if (dirty && !window.confirm("Discard the unsaved form fields and switch forms?")) {
      picker.value = String(form.id);
      return;
    }
    try { begin("original",null,Number(picker.value)); } catch(error) { report(error); }
  };
  function opened() {
    const current = api.current();
    $("open-form-fields").disabled = !current?.transferComplete || !api.supported();
    $("fill-form").disabled = !api.supported();
  }
  function readCurrent() {
    const current = api.current();
    const original = current && api.read(current.bytes, current.transferComplete);
    if (!original) throw new Error("Open a complete typed form supported by the bundled registry.");
    reset();
    parent = original;
    form = schemaOf().forms.find(d => d.id === original.form);
    if (!form) throw new Error("This form schema is unavailable.");
    $("form-title").textContent = form.code + " · Received fields";
    $("form-selector").hidden = true;
    $("form-hint").textContent = "All decoded fields. Save and reopen do not rewrite the received file.";
    $("form-original").hidden = true;
    list(original.fields, form.fields);
    show("read");
  }

  $("fill-form").onclick = () => { try { begin("original"); } catch(error) { report(error); } };
  $("open-form-fields").onclick = () => { try { readCurrent(); } catch(error) { report(error); } };
  $("form-close").onclick = () => {
    if (expandedRow) { exitExpand(); return; }
    if (dirty && !window.confirm("Discard the unsaved form fields?")) return;
    dialog.close();
  };
  $("form-collapse").onclick = exitExpand;
  dialog.addEventListener("cancel", event => {
    if (expandedRow) { event.preventDefault(); exitExpand(); return; }
    if (dirty && !window.confirm("Discard the unsaved form fields?")) event.preventDefault();
  });
  $("form-draft-reply").onclick = () => { try { begin("reply", parent); } catch(error) { report(error); } };
  $("form-inputs").onsubmit = (e) => {
    e.preventDefault();
    $("form-issue").textContent = "";
    const values = fieldValues(inputs);
    try {
      if (mode === "reply" && !parent?.reply4) throw new Error("Complete original required to save a linked reply.");
      staged = api.make({ form: form.id, fields: values, ...(mode === "reply" ? { parent: parent.reply4 } : {}) });
      const admitted = api.read(staged, true);
      if (!admitted) throw new Error("Could not reopen the generated form. Nothing was saved.");
      list(admitted.fields, form.fields);
      $("form-feedback").textContent = `${staged.length} B .sbrd file. Nothing transmitted.`;
      show("preview");
    } catch (error) { report(error); }
  };
  $("form-back").onclick = () => {
    staged = null;
    $("form-feedback").textContent = "";
    show("edit");
  };
  $("form-save").onclick = () => {
    if (!staged) return;
    const stem = form.code.toLowerCase().replace(/[^a-z0-9]+/g,"");
    const name = stem + (mode === "reply" ? "-reply.sbrd" : ".sbrd");
    api.download(name, new Blob([staged], {type:"application/vnd.scribe"}));
    dirty = false;
  };
  window.addEventListener("resize", () => fields.querySelectorAll("textarea").forEach(resize));
  return { opened };
}
