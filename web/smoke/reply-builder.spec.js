import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

const forms = JSON.parse(readFileSync(new URL("../../conformance/app-completeness/typed-form.json", import.meta.url)));

test("sets header From on send and addresses starter, fallback and ICS 213 replies", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async formHex => {
    const api = await import("/pkg/scribe_preview.js");
    const core = await api.default();
    const { setHeaderFrom, buildReply } = await import("/reply-builder.mjs");
    const profile = { call: "K2XYZ", name: "Sam", grid: "FN31pr" };
    const decode = bytes => JSON.parse(api.decode_json(bytes));
    const meta = doc => doc.chunks.filter(c => c.type === "r")
      .flatMap(c => c.ops.filter(op => op[0] === "META").flatMap(op => op[1]));
    const fromHex = hex => Uint8Array.from(hex.match(/../g), b => parseInt(b, 16));
    const sameBytes = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);

    // Independently read the carried REF and its target from the encoded reply.
    function refs(bytes) {
      const input = core.scribe_in(bytes.length);
      new Uint8Array(core.memory.buffer).set(bytes, input);
      const ptr = core.scribe_refs(bytes.length, 1);
      const length = new DataView(core.memory.buffer).getUint32(ptr, true);
      return JSON.parse(new TextDecoder().decode(new Uint8Array(core.memory.buffer, ptr + 4, length)));
    }
    function reply(parent, options) {
      const info = JSON.parse(api.reply_info(parent, "W1AW"));
      const { bytes } = buildReply(api, parent, info, profile, options);
      const doc = decode(bytes);
      const ref = doc.chunks.find(c => c.type === "p");
      const starter = doc.chunks.find(c => c.type === "x" && c.ext_id === 67);
      return {
        doc, meta: meta(doc), starter: starter && JSON.parse(api.starter_read(starter.data.$hex)),
        ref: ref.data.$hex, expectedRef: info.reply_ref, target: refs(bytes).entries[0].target, parentId: refs(parent).id4,
      };
    }
    const parent = api.starter_card(JSON.stringify({
      template: 2, by_ref: true, slots: {
        call: "W1AW", name: "Alex", grid: "FN31pr", their_call: "K2XYZ", rst_s: "59", rst_r: "57",
        date: "2026-06-13", utc: "1430", mode: "SSB", band: "20 m", qth: "Example Ridge",
      },
    }));
    const stamped = setHeaderFrom(api, parent, "  w1aw ");
    const alpha = api.encode(JSON.stringify({ version: 1, form: "file", chunks: [] }));
    const stamp = {
      rows: meta(decode(stamped)), from: decode(stamped).msg.from,
      alphaUnchanged: sameBytes(alpha, setHeaderFrom(api, alpha, profile.call)),
      idempotent: sameBytes(stamped, setHeaderFrom(api, stamped, "W1AW")),
      empty: sameBytes(parent, setHeaderFrom(api, parent, "  ")),
    };
    const icsParent = fromHex(formHex);
    function fields(doc) {
      const form = doc.chunks.find(c => c.type === "x" && c.ext_id === 68);
      const { code, fields } = JSON.parse(api.form_info(fromHex(form.data.$hex)));
      return { code, answers: Object.fromEntries(fields.map(f => [f.id, f.value])) };
    }
    const ics = reply(icsParent);
    return {
      stamp, qsl: reply(stamped), fallback: reply(api.encode(api.blank(320, 240))), ics,
      measured: reply(parent, { report: "55" }).starter.slots,
      originalForm: fields(decode(icsParent)), replyForm: fields(ics.doc),
      secondSubject: fields(reply(api.encode(JSON.stringify(ics.doc))).doc).answers[4],
    };
  }, forms.find(f => f.name === "field-report").file_hex);

  expect(result.stamp).toEqual({
    rows: [], from: "W1AW", alphaUnchanged: true, idempotent: true, empty: true,
  });
  for (const reply of [result.qsl, result.fallback, result.ics]) {
    expect(reply.doc.reject).toBeNull();
    expect(reply.doc.undecodable).toEqual([]);
    expect(reply.ref).toBe(reply.expectedRef);
    expect(reply.target).toBe(reply.parentId);
    expect(reply.meta).toEqual([]);
    expect(reply.doc.msg).toEqual({ from: "K2XYZ", to: [{ call: "W1AW" }] });
  }
  expect(result.qsl.starter.template).toBe(2);
  expect(result.qsl.starter.slots).toEqual({
    call: "K2XYZ", their_call: "W1AW", name: "Sam", grid: "FN31pr", their_name: "Alex", their_grid: "FN31pr",
    rst_r: "59", date: "2026-06-13", utc: "1430", mode: "SSB", band: "20 m", qth: "Example Ridge",
  });
  expect(result.measured).toEqual({ ...result.qsl.starter.slots, rst_s: "55" });
  expect(result.fallback.starter.template).toBe(1);
  expect(result.fallback.starter.slots).toEqual({ call: "K2XYZ", their_call: "W1AW", name: "Sam", grid: "FN31pr" });
  const originalMessage = Object.fromEntries(Object.entries(result.originalForm.answers).filter(([id]) => +id <= 10));
  expect(result.replyForm).toEqual({ code: "ICS 213", answers: {
    ...originalMessage, 2: originalMessage[3], 3: "Sam", 4: "Re: " + originalMessage[4], 12: "Sam",
  } });
  expect(result.secondSubject).toBe(result.replyForm.answers[4]);
});

