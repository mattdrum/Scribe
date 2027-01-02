import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../", import.meta.url));
const read = (path) => readFileSync(new URL("../../" + path, import.meta.url));

test("both shipping codec adapters preserve the receipt corpus and reopen every edit, including the 75-byte symbol", () => {
  for (const script of ["roundtrip", "engine-proof"]) {
    execFileSync(process.execPath, ["docs/editor/audit-scripts/" + script + ".mjs"], { cwd: root });
  }
});

test("a signed engine command requests a confirmation and keeps the verified original on either answer", async ({
  page,
}) => {
  const signed = JSON.parse(read("spec/vectors/vectors.json")).find((v) => v.name === "signed").hex;
  await page.route("**/audit-admission.wasm", (route) =>
    route.fulfill({ contentType: "application/wasm", body: read("app/web/scribe_core.wasm") }),
  );
  await page.goto("/");
  const original = await page.evaluate(async (hex) => {
    const { DocumentSession, transform } = await import("/document-session.mjs");
    const core = await (await import("/core.js")).loadCore();
    const { instance } = await WebAssembly.instantiateStreaming(fetch("/audit-admission.wasm"));
    const app = instance.exports;
    const bytes = Uint8Array.from(hex.match(/../g), (byte) => parseInt(byte, 16));
    const codec = {
      decode: (raw) => JSON.parse(core.decode_json(raw)),
      encode: (doc) => core.encode(JSON.stringify(doc)),
      patch: (raw,doc)=>core.edit_frame(raw,JSON.stringify(doc)),
      account: (raw) => JSON.parse(core.inspect(raw)),
      complete(raw) {
        const p = app.scribe_in(raw.length);
        new Uint8Array(app.memory.buffer).set(raw, p);
        const out = app.scribe_refs(raw.length, 1);
        const size = new DataView(app.memory.buffer).getUint32(out, true);
        return !!JSON.parse(new TextDecoder().decode(new Uint8Array(app.memory.buffer, out + 4, size))).id4;
      },
    };
    const session = new DocumentSession(codec, bytes);
    session.select("c" + session.model.chunks.findIndex((c) => c.type === "D") + ".o0");
    const snapshot = () => ({
      saved: Array.from(session.encode()),
      original: Array.from(session.original()),
      signed: session.model.chunks.some((c) => c.ops?.some((o) => o[0] === "SIG")),
      verified: JSON.parse(core.receiver(session.original(), 0)).verified,
    });
    window.proof = {
      snapshot,
      move: () => session.command((t) => transform(t, ["TRANSLATE", 11, 7])),
      undo: () => session.undo(),
    };
    return snapshot();
  }, signed);
  expect(original.signed).toBe(true);
  expect(original.verified).toBe(false);
  for (const accepted of [false, true]) {
    const [dialog, applied] = await Promise.all([
      page.waitForEvent("dialog").then(async (modal) => {
        const message = modal.message();
        if (accepted) await modal.accept();
        else await modal.dismiss();
        return message;
      }),
      page.evaluate(() => window.proof.move()),
    ]);
    expect(dialog).toMatch(/invalidates.*signature.*original.*unsigned/i);
    expect(applied).toBe(accepted);
    const snapshot = await page.evaluate(() => window.proof.snapshot());
    if (!accepted) expect(snapshot).toEqual(original);
    else {
      expect(snapshot.original).toEqual(original.saved);
      expect(snapshot.saved).not.toEqual(original.saved);
      expect(snapshot.signed).toBe(false);
      expect(snapshot.verified).toBe(false);
    }
  }
  expect(await page.evaluate(() => window.proof.undo())).toBe(true);
  expect(await page.evaluate(() => window.proof.snapshot())).toEqual(original);
});

