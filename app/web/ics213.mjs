const $ = (id) => document.getElementById(id);
const originalKeys = new Set(["incident_name", "to", "from", "subject", "date", "time", "message", "approved_name", "approved_position"]);
const replyKeys = new Set(["reply", "replied_name", "replied_position", "replied_datetime"]);
const required = new Set(["to", "from", "subject", "date", "time", "message", "reply", "replied_name"]);
const signatures = new Set(["approved_signature", "replied_signature"]);

export function bindIcs213(api) {
  const dialog = $("form-editor");
  const fields = $("form-fields");
  const readback = $("form-readback");
  let schema, parent, staged, mode, expandedRow, restoreScroll = 0, dirty = false;
  const bytesForField = new TextEncoder();

  function schemaOf() {
    schema ||= api.schema();
    if (!schema?.fields?.length) throw new Error("Typed form editor unavailable. Reload to get the matching viewer core.");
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
      value.textContent = values[key];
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
  function begin(kind, original = null) {
    const { fields: labels, maxFieldBytes } = schemaOf();
    reset();
    parent = original;
    mode = kind;
    $("form-title").textContent = mode === "reply" ? "Reply to ICS-213" : "Fill a form · ICS-213";
    $("form-hint").textContent = mode === "reply" ?
      "Your reply is saved separately. The opened original is unchanged." :
      "Edit the fields, then preview. Nothing is transmitted.";
    $("form-original").hidden = !original;
    $("form-original").textContent = original ? "Original: " + (original.fields.subject || "ICS-213 message") : "";
    const keys = kind === "reply" ? replyKeys : originalKeys;
    for (const f of labels.filter(row => keys.has(row.key))) {
      const label = document.createElement("label");
      label.htmlFor = "ics-" + f.key;
      label.textContent = f.label + (required.has(f.key) || f.label.includes("Optional") ? "" : " (optional)");
      const input = document.createElement(f.long ? "textarea" : "input");
      input.id = label.htmlFor;
      input.name = f.key;
      input.required = required.has(f.key);
      if (f.long) {
        input.rows = 4;
        input.addEventListener("input", () => resize(input));
      } else {
        input.type = f.type === "date" ? "date" : f.type === "time" ? "time" :
          f.type === "datetime" ? "datetime-local" : "text";
      }
      if (input.type === "date" || input.type === "datetime-local") {
        input.min = input.type === "date" ? "2020-01-01" : "2020-01-01T00:00";
      }
      if (f.type === "time" || f.type === "datetime") label.textContent += " · UTC";
      if (!f.long && f.type === "text") input.maxLength = maxFieldBytes;
      input.addEventListener("input", () => {
        dirty = true;
        const tooLong = bytesForField.encode(input.value).length > maxFieldBytes;
        input.setCustomValidity(tooLong ? `This field exceeds the ${maxFieldBytes}-byte editor limit.` : "");
      });
      const row = document.createElement("div");
      row.className = "ics-field";
      row.append(label, input);
      if (f.long) {
        const expand = document.createElement("button");
        expand.type = "button";
        expand.textContent = f.key === "reply" ? "Expand reply" : "Expand message";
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
      fields.append(row);
    }
    show("edit");
  }
  function opened() {
    const current = api.current();
    $("open-form-fields").disabled = !current?.transferComplete || !api.supported();
    $("fill-form").disabled = !api.supported();
  }
  function readCurrent() {
    const current = api.current();
    const original = current && api.read(current.bytes, current.transferComplete);
    if (!original) throw new Error("Open a complete typed ICS-213 file to read fields or draft a linked reply.");
    reset();
    parent = original;
    $("form-title").textContent = "ICS-213 · Received fields";
    $("form-hint").textContent = "All decoded fields. Save and reopen do not rewrite the received file.";
    $("form-original").hidden = true;
    list(original.fields, schemaOf().fields);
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
    const values = Object.fromEntries([...new FormData(e.currentTarget)].filter(([, v]) => v !== ""));
    try {
      if (mode === "reply" && !parent?.reply4) throw new Error("Complete original required to save a linked reply.");
      staged = api.make({ fields: values, ...(mode === "reply" ? { parent: parent.reply4 } : {}) });
      const admitted = api.read(staged, true);
      if (!admitted) throw new Error("Could not reopen the generated form. Nothing was saved.");
      list(admitted.fields, schemaOf().fields);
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
    const name = mode === "reply" ? "ics213-reply.sbrd" : "ics213.sbrd";
    api.download(name, new Blob([staged], {type:"application/vnd.scribe"}));
    dirty = false;
  };
  window.addEventListener("resize", () => fields.querySelectorAll("textarea").forEach(resize));
  return { opened };
}
