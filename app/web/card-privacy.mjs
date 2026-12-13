// VCARD's wire keys include the value type bit.
const NOTE = 17, CALL = 19, GRID = 20;

function packedGrid(text) {
  if (!/^[A-R]{2}\d{2}(?:[A-X]{2})?$/i.test(text ?? "")) return;
  let value = 0;
  for (const [i, char] of [...text.toUpperCase()].entries()) {
    const digit = i === 2 || i === 3;
    value = value * (digit ? 10 : i < 2 ? 18 : 24) + char.charCodeAt(0) - (digit ? 48 : 65);
  }
  return value * 8 + text.length;
}

// The session supplies a private working copy with inline META already split out.
export function cleanAirContent(doc, call) {
  if (doc.grammar === 2 && call) (doc.msg ??= {}).from = call;
  if (doc.msg) {
    // There is no Subject input in 6a. Every carried Subject lacks local provenance.
    delete doc.msg.subject;
    if (doc.msg.unknown) {
      doc.msg.unknown = doc.msg.unknown.filter(entry => entry.tag !== 48);
      if (!doc.msg.unknown.length) delete doc.msg.unknown;
    }
    if (!Object.keys(doc.msg).length) delete doc.msg;
  }
  const from = doc.msg?.from?.trim().toUpperCase();
  const grid = packedGrid(doc.msg?.loc?.grid);
  function clean(ops) {
    return ops.filter(op => {
      if (op[0] === "VCARD") {
        op[1] = op[1].filter(([key, value]) =>
          key !== NOTE && !(key === CALL && from && value.trim().toUpperCase() === from) &&
          !(key === GRID && value === grid));
        return op[1].length > 0;
      }
      if (["SYMDEF", "PATTERN", "REPEAT"].includes(op[0])) op[op.length - 1] = clean(op.at(-1));
      return true;
    });
  }
  if (doc.canvas?.ops) doc.canvas.ops = clean(doc.canvas.ops);
  doc.chunks = doc.chunks.filter(chunk => {
    if (!chunk.ops?.length) return true;
    chunk.ops = clean(chunk.ops);
    return chunk.type !== "r" || chunk.ops.length > 0;
  });
}
