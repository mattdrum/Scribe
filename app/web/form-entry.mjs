import {
  formRecordCodec,
  formRevision,
  revisionNotice,
} from "./form-record.mjs";
const same = (left, right) => JSON.stringify(left) === JSON.stringify(right);
const present = (value) =>
  Array.isArray(value) ? value.length > 0 : value != null && value !== "";
export function formRecordStatus(host, doc) {
  const newer = [
    ...new Set((doc?.chunks ?? []).map(formRevision).filter((v) => v > 1)),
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

// Both shells call this from their data-entry control. The caller commits the
// resulting x chunk as one signed-aware, undoable document transaction.
export function bindFormEntry(host, { model, info, commit, onClose }) {
  const codec = formRecordCodec(info);
  let dictionary;
  let records = [];
  const dialog = elem("dialog");
  dialog.setAttribute("aria-label", "Form data entry");
  dialog.style.cssText =
    "max-width:min(42rem,94vw);max-height:85vh;overflow:auto;color:inherit;background:var(--bg-2,var(--paper,Canvas))";
  if (onClose) dialog.addEventListener("close", onClose);
  document.body.append(dialog);
  host.onclick = () => {
    try {
      dictionary ??= codec.dictionary();
      const doc = model();
      if (!doc) throw Error("Open a document first.");
      records = doc.chunks.flatMap((c, i) =>
        c.type === "x" && c.ext_id === 68 ? [i] : [],
      );
      dialog.replaceChildren(elem("h2", "Form data entry"));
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
      const body = elem("div"),
        message = elem("p");
      message.setAttribute("role", "status");
      const close = action("Close", () => dialog.close());
      dialog.append(picker, body, message, close);
      function render() {
        body.replaceChildren();
        message.textContent = "";
        const isNew = picker.value.startsWith("new-");
        const index = isNew ? null : Number(picker.value);
        const chunk = doc.chunks[index];
        const record = isNew
          ? codec.create(Number(picker.value.slice(4)))
          : codec.read(chunk);
        if (record.readOnly) {
          body.append(elem("p", record.message));
          return;
        }
        const { meta, schema } = record;
        body.append(elem("h3", schema.code + " · " + schema.title));
        const answers = new Map(
          (meta?.fields ?? []).map((r) => [r.id, structuredClone(r.value)]),
        );
        function input(field, value, write) {
          const label = elem("label", field.label + " ");
          label.style.display = "block";
          const box = elem("input");
          box.type = "text";
          box.value = value ?? "";
          box.maxLength = 100000;
          box.oninput = () => write(box.value);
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
        for (const f of schema.fields) {
          if (f.type !== "table") {
            body.append(
              input(f, answers.get(f.id), (v) => answers.set(f.id, v)),
            );
            continue;
          }
          const group = elem("fieldset");
          group.append(elem("legend", f.label));
          let rows = answers.get(f.id) ?? [];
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
                      answers.set(f.id, rows);
                    }),
                  ),
                );
                wrap.append(
                  action("Remove row", () => {
                    rows.splice(n, 1);
                    answers.set(f.id, rows);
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
              answers.set(f.id, rows);
              paintRows();
            }),
          );
          body.append(group);
        }
        body.append(
          action("Apply form data", async () => {
            try {
              if (
                !isNew &&
                meta.fields.every((r) => same(r.value, answers.get(r.id))) &&
                schema.fields.every(
                  (f) =>
                    !present(answers.get(f.id)) ||
                    meta.fields.some((r) => r.id === f.id),
                )
              ) {
                dialog.close();
                return;
              }
              if (
                index !== null &&
                model()?.chunks[index]?.data?.$hex !== chunk.data.$hex
              )
                throw Error(
                  "The open form changed. Reopen data entry to continue.",
                );
              if (await commit(index, codec.write(record, answers)))
                dialog.close();
              else message.textContent = "The form has not been applied.";
            } catch (err) {
              message.textContent = err.message;
            }
          }),
        );
      }
      picker.onchange = render;
      render();
      dialog.showModal();
    } catch (e) {
      dialog.replaceChildren(
        elem("p", e.message),
        action("Close", () => dialog.close()),
      );
      dialog.showModal();
    }
  };
}