test("reply and ack address only the parent sender and reference its exact receipt", async ({ page }) => {
  const signed = readFileSync(new URL("../../samples/gallery/signed_message/signed_message.sbrd", import.meta.url));
  await page.goto("/");
  const results = await page.evaluate(async signedBytes => {
    const api = await import("/pkg/scribe_preview.js");
    await api.default();
    const { buildReply, setHeaderFrom } = await import("/reply-builder.mjs");
    const decode = bytes => JSON.parse(api.decode_json(bytes));
    // The drawn callsign and original recipients are deliberately different from the sender.
    const card = decode(api.starter_card(JSON.stringify({ template: 2, slots: { call: "K2XYZ" } })));
    const profile = { call: "K2XYZ" };
    function examine(parent, transport, relation) {
      const info = JSON.parse(api.reply_info(parent, transport));
      const { bytes } = buildReply(api, parent, info, profile, { relation });
      const doc = decode(bytes);
      const ref = doc.chunks.find(c => c.type === "p").data.$hex;
      const starter = doc.chunks.find(c => c.ext_id === 67);
      return { msg: doc.msg, slots: JSON.parse(api.starter_read(starter.data.$hex)).slots,
        ref, parentId: JSON.parse(api.reply_info(parent)).id };
    }
    const addressed = [
      [{ call: "K2XYZ" }], [{ call: "K2XYZ" }, { call: "W1AW" }], [{ cq: null }], [{ group: "NET" }],
    ].map(to => examine(api.encode(JSON.stringify({ ...card, msg: { from: "W1AW", to } })), "K2XYZ", "reply"));
    const noFrom = api.encode(JSON.stringify(card));
    const signed = Uint8Array.from(signedBytes);
    return { addressed, transported: examine(noFrom, "W1AW", "reply"),
      unknown: examine(noFrom, undefined, "reply"), signed: examine(signed, "W1AW", "ack"),
      signedExact: [...setHeaderFrom(api, signed, profile.call)] };
  }, [...signed]);
  expect(results.signedExact).toEqual([...signed]);
  for (const result of [...results.addressed, results.transported, results.signed]) {
    expect(result.msg).toEqual({ from: "K2XYZ", to: [{ call: "W1AW" }] });
    expect(result.slots).toMatchObject({ call: "K2XYZ", their_call: "W1AW" });
    // REF has a four-byte target followed by the four-byte W1AW origin.
    expect(result.ref).toBe((result === results.signed ? "84" : "04") + result.parentId + "0457314157");
  }
  expect(results.unknown.msg).toEqual({ from: "K2XYZ" });
  expect(results.unknown.slots.their_call).toBeUndefined();
  expect(results.unknown.ref).toBe("00" + results.unknown.parentId);
});