test("editing a grammar-2 template recalculates its checksum and rebinds the forms that used it", () => {
  execFileSync(process.execPath, [
    "--input-type=module",
    "-e",
    "import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';" +
      "import { DocumentSession } from './app/web/document-session.mjs';" +
      "import { codecs } from './docs/editor/audit-scripts/codecs.mjs';" +
      "const c = codecs.Pages, load = (n) => c.decode(readFileSync('scribe/samples/' + n));" +
      "const t = load('qsl_template.sbrd'), f = load('qsl_fields.sbrd');" +
      "for (const chunks of [t.chunks, [...f.chunks, ...t.chunks]]) {" +
      "  const s = new DocumentSession(c, c.encode({ ...f, chunks }));" +
      "  const draft = structuredClone(s.model);" +
      "  draft.chunks.find((x) => x.type === 'T').ops.push(['RECT', [0, 0], 10, 10]);" +
      "  s.update(draft, { confirmEdit: () => true });" +
      "  const [nt] = s.model.chunks.filter((x) => x.type === 'T');" +
      "  assert.notEqual(nt.tcrc, t.chunks[0].tcrc);" +
      "  for (const x of s.model.chunks) if (x.type === 'F') assert.equal(x.tcrc, nt.tcrc);" +
      "}",
  ], { cwd: root });
});

test("pageSize reads the grammar-2 canvas", () => {
  execFileSync(process.execPath, [
    "--input-type=module",
    "-e",
    "import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';" +
      "import { pageSize } from './app/web/editor-model.mjs';" +
      "import { codecs } from './docs/editor/audit-scripts/codecs.mjs';" +
      "const q = codecs.Pages.decode(readFileSync('scribe/samples/qsl.sbrd'));" +
      "assert.deepEqual(pageSize(q), { w: q.canvas.w, h: q.canvas.h });" +
      "assert.notDeepEqual(pageSize(q), { w: 800, h: 500 });" +
      "assert.deepEqual(pageSize({ chunks: [{ type: 'H', w: 320, h: 240 }] }), { w: 320, h: 240 });",
  ], { cwd: root });
});

test("editing a CRC-free grammar-2 template recalculates its checksum", () => {
  execFileSync(process.execPath, [
    "--input-type=module",
    "-e",
    "import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';" +
      "import { DocumentSession } from './app/web/document-session.mjs';" +
      "import { codecs } from './docs/editor/audit-scripts/codecs.mjs';" +
      "const c = codecs.Pages;" +
      "const t = c.decode(readFileSync('scribe/samples/qsl_template.sbrd'));" +
      "const s = new DocumentSession(c, c.encode({ ...t, nocrc: true }));" +
      "assert.equal(s.model.nocrc, true);" +
      "const draft = structuredClone(s.model);" +
      "draft.chunks.find((x) => x.type === 'T').ops.push(['RECT', [0, 0], 10, 10]);" +
      "s.update(draft, { confirmEdit: () => true });" +
      "assert.notEqual(s.model.chunks[0].tcrc, t.chunks[0].tcrc);",
  ], { cwd: root });
});

test("the grammar-2 canvas palette defines document colours", () => {
  execFileSync(process.execPath, [
    "--input-type=module",
    "-e",
    "import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';" +
      "import { resolvePaint } from './web/document-colors.js';" +
      "import { codecs } from './docs/editor/audit-scripts/codecs.mjs';" +
      "const q = codecs.Pages.decode(readFileSync('samples/gallery/qsl_card/qsl_card.sbrd'));" +
      "assert.ok(q.canvas.ops.length > 0);" +
      "assert.equal(resolvePaint(q, 17).hex, '#0b1d51');",
  ], { cwd: root });
});

test("adding a canvas colour to a grammar-2 card passes readback", () => {
  execFileSync(process.execPath, [
    "--input-type=module",
    "-e",
    "import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';" +
      "import { DocumentSession } from './app/web/document-session.mjs';" +
      "import { codecs } from './docs/editor/audit-scripts/codecs.mjs';" +
      "const c = codecs.App;" +
      "const s = new DocumentSession(c, readFileSync('samples/gallery/qsl_card/qsl_card.sbrd'));" +
      "const draft = structuredClone(s.model);" +
      "draft.canvas.ops.push(['COLOR', 60, 1, 2, 3]);" +
      "s.update(draft, { confirmEdit: () => true });" +
      "assert.deepEqual(s.model.canvas.ops.at(-1), ['COLOR', 60, 1, 2, 3]);",
  ], { cwd: root });
});

