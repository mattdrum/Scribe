import {
  exportCustomForm,
  readCustomForm,
  formRecordCodec,
  formRevision,
  revisionNotice,
} from "./form-record.mjs";
import {MAX_FIELDS} from "./custom-form-model.mjs";
import {receivedFormUrl} from "./response-store.mjs";

const same = (left, right) => JSON.stringify(left) === JSON.stringify(right);
const present = (value) =>
  Array.isArray(value) ? value.length > 0 : value != null && value !== "";
export function formRecordStatus(host, doc) {
  const newer = [
    ...new Set((doc?.chunks ?? []).map(formRevision).filter((v) => v > 1 && v !== 3)),
  ];
  host.hidden = newer.length === 0;
  host.textContent = newer.map(revisionNotice).join(" · ");
}
const elem = (tag, label) =>
  Object.assign(
    document.createElement(tag),
    label ? { textContent: label } : {},
  );
function action(name, click) {
  const b = elem("button", name);
  b.type = "button";
  b.onclick = click;
  return b;
}

function filledFields(form) {
  const list = elem("dl");
  list.className = "filled-fields";
  for (const {label, value} of form.fields) {
    const answer = Array.isArray(value) ? (value.length ? value.join("\n") : "None selected") :
      typeof value === "boolean" ? (value ? "Yes" : "No") : value;
    list.append(elem("dt", label), elem("dd", answer));
  }
  return list;
}

export function bindReceivedForms(host, {info, openForms, writeFile}) {
  let previous = [];
  return doc => {
    const records = (doc?.chunks ?? []).filter(chunk => formRevision(chunk) === 3);
    if (records.length === previous.length && records.every((c, i) => c.data.$hex === previous[i])) return;
    previous = records.map(c => c.data.$hex);
    host.replaceChildren();
    for (const chunk of records) {
      const form = readCustomForm(chunk, info);
      if (!form) continue;
      const section = elem("section");
      section.append(elem("h3", form.title || "Filled form"), filledFields(form));
      const status = elem("span");
      status.setAttribute("role", "status");
      function addAction(label, run) {
        const button = action(label, async () => {
          button.disabled = true;
          try { await run(); }
          catch (error) { status.textContent = error.message; }
          finally { button.disabled = false; }
        });
        section.append(button);
      }
      if (form.fields.length <= MAX_FIELDS) {
        section.append(elem("p", "Designer locks the text on this filled card. Reopen the form to change answers."));
        addAction("Reopen in Custom forms", () => openForms(receivedFormUrl(form)));
      }
      for (const format of ["csv", "json"]) {
        addAction("Export " + format.toUpperCase(), () => writeFile("form." + format,
          new TextEncoder().encode(exportCustomForm(form, format)),
          format === "csv" ? "text/csv;charset=utf-8" : "application/json"));
      }
      section.append(status);
      host.append(section);
    }
    host.hidden = !host.childElementCount;
  };
}

