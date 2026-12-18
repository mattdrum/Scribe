// CHART stores named columns as integer samples sharing one decimal exponent.
export const MAX_SERIES = 6;
export const MAX_POINTS = 1024;

export function chartNumber(text) {
  const value = text.trim();
  if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(value)) return null;
  const n = Number(value);
  if (!Number.isFinite(n) || (n === 0 && /[1-9]/.test(value.split(/e/i)[0]))) return null;
  return n;
}

export function scaledSeries(series) {
  let decimals = 0;
  for (const { vals } of series) for (const v of vals) {
    const [base, exp] = String(v).split("e");
    decimals = Math.max(decimals, (base.split(".")[1]?.length || 0) - Number(exp || 0));
  }
  const scale = 10 ** decimals;
  const columns = series.map(({ name, vals }) => {
    let prev = 0;
    return [name, vals.map(v => {
      const raw = Math.round(v * scale);
      if (!Number.isSafeInteger(raw) || !Number.isSafeInteger(raw - prev) || raw / scale !== v) {
        throw Error("The chart cannot represent this range and precision together.");
      }
      prev = raw;
      return raw;
    })];
  });
  return { columns, exponent: decimals ? -decimals : 0 };
}

// Accept comma-separated rows or spreadsheet cells, with an optional row of
// series names. A partial or malformed paste must leave the drawing unchanged.
export function parseChartTable(text) {
  if (text.length > 256 * 1024) throw Error("Paste a smaller table.");
  const lines = text.replace(/^\uFEFF/, "").replace(/[\r\n]+$/, "").split(/\r\n?|\n/);
  const sep = lines[0].includes("\t") ? "\t" : ",";
  if (lines.length > MAX_POINTS + 1) throw Error(`Paste up to ${MAX_POINTS} points.`);
  const rows = lines.map((line, index) => {
    const row = [];
    for (let i = 0; i <= line.length; i++) {
      if (row.length === MAX_SERIES) throw Error(`Paste up to ${MAX_SERIES} series.`);
      let cell = "";
      if (line[i] === '"') {
        i++;
        while (i < line.length) {
          if (line[i] === '"') {
            if (line[i + 1] !== '"') break;
            i++;
          }
          cell += line[i++];
        }
        if (line[i++] !== '"' || (i < line.length && line[i] !== sep)) throw Error(`Check the quotes on row ${index + 1}.`);
      } else {
        while (i < line.length && line[i] !== sep) cell += line[i++];
        if (cell.includes('"')) throw Error(`Check the quotes on row ${index + 1}.`);
      }
      if (!cell.trim()) throw Error(`Fill every cell on row ${index + 1}.`);
      row.push(cell.trim());
    }
    return row;
  });
  const header = rows[0].every(v => chartNumber(v) == null) ? rows.shift() : null;
  if (!rows.length || rows.length > MAX_POINTS) throw Error(`Include 1 to ${MAX_POINTS} rows of numbers.`);
  const series = (header || rows[0]).map((_, i) => ({ name: header?.[i] ?? `S${i + 1}`, vals: [] }));
  for (const [r, row] of rows.entries()) {
    if (row.length !== series.length) throw Error("Each row needs the same number of columns.");
    for (const [c, cell] of row.entries()) {
      const n = chartNumber(cell);
      if (n == null) throw Error(`Enter a number for ${series[c].name}, point ${r + 1}.`);
      series[c].vals.push(n);
    }
  }
  return series;
}

// Mirror the receiver's CHART layout in integer drawing units. Each returned
// piece can be selected independently after conversion. The DATASET is kept
// because other charts and record exports can still reference it.
export const CHART_COLOURS = [[31,119,180], [214,39,40], [44,160,44], [255,127,14], [148,103,189], [140,86,75]];
export function chartPieces(chart, table, solid) {
  const [, [x, y], w, h, , style] = chart;
  const { series, title, x: caption } = table;
  const kind = style & 15;
  const n = series.reduce((max, s) => Math.max(max, s.vals.length), 0);
  if (!n || !w || !h) throw Error("This chart has no data to convert.");
  if (series.length > MAX_SERIES || n > MAX_POINTS) throw Error("This chart is too large to convert.");
  const vals = series.flatMap(s => s.vals);
  const lo = Math.min(kind === 1 ? 0 : Infinity, ...vals);
  let hi = Math.max(...vals);
  if (hi === lo) hi = lo + Math.max(1, Math.abs(lo) * Number.EPSILON);
  if (!Number.isFinite(hi - lo) || hi <= lo) throw Error("Check the chart scale before converting.");
  const round = Math.round;
  const size = round(Math.min(10, Math.max(6, h / 12)));
  const px = i => x + w * i / Math.max(1, n - 1);
  const py = v => y + h - (v - lo) / (hi - lo) * h;
  const pieces = [];
  const shape = (stroke, fill, width, op) => pieces.push([["STROKE", stroke], ["FILL", fill], ["WIDTH", width], op]);
  const label = (cx, cy, text, align, height = size) => {
    if (text) pieces.push([["TCOLOR", 1], ["TSIZE", height], ["TALIGN", align], ["WIDTH", 1], ["TEXT", [round(cx), round(cy)], text]]);
  };
  shape(1, 0, 2, ["RECT", [x, y], w, h]);
  if (style & 16) for (let i = 1; i < 4; i++) {
    const gy = round(y + h * i / 4);
    shape(4, 0, 1, ["POLYLINE", [[x, gy], [x + w, gy]]]);
  }
  label(x - 2, y + size, String(Number(hi.toFixed(6))), 2);
  label(x - 2, y + h, String(Number(lo.toFixed(6))), 2);
  label(x + w / 2, y - 4, title, 1, size + 2);
  label(x + w / 2, y + h + size + 3, caption, 1);
  series.forEach(({ name, vals }, s) => {
    const paint = solid(...CHART_COLOURS[s]);
    if (kind === 1) {
      const bw = w / n / (series.length + 1);
      vals.forEach((v, i) => {
        const left = round(x + w * i / n + bw * (s + 0.5)), top = round(py(v));
        shape(0, paint, 1, ["RECT", [left, top], Math.max(1, round(bw)), y + h - top]);
      });
    } else if (kind === 2) {
      vals.forEach((v, i) => shape(0, paint, 1, ["CIRCLE", [round(px(i)), round(py(v))], 2]));
    } else if (vals.length >= 2) {
      pieces.push([["STROKE", paint], ["FILL", 0], ["WIDTH", 2], ["CAPJOIN", 5],
        ["POLYLINE", vals.map((v, i) => [round(px(i)), round(py(v))])]]);
    }
    shape(0, paint, 1, ["RECT", [x + 4, y + 4 + s * (size + 3)], 8, size - 2]);
    label(x + 15, y + 2 + (s + 1) * (size + 3) - 3, name, 0);
  });
  return pieces;
}
