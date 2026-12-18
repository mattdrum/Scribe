import { DocumentSession } from "./document-session.mjs";
import { subjectDrawn } from "./message-header.mjs";

export function editorSession(core, bytes, meta, initialDoc) {
  return new DocumentSession({
    decode(b) {
      // DocumentSession decodes the original once in its constructor. All
      // subsequent edits and restores must decode their own bytes.
      if (initialDoc === undefined) return JSON.parse(core.decode_json(b));
      const doc = initialDoc;
      initialDoc = undefined;
      return doc;
    },
    encode: doc => core.encode(JSON.stringify(doc)),
    subjectDrawn: (doc, subject) => subjectDrawn(core, doc, subject),
    encodeForAir: doc => core.encode_for_air(JSON.stringify(doc)),
    readStarter(hex) {
      try { return JSON.parse(core.starter_read(hex)); } catch { return null; }
    },
    cardOf: spec => core.starter_card(JSON.stringify(spec)),
    unbindStation: core.unbind_station,
    formInfo: raw => JSON.parse(core.form_info(raw)),
    account: b => JSON.parse(core.inspect(b)),
    patch: (raw, c) => core.edit_frame(raw, JSON.stringify(c)),
    complete: b => core.edit_admitted(b),
  }, bytes, meta);
}

// Use the same design conversion for sharing and for opening a foreign bundle.
// A bundle must never fall back to the original, potentially station-bound card.
export function bundleDesign(core, bytes) {
  const session = editorSession(core, bytes);
  session.startDesign(session.model, { scrub: true, confirmEdit: () => true });
  return session.designBytes();
}
