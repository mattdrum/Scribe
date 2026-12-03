// All paints are existing SCRIBE palette entries. A drawing can reuse identical definitions.
const paintOps = new Set([
  "COLOR",
  "COLORA",
  "LINGRAD",
  "RADGRAD",
  "HATCH",
  "PATTERN",
]);
function palettePaint(doc, definition) {
  const palette = doc.chunks.find((chunk) => chunk.type === "H").ops;
  const used = new Set();
  for (const chunk of doc.chunks)
    for (const op of chunk.ops || []) {
      if (!paintOps.has(op[0])) continue;
      used.add(op[1]);
      if (
        palette.includes(op) &&
        op[0] === definition[0] &&
        JSON.stringify(op.slice(2)) === JSON.stringify(definition.slice(1))
      )
        return op[1] + 1;
    }
  let slot = 16;
  while (used.has(slot)) slot++;
  palette.push([definition[0], slot, ...definition.slice(1)]);
  return slot + 1;
}
export function gradientFill(
  doc,
  kind,
  start,
  end,
  box,
  firstAlpha = 255,
  lastAlpha = 255,
) {
  const paint = (hex, alpha) =>
    palettePaint(doc, [
      alpha === 255 ? "COLOR" : "COLORA",
      ...hex.match(/[0-9a-f]{2}/gi).map((n) => parseInt(n, 16)),
      ...(alpha === 255 ? [] : [alpha]),
    ]);
  const stops = [
    [0, paint(start, firstAlpha)],
    [255, paint(end, lastAlpha)],
  ];
  const [x, y, w, h] = box.map(Math.round);
  const op =
    kind === "radial"
      ? [
          "RADGRAD",
          Math.round(x + w / 2),
          Math.round(y + h / 2),
          Math.max(1, Math.round(Math.max(w, h) / 2)),
          stops,
        ]
      : [
          "LINGRAD",
          x,
          y,
          kind === "vertical" ? x : x + w,
          kind === "vertical" ? y + h : y,
          stops,
        ];
  return palettePaint(doc, op);
}