test("uses a valid family default, then a starred design, and keeps forms by default", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async formHex => {
    const api = await import("/pkg/scribe_preview.js");
    await api.default();
    const { defaultReplyTemplate, replyKind, buildReply } = await import("/reply-builder.mjs");
    const card = api.starter_card(JSON.stringify({ template: 2, by_ref: true, slots: { call: "W1AW", their_call: "K2XYZ" } }));
    const form = Uint8Array.from(formHex.match(/../g), b => parseInt(b, 16));
    const choose = (parent, defaults, starred) => defaultReplyTemplate(api, parent, { defaults, starred });
    const qsl = choose(form, { ics213: "qsl" });
    const { bytes } = buildReply(api, form, { reply_ref: "0001020304" }, { call: "K2XYZ" }, { template: qsl });
    return {
      kinds: [replyKind(api, card), replyKind(api, form), replyKind(api, bytes)],
      preferred: choose(card, { classic: "3" }, ["classic"]),
      starred: choose(card, { classic: "5" }, ["classic"]),
      keepCard: choose(card, { minimal: "2" }, ["minimal"]) === undefined,
      keepForm: choose(form, {}, ["classic"]) === undefined, qsl,
    };
  }, forms.find(f => f.name === "field-report").file_hex);
  expect(result).toEqual({
    kinds: ["card", "form", "card"], preferred: 3, starred: 1, keepCard: true, keepForm: true, qsl: 1,
  });
});

test("a full drawing uses a station reply design, then a starred family, then Classic", async ({ page }) => {
  await page.goto("/");
  const choices = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const { buildReply, defaultReplyTemplate, replyTemplates } = await import("/reply-builder.mjs");
    const parent = api.starter_card(JSON.stringify({ template: 6, slots: { call: "W1AW" }, by_ref: false }));
    const info = JSON.parse(api.reply_info(parent, "W1AW"));
    const allowed = replyTemplates(api, parent);
    function choose(defaults, starred) {
      const id = defaultReplyTemplate(api, parent, { defaults, starred });
      const profile = { call: "K2XYZ", grid: "FN31pr", replies: defaults };
      const { bytes } = buildReply(api, parent, info, profile, { starred });
      const ref = JSON.parse(api.decode_json(bytes)).chunks.find(c => c.ext_id === 67);
      const spec = JSON.parse(api.starter_read(ref.data.$hex));
      return [id, allowed.includes(id), spec.template, spec.slots.their_call];
    }
    return [choose({ classic: "4" }, ["pota"]), choose({ classic: "999" }, ["pota"]), choose({}, [])];
  });
  expect(choices).toEqual([[4, true, 4, "W1AW"], [9, true, 9, "W1AW"], [1, true, 1, "W1AW"]]);
});

test("keeps activation and venue fields when changing reply designs", async ({ page }) => {
  await page.goto("/");
  const locations = await page.evaluate(async () => {
    const api = await import("/pkg/scribe_preview.js");
    await api.default();
    const { buildReply } = await import("/reply-builder.mjs");
    return [[9, 10, { park_ref: "EX-0001", venue: "Example Hall" }], [12, 13, { summit_ref: "EX/AA-001" }]]
      .map(([template, next, slots]) => {
        const parent = api.starter_card(JSON.stringify({ template, slots, by_ref: true }));
        const { bytes } = buildReply(api, parent, { reply_ref: "0001020304" }, {}, { template: next });
        const ref = JSON.parse(api.decode_json(bytes)).chunks.find(c => c.ext_id === 67);
        return JSON.parse(api.starter_read(ref.data.$hex)).slots;
      });
  });
  expect(locations).toEqual([{ park_ref: "EX-0001", venue: "Example Hall" }, { summit_ref: "EX/AA-001" }]);
});

test("keeps AUTHOR out of existing META and answers non-QSL designs with a QSL", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async () => {
    const api = await import("/pkg/scribe_preview.js");
    await api.default();
    const { setHeaderFrom, buildReply } = await import("/reply-builder.mjs");
    const decode = bytes => JSON.parse(api.decode_json(bytes));
    const doc = JSON.parse(api.blank(320, 240));
    doc.caps |= 32;
    doc.chunks.push({ type: "r", ops: [["META", [[1, "Field notes"]]]] });
    const stamped = decode(setHeaderFrom(api, api.encode(JSON.stringify(doc)), "K2XYZ"));
    const metas = stamped.chunks.filter(c => c.type === "r").flatMap(c => c.ops.filter(op => op[0] === "META"));
    const { templates } = JSON.parse(api.starter_palette());
    const plain = templates.find(t => t.slots.includes("call") && !t.slots.includes("their_call"));
    const parent = api.starter_card(JSON.stringify({ template: plain.id, slots: { call: "W1AW" }, by_ref: true }));
    const { bytes } = buildReply(api, parent, JSON.parse(api.reply_info(parent, "W1AW")), { call: "K2XYZ", name: "Sam", grid: "FN31pr" });
    const x = decode(bytes).chunks.find(c => c.type === "x" && c.ext_id === 67);
    const reply = JSON.parse(api.starter_read(x.data.$hex));
    return { metas, plain: plain.id, reply };
  });
  expect(result.metas).toHaveLength(1);
  expect(result.metas[0][1]).toEqual([[1, "Field notes"]]);
  expect(result.reply.template).not.toBe(result.plain);
  expect(result.reply.slots).toMatchObject({ call: "K2XYZ", their_call: "W1AW" });
});