test("a grammar-2 receipt with skipped unknown ops is not editable", () => {
  execFileSync(process.execPath, [
    "--input-type=module",
    "-e",
    "import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';" +
      "import { codecs } from './docs/editor/audit-scripts/codecs.mjs';" +
      "const c = codecs.App;" +
      "const q = c.decode(readFileSync('samples/gallery/qsl_card/qsl_card.sbrd'));" +
      "const b = Buffer.from(c.encode({ ...q, nocrc: true, canvas: { ...q.canvas, npal: 0, ops: [] }, chunks: [{ type: 'D', pass: 0, ops: [['RECT', [0, 0], 10, 10]] }] }));" +
      "const m = Buffer.concat([b.subarray(0, b.length - 6), Buffer.from([b[b.length - 6] + 3]), b.subarray(b.length - 5), Buffer.from('b0017b', 'hex')]);" +
      "assert.match(JSON.stringify(c.decode(m).warnings), /Skipped 1 unknown/);" +
      "assert.equal(c.complete(b), true);" +
      "assert.equal(c.complete(m), false);",
  ], { cwd: root });
});

test("editing a grammar-2 starter card keeps a reply reference placed before the starter reference", async ({ page }) => {
  await page.goto("/");
  const card = await page.evaluate(async (source) => {
    const api = await (await import("/core.js")).loadCore();
    const doc = JSON.parse(api.decode_json(api.starter_card(JSON.stringify({ template: 2, by_ref: true, slots: { call: "W1AW", their_call: "K2XYZ" } }))));
    const h = doc.chunks.find(c => c.type === "H") ?? { w: doc.canvas.w, h: doc.canvas.h, bg: doc.canvas.bg, ops: doc.canvas.ops };
    const rest = doc.chunks.filter(c => c.type !== "H");
    Object.assign(doc, { grammar: 2, chunks: rest, canvas: { w: h.w, h: h.h, bg: h.bg, npal: 0, ops: h.ops } });
    doc.caps |= 32 | 16384;
    doc.chunks.unshift({ type: "p", data: { $hex: "0001020304" } });
    return [...api.encode(JSON.stringify(doc))];
  });
  await page.locator("#file").setInputFiles({ name: "contact.sbrd", mimeType: "application/octet-stream", buffer: Buffer.from(card) });
  const call = page.getByLabel("Your callsign", { exact: true });
  await expect(call).toBeVisible();
  await call.fill("W1NEW");
  await call.press("Tab");
  const next = page.waitForEvent("download");
  await page.locator("#save").click();
  const saved = [...readFileSync(await (await next).path())];
  const refs = await page.evaluate(async (bytes) => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.decode_json(Uint8Array.from(bytes))).chunks.filter((c) => c.type === "p").map((c) => c.data.$hex);
  }, saved);
  expect(refs).toEqual(["0001020304"]);
});

test("an unrelated edit refreshes a grammar-2 template stored with unfused opcodes", () => {
  execFileSync(process.execPath, [
    "--input-type=module",
    "-e",
    "import assert from 'node:assert/strict';" +
      "import { DocumentSession } from './app/web/document-session.mjs';" +
      "import { codecs } from './docs/editor/audit-scripts/codecs.mjs';" +
      "const c = codecs.App;" +
      "const s = new DocumentSession(c, Uint8Array.from(Buffer.from('89534352420d0a1a120354bd0301800580040020100b1d5120115b2a8622120000800a8008020011ff122113ffffff602114ffffff002315e807dc01dc01020014ff152016ffd23f2017ff6b35221800b401009003020017ff1820193ec1d3211affffff30211b00000080211cffffffc0211dffffffa01013110034000080058004101636e807dc01dc011000111a120640e707fc0247283b283c4a20500050005000500050005000500050005000500050005000500050005000500050021117120340cf0a2447282428234a2050005000500050005000500050005000500050005000500050005000500050005002101b1102120559830caf0193041510001117120659802810ae0512121c1701186419011a1c60a7048d030a4e3053494d12181a196007070a4e3053494d1205170018141a026000602b3d139575d3d22f3541c8745f4fdff76e77fc9ec966101d11021203180c639b04dc01010602226496013c50463210544f20524144494f084441544506555443064d487a084d4f44450652535401030507090b12051709181a1a17609c04f00125617164a086d23de92fe1c6ec5f8c037645f812021700180919021a1e60d8043c215c438e3362848b74d3c4d3abb9c89580', 'hex')));" +
      "const draft = structuredClone(s.model);" +
      "draft.chunks.push({ type: 'D', pass: 0, ops: [['RECT', [0, 0], 10, 10]] });" +
      "s.update(draft, { confirmEdit: () => true });" +
      "assert.equal(s.model.chunks.length, 2);",
  ], { cwd: root });
});

