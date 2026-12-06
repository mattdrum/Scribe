import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../../", import.meta.url));
const read = (path) => readFileSync(new URL("../../" + path, import.meta.url));

test("both candidate hosts preserve the receipt corpus and reopen every edit, including the 75-byte symbol", () => {
  for (const script of ["roundtrip", "engine-proof"]) {
    execFileSync(process.execPath, ["docs/editor/audit-scripts/" + script + ".mjs"], { cwd: root });
  }
});

test("a signed candidate edit opens a confirmation and keeps the verified original on either answer", async ({
  page,
}) => {
  const signed = JSON.parse(read("spec/vectors/vectors.json")).find((v) => v.name === "signed").hex;
  // Serve the audit candidate only within this test's page.
  const source = read("docs/editor/audit-scripts/document-session.mjs")
    .toString()
    .replace("../../../web/model.js", "/model.js")
    .replace("../../../app/web/receive-input.mjs", "/receive-input.mjs");
  await page.route("**/audit-session.mjs", (route) =>
    route.fulfill({ contentType: "text/javascript", body: source }),
  );
  await page.route("**/audit-admission.wasm", (route) =>
    route.fulfill({ contentType: "application/wasm", body: read("app/web/scribe_core.wasm") }),
  );
  await page.goto("/");
  const original = await page.evaluate(async (hex) => {
    const { DocumentSession, transform } = await import("/audit-session.mjs");
    const core = await (await import("/core.js")).loadCore();
    const { instance } = await WebAssembly.instantiateStreaming(fetch("/audit-admission.wasm"));
    const app = instance.exports;
    const bytes = Uint8Array.from(hex.match(/../g), (byte) => parseInt(byte, 16));
    const codec = {
      decode: (raw) => JSON.parse(core.decode_json(raw)),
      encode: (doc) => core.encode(JSON.stringify(doc)),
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
  expect(original.verified).toBe(true);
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
      expect(snapshot.verified).toBe(true);
    }
  }
  expect(await page.evaluate(() => window.proof.undo())).toBe(true);
  expect(await page.evaluate(() => window.proof.snapshot())).toEqual(original);
});