test("answers blank and explicit CQ cards with an addressed station design", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const { buildReply, defaultReplyTemplate } = await import("/reply-builder.mjs");
    return ["", "CQ", "cQ"].map(their_call => {
      const parent = api.starter_card(JSON.stringify({ template: 3, by_ref: true, slots: { call: "W1AW", their_call } }));
      const info = JSON.parse(api.reply_info(parent, "W1AW"));
      return [[{}, []], [{}, ["pota"]], [{ minimal: "6" }, ["pota"]]].map(([defaults, starred]) => {
        const id = defaultReplyTemplate(api, parent, { defaults, starred });
        const { bytes } = buildReply(api, parent, info, { call: "K2XYZ", replies: defaults }, { starred });
        const card = JSON.parse(api.decode_json(bytes)).chunks.find(c => c.ext_id === 67);
        const spec = JSON.parse(api.starter_read(card.data.$hex));
        return [id, spec.template, spec.slots.their_call];
      });
    });
  });
  for (const choices of result) {
    expect(choices).toEqual([[1, 1, "W1AW"], [9, 9, "W1AW"], [6, 6, "W1AW"]]);
  }
});

test("replies to a Radiogram with a fresh Radiogram linked to the parent", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const { formRecordCodec } = await import("/form-record.mjs");
    const { buildReply, defaultReplyTemplate, replyKind } = await import("/reply-builder.mjs");
    const codec = formRecordCodec(raw => JSON.parse(api.form_info(raw)));
    const radiogram = codec.create(9);
    const fieldIds = new Map(radiogram.schema.fields.map(f => [f.key, f.id]));
    function reply(station, name) {
      const parent = JSON.parse(api.blank(640, 800));
      const fields = {
        number: "12", precedence: "ROUTINE", station, place: "Example Ridge", date: "DEC 13",
        to: "K2XYZ", address: "1 Example Way", city: "Example City", phone: "555-0100", email: "k2xyz@example.invalid",
        text: "EXERCISE MESSAGE", signature: "Alex",
        check: "3", received_from: "K2XYZ", received_at: "1500", sent_to: "K2XYZ", sent_at: "1505",
      };
      parent.chunks.push(codec.write(radiogram, new Map(Object.entries(fields).map(([key, value]) => [fieldIds.get(key), value]))));
      const parentBytes = api.encode(JSON.stringify(parent));
      const info = JSON.parse(api.reply_info(parentBytes, "W1AW"));
      const template = defaultReplyTemplate(api, parentBytes, { defaults: { ics213: "qsl" } });
      const { bytes } = buildReply(api, parentBytes, info, { call: "K2XYZ", name }, { template });
      const { chunks } = JSON.parse(api.decode_json(bytes));
      const form = codec.read(chunks.find(c => c.ext_id === 68));
      const keys = new Map(form.schema.fields.map(f => [f.id, f.key]));
      return {
        kinds: [replyKind(api, parentBytes), replyKind(api, bytes)],
        code: form.schema.code,
        linked: chunks.find(c => c.type === "p")?.data.$hex === info.reply_ref && Boolean(info.reply_ref),
        answers: Object.fromEntries(form.meta.fields.map(f => [keys.get(f.id), f.value])),
      };
    }
    return [reply("W1AW", "Sam"), reply("", "")];
  });
  const retained = { precedence: "ROUTINE", place: "Example Ridge", date: "DEC 13", station: "K2XYZ" };
  expect(result).toEqual([
    { kinds: ["form", "form"], code: "RADIOGRAM", linked: true, answers: { ...retained, to: "W1AW", signature: "Sam" } },
    { kinds: ["form", "form"], code: "RADIOGRAM", linked: true, answers: { ...retained, to: "W1AW", signature: "K2XYZ" } },
  ]);
});