test("editing a grammar-2 starter card keeps its custom canvas palette", async ({ page }) => {
  await page.goto("/");
  const card = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const doc = JSON.parse(api.decode_json(api.starter_card(JSON.stringify({ template: 2, by_ref: true, slots: { call: "W1AW", their_call: "K2XYZ" } }))));
    const h = doc.chunks.find(c => c.type === "H") ?? { w: doc.canvas.w, h: doc.canvas.h, bg: doc.canvas.bg, ops: doc.canvas.ops };
    const rest = doc.chunks.filter(c => c.type !== "H");
    const palette = [["COLOR", 60, 1, 2, 3]];
    Object.assign(doc, { grammar: 2, canvas: { w: h.w, h: h.h, bg: h.bg, npal: 0, ops: palette },
      chunks: [...rest, { type: "D", pass: 0, ops: [["FILL", 61], ["RECT", [10, 10], 20, 20]] }] });
    return [...api.encode(JSON.stringify(doc))];
  });
  await page.locator("#file").setInputFiles({ name: "contact.sbrd", mimeType: "application/octet-stream", buffer: Buffer.from(card) });
  const call = page.getByLabel("Your callsign", { exact: true });
  await expect(call).toBeVisible();
  await call.fill("W1NEW");
  await call.press("Tab");
  const next = page.waitForEvent("download");
  await page.locator("#save").click();
  const saved = [...readFileSync(await (await next).path())];
  const kept = await page.evaluate(async (bytes) => {
    const api = await (await import("/core.js")).loadCore();
    const doc = JSON.parse(api.decode_json(Uint8Array.from(bytes)));
    const ops = [...(doc.canvas?.ops || []), ...doc.chunks.filter((c) => c.type === "H").flatMap((c) => c.ops)];
    return ops.some((op) => JSON.stringify(op) === JSON.stringify(["COLOR", 60, 1, 2, 3]));
  }, saved);
  expect(kept).toBe(true);
});

test("sending a grammar-2 card stamps the station callsign as the message header From", () => {
  execFileSync(process.execPath, [
    "--input-type=module",
    "-e",
    "import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';" +
      "import { setHeaderFrom } from './web/dist/reply-builder.mjs';" +
      "import { codecs } from './docs/editor/audit-scripts/codecs.mjs';" +
      "const c = codecs.Pages;" +
      "const api = { decode_json: (b) => JSON.stringify(c.decode(b)), encode: (d) => c.encode(JSON.parse(d)), inspect: (b) => JSON.stringify(c.account(b)), edit_frame: () => { throw Error('alpha edit_frame used'); } };" +
      "const card = readFileSync('samples/gallery/qsl_card/qsl_card.sbrd');" +
      "const out = c.decode(setHeaderFrom(api, card, 'k2xyz'));" +
      "assert.equal(out.msg.from, 'K2XYZ');" +
      "assert.equal(out.msg.subject, c.decode(card).msg.subject);" +
      "assert.ok(!JSON.stringify(out.chunks).includes('[3,'));" +
      "const signed = readFileSync('samples/gallery/signed_message/signed_message.sbrd');" +
      "assert.deepEqual(Buffer.from(setHeaderFrom(api, signed, 'K2XYZ')), signed);",
  ], { cwd: root });
});