// Both shells call this from their data-entry control. The caller commits the
// resulting x chunk as one signed-aware, undoable document transaction.
// `intro(doc, close)` may return a node shown under the heading, for example to
// point a templated QSL card at its own field form.
export function bindFormEntry(host, { model, info, commit, onClose, intro }) {
  const codec = formRecordCodec(info);
  let dictionary;
  let records = [];
  const dialog = elem("dialog");
  dialog.setAttribute("aria-label", "Form data entry");
  dialog.className = "form-paper form-entry";
  if (onClose) dialog.addEventListener("close", onClose);
  document.body.append(dialog);
  function open({ index: selected, field, modal = true } = {}) {
    try {
      dictionary ??= codec.dictionary();
      const doc = model();
      if (!doc) throw Error("Open a document first.");
      records = doc.chunks.flatMap((c, i) =>
        c.type === "x" && c.ext_id === 68 ? [i] : [],
      );
      const header = elem("header");
      const pickerLabel = elem("label", "Form record");
      header.append(elem("h2", "Form data entry"));
      const lead = intro?.(doc, () => dialog.close());
      if (lead) header.append(lead);
      header.append(pickerLabel);
      const picker = elem("select");
      picker.setAttribute("aria-label", "Form record");
      records.forEach((i, j) =>
        picker.add(new Option("Received record " + (j + 1), String(i))),
      );
      dictionary.forms.forEach((f) =>
        picker.add(
          new Option("New " + f.code + " · " + f.title, "new-" + f.id),
        ),
      );
      if (selected !== undefined) picker.value = String(selected);
      const body = elem("div"),
        message = elem("p");
      message.setAttribute("role", "status");
      const close = action("Close", () => dialog.close());
      const footer = elem("footer");
      const actions = elem("div");
      actions.className = "form-entry-actions";
      body.className = "form-entry-fields";
      pickerLabel.append(picker);
      footer.append(message, actions);
      dialog.replaceChildren(header, body, footer);
      function render() {
        body.replaceChildren();
        body.scrollTop = 0;
        actions.replaceChildren(close);
        message.textContent = "";
        const isNew = picker.value.startsWith("new-");
        const index = isNew ? null : Number(picker.value);
        const chunk = doc.chunks[index];
        const record = isNew
          ? codec.create(Number(picker.value.slice(4)))
          : codec.read(chunk);
        if (record.readOnly) {
          if (record.custom) body.append(elem("h3", record.custom.title || "Filled form"), filledFields(record.custom));
          else body.append(elem("p", record.message));
          return;
        }
        const { meta, schema } = record;
        body.append(elem("h3", schema.code + " · " + schema.title));
        const originals = new Map((meta?.fields ?? []).map(r => [r.id, r.value]));
        const answers = new Map(originals);
        const changes = new Set();
        const apply = action("Apply form data", async () => {
          if (apply.disabled) return;
          apply.disabled = true;
          try {
            if (index !== null && model()?.chunks[index]?.data?.$hex !== chunk.data.$hex)
              throw Error("The open form changed. Reopen data entry to continue.");
            if (await commit(index, codec.write(record, answers))) dialog.close();
            else message.textContent = "The form has not been applied.";
          } catch (err) {
            message.textContent = err.message;
          } finally {
            apply.disabled = changes.size === 0;
          }
        });
        apply.className = "form-apply";
        apply.disabled = true;
        apply.dataset.reason = isNew ? "Enter an answer to apply the form" : "Change an answer to apply the form";
        actions.prepend(apply);
        function writeAnswer(id, value) {
          const original = originals.get(id);
          if (same(original, value) || (!present(original) && !present(value))) {
            answers.set(id, original);
            changes.delete(id);
          } else {
            answers.set(id, value);
            changes.add(id);
          }
          apply.disabled = changes.size === 0;
        }
        function input(field, value, write) {
          const label = elem("label", field.label + " ");
          const multiline = field.type === "text" && ["message", "reply"].includes(field.key);
          const box = elem(multiline ? "textarea" : "input");
          if (multiline) {
            box.rows = 2;
            box.placeholder = field.key === "reply" ? "Enter a reply" : "Enter a message";
            label.className = "form-entry-wide";
          } else {
            box.type = "text";
          }
          box.value = value ?? "";
          box.maxLength = 100000;
          box.oninput = () => write(box.value.trim() ? box.value : null);
          if (field.type.startsWith("enum:")) {
            const list = elem("datalist");
            list.id = "form-choices-" + field.type.slice(5);
            if (!dialog.querySelector("#" + list.id)) {
              for (const word of dictionary.enums[field.type.slice(5)] ?? [])
                list.append(new Option(word));
              label.append(list);
            }
            box.setAttribute("list", list.id);
          }
          label.append(box);
          return label;
        }
        let target;
        for (const f of schema.fields) {
          if (f.type !== "table") {
            const label = input(f, answers.get(f.id), (v) => writeAnswer(f.id, v));
            body.append(label);
            if (index === selected && f.key === field) target = label.querySelector("input, textarea");
            continue;
          }
          const group = elem("fieldset");
          group.append(elem("legend", f.label));
          const rows = structuredClone(answers.get(f.id) ?? []);
          const receivedRows = new Set(rows);
          function writeRows() {
            // Preserve received blank rows. New rows are drafts until a cell has data.
            writeAnswer(f.id, rows.filter(row => receivedRows.has(row) || row.some(present)));
          }
          const entries = elem("div");
          let page = 0;
          const pageSize = 10;
          const paintRows = () => {
            entries.replaceChildren();
            page = Math.min(
              page,
              Math.max(0, Math.ceil(rows.length / pageSize) - 1),
            );
            if (rows.length > pageSize) {
              const prev = action("Previous rows", () => {
                page--;
                paintRows();
              });
              const next = action("Next rows", () => {
                page++;
                paintRows();
              });
              prev.disabled = page === 0;
              next.disabled = (page + 1) * pageSize >= rows.length;
              entries.append(
                prev,
                elem(
                  "span",
                  " Rows " +
                    (page * pageSize + 1) +
                    "–" +
                    Math.min(rows.length, (page + 1) * pageSize) +
                    " ",
                ),
                next,
              );
            }
            rows
              .slice(page * pageSize, (page + 1) * pageSize)
              .forEach((row, offset) => {
                const n = page * pageSize + offset;
                const wrap = elem("fieldset");
                wrap.append(elem("legend", "Row " + (n + 1)));
                f.cols.forEach((c, i) =>
                  wrap.append(
                    input(c, row[i], (v) => {
                      row[i] = v || null;
                      writeRows();
                    }),
                  ),
                );
                wrap.append(
                  action("Remove row", () => {
                    rows.splice(n, 1);
                    writeRows();
                    paintRows();
                  }),
                );
                entries.append(wrap);
              });
          };
          paintRows();
          group.append(
            entries,
            action("Add row", () => {
              rows.push(f.cols.map(() => null));
              page = Math.floor((rows.length - 1) / pageSize);
              writeRows();
              paintRows();
            }),
          );
          body.append(group);
        }
        return target;
      }
      picker.onchange = render;
      const target = render();
      if (!dialog.open) {
        if (modal) dialog.showModal();
        else dialog.show();
      }
      return target;
    } catch (e) {
      dialog.replaceChildren(
        elem("p", e.message),
        action("Close", () => dialog.close()),
      );
      dialog.showModal();
    }
  }
  host.onclick = () => open();
  return open;
}
