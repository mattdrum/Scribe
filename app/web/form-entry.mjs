// Dictionary-4 data entry. The receiver identifies each revision-1 field's
// original extent. Editing one answer copies all other fields verbatim.
import { checkInputSize, checkUtf8Size } from "./receive-input.mjs";

const textEncoder = new TextEncoder();
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const present = (value) =>
  Array.isArray(value) ? value.length > 0 : value != null && value !== "";

function uint(n) {
  let v = BigInt(n);
  if (v < 0n || v > 0xffffffffffffffffn)
    throw Error("Form value is out of range.");
  const bytes = [];
  do {
    const low = Number(v & 127n);
    v >>= 7n;
    bytes.push(low + (v ? 128 : 0));
  } while (v);
  return Uint8Array.from(bytes);
}
function join(parts) {
  const size = parts.reduce((s, p) => s + p.length, 0);
  checkInputSize(size);
  const bytes = new Uint8Array(size);
  let pos = 0;
  for (const p of parts) {
    bytes.set(p, pos);
    pos += p.length;
  }
  return bytes;
}
function valueBytes(type, text, enums) {
  // Exact typed values use the dictionary representation. Revision 1 also
  // defines a literal escape for every scalar, including dates and places.
  if (type === "int" && /^(0|[1-9]\d{0,17})$/.test(text))
    return uint(BigInt(text) << 1n);
  if (type.startsWith("enum:")) {
    const i = enums[type.slice(5)]?.indexOf(text) ?? -1;
    if (i >= 0) return uint(i * 2);
  }
  checkUtf8Size(text);
  const utf8 = textEncoder.encode(text);
  return join([type === "text" ? [0] : [1, 0], uint(utf8.length * 2), utf8]);
}
function fieldBytes(field, answer, enums) {
  const parts = [uint(field.id)];
  if (field.type !== "table")
    return join([...parts, valueBytes(field.type, answer, enums)]);
  parts.push(uint(answer.length));
  for (const row of answer) {
    let mask = 0n;
    const cells = [];
    field.cols.forEach((col, i) => {
      if (!present(row[i])) return;
      mask |= 1n << BigInt(i);
      cells.push(valueBytes(col.type, row[i], enums));
    });
    parts.push(uint(mask), ...cells);
  }
  return join(parts);
}
export function recordBytes(schema, enums, answers, original, info) {
  const fields = new Map(schema.fields.map((f) => [f.id, f]));
  const rows = [];
  const existing = new Set();
  for (const row of info?.fields ?? []) {
    if (existing.has(row.id))
      throw Error(
        "This form has repeated field IDs. Save the received original.",
      );
    existing.add(row.id);
    const answer = answers.get(row.id);
    if (same(answer, row.value)) rows.push(original.subarray(row.from, row.to));
    else if (present(answer))
      rows.push(fieldBytes(fields.get(row.id), answer, enums));
  }
  for (const field of schema.fields) {
    if (!existing.has(field.id) && present(answers.get(field.id)))
      rows.push(fieldBytes(field, answers.get(field.id), enums));
  }
  const prefix = info
    ? original.subarray(0, info.countAt)
    : join([[1, 0], uint(schema.id)]);
  return join([
    prefix,
    uint(rows.length),
    ...rows,
    info ? original.subarray(info.end) : [],
  ]);
}
function fromHex(data) {
  if (typeof data !== "string" || data.length % 2)
    throw Error("Invalid form data.");
  checkInputSize(data.length / 2);
  return Uint8Array.from(data.match(/../g) ?? [], (v) => parseInt(v, 16));
}
const hex = (bytes) =>
  Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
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
export function bindFormEntry(host, { model, info, commit }) {
  let dictionary;
  let records = [];
  const dialog = elem("dialog");
  dialog.setAttribute("aria-label", "Form data entry");
  dialog.style.cssText =
    "max-width:min(42rem,94vw);max-height:85vh;overflow:auto;color:inherit;background:var(--paper,Canvas)";
  document.body.append(dialog);
  host.onclick = () => {
    try {
      dictionary ??= info(new Uint8Array());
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
        const original = isNew ? null : fromHex(chunk.data.$hex);
        const meta = isNew ? null : info(original);
        const schema = isNew
          ? dictionary.forms.find((f) => f.id === Number(picker.value.slice(4)))
          : dictionary.forms.find((f) => f.code === meta?.code);
        if (!schema) {
          body.append(
            elem(
              "p",
              "The receiver cannot interpret this record. Its original bytes are retained.",
            ),
          );
          return;
        }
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
          const paintRows = () => {
            entries.replaceChildren();
            rows.forEach((row, n) => {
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
              answers.set(f.id, rows);
              paintRows();
            }),
          );
          body.append(group);
        }
        body.append(
          action("Apply form data", () => {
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
              const wire = recordBytes(
                schema,
                dictionary.enums,
                answers,
                original,
                meta,
              );
              const check = info(wire);
              if (check?.code !== schema.code)
                throw Error("The receiver could not reopen the form.");
              const verified = new Map(
                check.fields.map((r) => [r.id, r.value]),
              );
              for (const [id, v] of answers)
                if (present(v) && !same(verified.get(id), v))
                  throw Error("The receiver could not reopen a field.");
              if (
                commit(index, {
                  type: "x",
                  ext_id: 68,
                  ops: [],
                  cmode: 0,
                  data: { $hex: hex(wire) },
                })
              )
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