test("stamping a grammar-2 card keeps an unfused template and its bound form verbatim", () => {
  execFileSync(process.execPath, [
    "--input-type=module",
    "-e",
    "import assert from 'node:assert/strict';" +
      "import { setHeaderFrom } from './web/dist/reply-builder.mjs';" +
      "import { codecs } from './docs/editor/audit-scripts/codecs.mjs';" +
      "const c = codecs.App;" +
      "const api = { decode_json: (b) => JSON.stringify(c.decode(b)), encode: (d) => c.encode(JSON.parse(d)), inspect: (b) => JSON.stringify(c.account(b)) };" +
      "const card = Buffer.from('89534352420d0a1a020354bd0301800580040020100b1d5120115b2a8622120000800a8008020011ff122113ffffff602114ffffff002315e807dc01dc01020014ff152016ffd23f2017ff6b35221800b401009003020017ff1820193ec1d3211affffff30211b00000080211cffffffc0211dffffffa01013110034000080058004101636e807dc01dc011000111a120640e707fc0247283b283c4a20500050005000500050005000500050005000500050005000500050005000500050021117120340cf0a2447282428234a2050005000500050005000500050005000500050005000500050005000500050005002101b1102120559830caf0193041510001117120659802810ae0512121c1701186419011a1c60a7048d030a4e3053494d12181a196007070a4e3053494d1205170018141a026000602b3d139575d3d22f3541c8745f4fdff76e77fc9ec966101d11021203180c639b04dc01010602226496013c50463210544f20524144494f084441544506555443064d487a084d4f44450652535401030507090b12051709181a1a17609c04f00125617164a086d23de92fe1c6ec5f8c037645f812021700180919021a1e60d8043c215c438e3362848b74d3c4d3abb9c89580790c462401b679060a4b32515250112c24a6b21278521a072920860929085b700853535456043539817c', 'hex');" +
      "const out = Buffer.from(setHeaderFrom(api, card, 'K2XYZ'));" +
      "assert.equal(c.decode(out).msg.from, 'K2XYZ');" +
      "assert.deepEqual(out.subarray(c.account(out).header_bytes), card.subarray(c.account(card).header_bytes));" +
      "assert.deepEqual(c.decode(out).chunks.map((x) => x.tcrc), [46713, 46713]);",
  ], { cwd: root });
});

test("a canvas-free trimmed starter card opens in Fill", async ({ page }) => {
  await page.goto("/");
  const card = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const doc = JSON.parse(api.decode_json(api.starter_card(JSON.stringify({ template: 2, by_ref: true, slots: { call: "W1AW" } }))));
    delete doc.canvas;
    Object.assign(doc, { grammar: 2, chunks: doc.chunks.filter(c => c.type !== "H"), msg: { from: "W1AW", to: [{ call: "K2XYZ" }] } });
    return [...api.encode(JSON.stringify(doc))];
  });
  await page.locator("#file").setInputFiles({ name: "trimmed.sbrd", mimeType: "application/octet-stream", buffer: Buffer.from(card) });
  await expect(page.getByLabel("Your callsign", { exact: true })).toHaveValue("W1AW");
});

test("editing a grammar-2 starter card keeps its message header", async ({ page }) => {
  await page.goto("/");
  const card = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const doc = JSON.parse(api.decode_json(api.starter_card(JSON.stringify({ template: 2, by_ref: true, slots: { call: "W1AW", their_call: "K2XYZ" } }))));
    const h = doc.chunks.find(c => c.type === "H") ?? { w: doc.canvas.w, h: doc.canvas.h, bg: doc.canvas.bg, ops: doc.canvas.ops };
    const rest = doc.chunks.filter(c => c.type !== "H");
    Object.assign(doc, { grammar: 2, canvas: { w: h.w, h: h.h, bg: h.bg, npal: 0, ops: h.ops }, chunks: rest,
      msg: { from: "W1AW", to: [{ call: "K2XYZ" }], subject: "QSL" } });
    return [...api.encode(JSON.stringify(doc))];
  });
  await page.locator("#file").setInputFiles({ name: "contact.sbrd", mimeType: "application/octet-stream", buffer: Buffer.from(card) });
  const call = page.getByLabel("Your callsign", { exact: true });
  await expect(call).toBeVisible();
  await call.fill("W1NEW");
  await call.press("Tab");
  const next = page.waitForEvent("download");
  await page.locator("#save").click();
  const saved = [...readFileSync(await (await next).path())];
  const msg = await page.evaluate(async (bytes) => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.decode_json(Uint8Array.from(bytes))).msg ?? null;
  }, saved);
  expect(msg).toEqual({ from: "W1AW", to: [{ call: "K2XYZ" }], subject: "QSL" });
});
