// TABLE helpers. The decoded shape is ["TABLE", [x, y], [flags, colWidths, rowHeight, rows]].
// flags bit 0 header row, bit 1 zebra rows. Cells here are always strings.
export function tableData(rows, cols, w, h, flags) {
  const rowh = Math.max(10, Math.round(h / rows));
  const colw = Math.max(16, Math.round(w / cols));
  return [flags, Array(cols).fill(colw), rowh, Array.from({ length: rows }, () => Array(cols).fill(""))];
}
export function normalizeTable(op) {
  if (op?.[0] !== "TABLE" || !Array.isArray(op[2])) return op;
  const t = op[2];
  const rows = Array.isArray(t[3]) ? t[3] : [];
  const cols = Math.max(1, Array.isArray(t[1]) ? t[1].length : 1, ...rows.map(r => (Array.isArray(r) ? r.length : 0)));
  const widths = Array.from({ length: cols }, (_, i) => Math.max(8, Math.round(Number(t[1]?.[i]) || 40)));
  const cells = rows.map(r => Array.from({ length: cols }, (_, i) => {
    const v = Array.isArray(r) ? r[i] : undefined;
    return v && typeof v === "object" ? v : v == null ? "" : String(v);
  }));
  op[2] = [(Number(t[0]) || 0) & 3, widths, Math.max(6, Math.round(Number(t[2]) || 12)), cells.length ? cells : [Array(cols).fill("")]];
  return op;
}
export function cellAt(info, x, y) {
  const [flags, widths, rowh, rows] = info.op[2];
  const lx = x - info.ox, ly = y - info.oy;
  if (lx < 0 || ly < 0 || ly >= rowh * rows.length) return null;
  let acc = 0;
  for (let c = 0; c < widths.length; c++) { acc += widths[c]; if (lx < acc) return { r: Math.floor(ly / rowh), c }; }
  return null;
}
export function cellRect(info, r, c) {
  const [, widths, rowh] = info.op[2];
  const x = info.ox + widths.slice(0, c).reduce((a, b) => a + b, 0);
  return { x, y: info.oy + r * rowh, w: widths[c], h: rowh };
}
// Column border under the pointer (index of the column to its left), or -1.
export function columnEdgeAt(info, x, y, tol) {
  const [, widths, rowh, rows] = info.op[2];
  if (y < info.oy - tol || y > info.oy + rowh * rows.length + tol) return -1;
  let acc = info.ox;
  for (let c = 0; c < widths.length; c++) { acc += widths[c]; if (Math.abs(x - acc) <= tol) return c; }
  return -1;
}
// Row border under the pointer: the number of rows above it (1…rows), or 0.
export function rowEdgeAt(info, x, y, tol) {
  const [, widths, rowh, rows] = info.op[2];
  const right = info.ox + widths.reduce((a, b) => a + b, 0);
  if (x < info.ox - tol || x > right + tol) return 0;
  for (let k = rows.length; k >= 1; k--) if (Math.abs(y - (info.oy + k * rowh)) <= tol) return k;
  return 0;
}
export function insertRow(op, at) {
  const t = op[2]; at = Math.max(0, Math.min(at, t[3].length));
  t[3].splice(at, 0, Array(t[1].length).fill(""));
}
export function deleteRow(op, at) {
  const t = op[2]; if (t[3].length <= 1) return false;
  t[3].splice(Math.max(0, Math.min(at, t[3].length - 1)), 1); return true;
}
export function insertCol(op, at) {
  const t = op[2]; at = Math.max(0, Math.min(at, t[1].length));
  t[1].splice(at, 0, t[1][Math.max(0, at - 1)] || 40);
  for (const row of t[3]) row.splice(at, 0, "");
}
export function deleteCol(op, at) {
  const t = op[2]; if (t[1].length <= 1) return false;
  at = Math.max(0, Math.min(at, t[1].length - 1));
  t[1].splice(at, 1); for (const row of t[3]) row.splice(at, 1); return true;
}
export function resizeTo(op, rows, cols) {
  while (op[2][3].length < rows) insertRow(op, op[2][3].length);
  while (op[2][3].length > rows && deleteRow(op, op[2][3].length - 1));
  while (op[2][1].length < cols) insertCol(op, op[2][1].length);
  while (op[2][1].length > cols && deleteCol(op, op[2][1].length - 1));
}
