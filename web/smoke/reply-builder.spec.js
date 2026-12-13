import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

const forms = JSON.parse(readFileSync(new URL("../../conformance/app-completeness/typed-form.json", import.meta.url)));

test("stamps outgoing bytes and builds starter, fallback and ICS 213 replies", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async formHex => {
    const api = await import("/pkg/scribe_preview.js");
    const core = await api.default();
    const { stampAuthor, buildReply } = await import("/reply-builder.mjs");
    const profile = { call: "K2XYZ", name: "Sam", grid: "FN31" };
    const decode = bytes => JSON.parse(api.decode_json(bytes));
    const meta = doc => doc.chunks.filter(c => c.type === "r")
      .flatMap(c => c.ops.filter(op => op[0] === "META").flatMap(op => op[1]));
    const fromHex = hex => Uint8Array.from(hex.match(/../g), b => parseInt(b, 16));
    const sameBytes = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);

    // The preview's inspect() is the frame table. Its core REF inspector
    // supplies the parent's actual reply4 without depending on reply_info().
    function refs(bytes) {
      const input = core.scribe_in(bytes.length);
      new Uint8Array(core.memory.buffer).set(bytes, input);
      const ptr = core.scribe_refs(bytes.length, 1);
      const length = new DataView(core.memory.buffer).getUint32(ptr, true);
      return JSON.parse(new TextDecoder().decode(new Uint8Array(core.memory.buffer, ptr + 4, length)));
    }
    function reply(parent) {
      const { reply4, id4 } = refs(parent);
      const { bytes } = buildReply(api, parent, { sender: "W1AW", reply_ref: reply4 }, profile);
      const doc = decode(bytes);
      const ref = doc.chunks.find(c => c.type === "p");
      const starter = doc.chunks.find(c => c.type === "x" && c.ext_id === 67);
      return {
        doc, meta: meta(doc), starter: starter && JSON.parse(api.starter_read(starter.data.$hex)),
        ref: ref.data.$hex, expectedRef: reply4, target: refs(bytes).entries[0].target, parentId: id4,
      };
    }
    const parent = api.starter_card(JSON.stringify({
      template: 2, by_ref: true, slots: {
        call: "W1AW", name: "Alex", grid: "FN42", their_call: "K2XYZ", rst_s: "59", rst_r: "57",
        date: "2026-06-13", utc: "1430", mode: "SSB", band: "20 m",
      },
    }));
    const stamped = stampAuthor(api, parent, "  w1aw ");
    const oldDoc = decode(parent);
    oldDoc.chunks.push({ type: "r", ops: [["META", [[1, "Field card"], [3, "W1AW"]]]] });
    const replaced = stampAuthor(api, api.encode(JSON.stringify(oldDoc)), profile.call);
    const stamp = {
      rows: meta(decode(stamped)), replaced: meta(decode(replaced)),
      unchangedPrefix: sameBytes(parent, stamped.subarray(0, parent.length)),
      idempotent: sameBytes(stamped, stampAuthor(api, stamped, "W1AW")),
      empty: sameBytes(parent, stampAuthor(api, parent, "  ")),
    };
    const icsParent = fromHex(formHex);
    function fields(doc) {
      const form = doc.chunks.find(c => c.type === "x" && c.ext_id === 68);
      const { code, fields } = JSON.parse(api.form_info(fromHex(form.data.$hex)));
      return { code, answers: Object.fromEntries(fields.map(f => [f.id, f.value])) };
    }
    const ics = reply(icsParent);
    return {
      stamp, qsl: reply(parent), fallback: reply(api.encode(api.blank(320, 240))), ics,
      originalForm: fields(decode(icsParent)), replyForm: fields(ics.doc),
    };
  }, forms.find(f => f.name === "field-report").file_hex);

  expect(result.stamp).toEqual({
    rows: [[3, "W1AW"]], replaced: [[1, "Field card"], [3, "K2XYZ"]],
    unchangedPrefix: true, idempotent: true, empty: true,
  });
  for (const reply of [result.qsl, result.fallback, result.ics]) {
    expect(reply.doc.reject).toBeNull();
    expect(reply.doc.undecodable).toEqual([]);
    expect(reply.ref).toBe(reply.expectedRef);
    expect(reply.target).toBe(reply.parentId);
    expect(reply.meta).toEqual([[3, "K2XYZ"]]);
  }
  expect(result.qsl.starter.template).toBe(2);
  expect(result.qsl.starter.slots).toEqual({
    call: "K2XYZ", their_call: "W1AW", name: "Sam", grid: "FN31", their_name: "Alex", their_grid: "FN42",
    rst_s: "57", rst_r: "59", date: "2026-06-13", utc: "1430", mode: "SSB", band: "20 m",
  });
  expect(result.fallback.starter.template).toBe(1);
  expect(result.fallback.starter.slots).toEqual({ call: "K2XYZ", their_call: "W1AW", name: "Sam", grid: "FN31" });
  const originalMessage = Object.fromEntries(Object.entries(result.originalForm.answers).filter(([id]) => +id <= 10));
  expect(result.replyForm).toEqual({ code: "ICS 213", answers: { ...originalMessage, 12: "Sam" } });
});

test("adds AUTHOR to an existing META and answers non-QSL designs with an addressed QSL", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async () => {
    const api = await import("/pkg/scribe_preview.js");
    await api.default();
    const { stampAuthor, buildReply } = await import("/reply-builder.mjs");
    const decode = bytes => JSON.parse(api.decode_json(bytes));
    const doc = JSON.parse(api.blank(320, 240));
    doc.caps |= 32;
    doc.chunks.push({ type: "r", ops: [["META", [[1, "Field notes"]]]] });
    const stamped = decode(stampAuthor(api, api.encode(JSON.stringify(doc)), "k2xyz"));
    const metas = stamped.chunks.filter(c => c.type === "r").flatMap(c => c.ops.filter(op => op[0] === "META"));
    const { templates } = JSON.parse(api.starter_palette());
    const plain = templates.find(t => t.slots.includes("call") && !t.slots.includes("their_call"));
    const parent = api.starter_card(JSON.stringify({ template: plain.id, slots: { call: "W1AW" }, by_ref: true }));
    const { bytes } = buildReply(api, parent, { sender: null, reply_ref: "0001020304" }, { call: "K2XYZ", name: "Sam", grid: "FN31" });
    const x = decode(bytes).chunks.find(c => c.type === "x" && c.ext_id === 67);
    const reply = JSON.parse(api.starter_read(x.data.$hex));
    return { metas, plain: plain.id, reply };
  });
  expect(result.metas).toHaveLength(1);
  expect(result.metas[0][1]).toEqual([[1, "Field notes"], [3, "K2XYZ"]]);
  expect(result.reply.template).not.toBe(result.plain);
  expect(result.reply.slots).toMatchObject({ call: "K2XYZ", their_call: "W1AW" });
});
