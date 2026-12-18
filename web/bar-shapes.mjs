// An authoring option for the existing shape conversion. No CHART flags or
// DATASET fields are repurposed. All positions are local to the selected chart.
import { MAX_POINTS, MAX_SERIES, scaledSeries } from "./chart-data.mjs";
import { planPaints } from "./document-colors.js";
import { blankDoc } from "./model.js";

function limits(series) {
  const n = Math.max(0, ...series.map(s => s.vals.length));
  if (!n || series.some(s => !s.vals.length)) throw Error("Add values to every series first.");
  if (n > MAX_POINTS || series.length > MAX_SERIES) throw Error("This chart is too large to convert.");
  const values = series.flatMap(s => s.vals);
  const low = Math.min(0, ...values), high = Math.max(0, ...values);
  if (!Number.isFinite(high - low)) throw Error("Check the range of the chart values.");
  return { low, high, n };
}

export function defaultBarAxis(series) {
  const { low, high } = limits(series);
  if (low === high) return { min: 0, max: 1, step: 0.25 };
  const unit = (high - low) / 4;
  const power = 10 ** Math.floor(Math.log10(unit));
  const step = Number(([1, 2, 5, 10].find(k => k * power >= unit) * power).toPrecision(14));
  const edge = (v, round) => Number((round(v / step) * step).toPrecision(14));
  return { min: edge(low, Math.floor), max: edge(high, Math.ceil), step };
}

// Use a common decimal scale so 0.1 steps give exact tick labels and the
// interval count is bounded before creating any labels.
function ticks({ min, max, step }, low, high) {
  if (![min, max, step].every(Number.isFinite) || !(step > 0 && max > min))
    throw Error("Enter a minimum, a larger maximum and a positive tick step.");
  if (min > low || max < high) throw Error("Include zero and all data values in the Y range.");
  const { columns, exponent } = scaledSeries([{ vals: [min, max, step] }]);
  const [[, [a, b, d]]] = columns;
  if ((b - a) % d) throw Error("Choose a tick step that divides the Y range evenly.");
  const count = (b - a) / d + 1;
  if (count > 64) throw Error("Increase the step to use at most 64 ticks.");
  return Array.from({ length: count }, (_, i) => (a + d * i) / 10 ** -exponent);
}

function labelLimits(labels, series, n) {
  let captions = 0, notes = 0, lines = 0, bytes = 0;
  const encoder = new TextEncoder();
  for (const [i, { caption, annotations }] of labels) {
    if (!Number.isInteger(i) || i < 0 || i >= n) throw Error("Choose an existing point.");
    if (caption) {
      const rows = caption.split("\n");
      if (rows.length > 2) throw Error("Use one or two lines per X caption.");
      lines = Math.max(rows.length, lines);
      captions++;
      bytes += encoder.encode(caption).length;
    }
    annotations.forEach((text, s) => {
      if (!text) return;
      if (series[s]?.vals[i] == null) throw Error("Choose a bar with a value.");
      notes++;
      bytes += encoder.encode(text).length;
    });
  }
  if (captions > 64 || notes > 64 || bytes > 2048)
    throw Error("Use up to 64 X captions and 64 annotations, totalling at most 2,048 UTF-8 bytes.");
  return { lines, notes };
}

export function barTextStyle(size) {
  return [["FONT", 0], ["TSIZE", size], ["TALIGN", 5], ["WIDTH", Math.max(1, Math.round(size / 5))]];
}

// Build a new file from visible marks only. A source header may contain
// unrelated resources, text, or sender details. Never serialize it here.
export function barCard(chart, table, options, paper, measure) {
  const [, , w, h, id, style] = chart;
  const card = blankDoc(w, h);
  const [header, drawing] = card.chunks;
  const palette = planPaints(card);
  if (paper?.r != null) header.bg = palette.solid(paper.r, paper.g, paper.b, paper.a);
  const pieces = barPieces(["CHART", [0, 0], w, h, id, style], table, options, palette.solid, measure);
  header.ops = palette.ops();
  // These pieces use flat geometry and scalar style commands. Emit style
  // changes once, without the independent placement groups used in the editor.
  const active = new Map();
  for (const piece of pieces) for (const op of piece) {
    const [key, value] = op;
    if (["STROKE", "FILL", "WIDTH", "FONT", "TSIZE", "TALIGN", "TCOLOR"].includes(key)) {
      if (active.get(key) === value) continue;
      active.set(key, value);
    }
    drawing.ops.push(op);
  }
  return card;
}

export function barPieces(chart, table, options, solid, measure) {
  const [, [x, y], w, h, , style] = chart;
  if ((style & 15) !== 1) throw Error("Select a bar chart first.");
  const { series, title } = table;
  const { min, max, colours, grid, legend, labels, dark } = options;
  const { low, high, n } = limits(series);
  const values = ticks(options, low, high);
  const { lines, notes } = labelLimits(labels, series, n);
  const size = Math.round(Math.max(6, Math.min(12, h / 18, w / 30)));
  const row = Math.ceil(size * 1.6) + 2;
  const ink = dark ? 2 : 1, guide = dark ? 3 : 4;
  const paints = series.map((_, s) => solid(...colours[s]));
  const pieces = [], occupied = [];
  const line = (a, b, stroke) => pieces.push([["STROKE", stroke], ["WIDTH", 2], ["MOVE", a], ["LINE", b]]);
  const rect = (left, top, width, height, fill) =>
    pieces.push([["STROKE", 0], ["FILL", fill], ["RECT", [left, top], width, height]]);
  const display = text => options.ascii ? text.replaceAll("–", "-").replaceAll("·", ".") : text;
  const width = text => measure(display(text), size);
  const crowded = () => { throw Error("Labels overlap or extend outside the chart. Shorten them, use fewer ticks or enlarge the chart."); };
  // Labels use centre alignment. Keep edge captions and tip labels inside
  // the frame while checking pairs only among the bounded set of labels.
  function label(text, cx, cy, colour = ink, fontSize = size) {
    if (!text) return;
    text = display(text);
    const half = Math.ceil(measure(text, fontSize) / 2) + 2;
    const dy = Math.ceil(fontSize * 0.75);
    if (2 * half > w) crowded();
    cx = Math.max(x + half, Math.min(x + w - half, Math.round(cx)));
    cy = Math.round(cy);
    if (cy - dy < y || cy + dy > y + h ||
        occupied.some(b => Math.abs(cx - b.cx) < half + b.half && Math.abs(cy - b.cy) < dy + b.dy)) crowded();
    occupied.push({ cx, cy, half, dy });
    pieces.push([...barTextStyle(fontSize), ["TCOLOR", colour], ["TEXT", [cx, cy], text]]);
  }

  const centre = x + w / 2;
  const left = x + Math.ceil(Math.max(...values.map(v => width(String(v))))) + 7;
  const right = x + w - 2;
  const top = y + Math.ceil(row / 2) + (title || table.y ? row + 4 : 0) + (notes ? row : 0);
  const bottom = y + h - Math.ceil(row / 2) - row * (lines + Number(!!table.x) + Number(legend) + Number(notes && low < 0));
  const group = (right - left) / n, bar = group / (series.length + 0.6);
  if (bar < 1 || bottom - top < row) throw Error("Enlarge the chart to fit the bars and labels.");
  const py = v => Math.round(bottom - (v - min) / (max - min) * (bottom - top));
  const px = i => left + group * (i + 0.5);
  const zero = py(0);

  if (title) label(title, centre, y + Math.ceil(row / 2) + 2, ink, size + 2);
  if (table.y) label(table.y, x + width(table.y) / 2 + 1, y + row / 2);
  for (const v of values) {
    const yy = py(v);
    if (grid && v !== 0) line([left, yy], [right, yy], guide);
    line([left - 3, yy], [left, yy], ink);
    label(String(v), left - 5 - width(String(v)) / 2, yy);
  }
  line([left, top], [left, bottom], ink);
  line([left, zero], [right, zero], ink);

  const bars = [];
  series.forEach(({ vals }, s) => vals.forEach((v, i) => {
    const start = px(i) + (s - series.length / 2) * bar;
    const a = Math.round(start), b = Math.round(start + bar);
    const tip = py(v);
    if (v && tip === zero) throw Error("A bar is too short to draw. Enlarge the chart or narrow the Y range.");
    if (v) rect(a, Math.min(tip, zero), b - a, Math.abs(tip - zero), paints[s]);
    bars.push({ a, b, tip, note: labels.get(i)?.annotations[s], below: v < 0 });
  }));
  for (const { a, b, tip, note, below } of bars) {
    if (!note) continue;
    const cx = (a + b) / 2, half = width(note) / 2 + 1;
    // Move a long annotation clear of neighbouring, taller bars.
    const mid = Math.max(x + half, Math.min(x + w - half, cx));
    let edge = tip;
    for (const other of bars) if (other.a < mid + half && other.b > mid - half)
      edge = below ? Math.max(edge, other.tip) : Math.min(edge, other.tip);
    // A near-maximum value can put the text across the top grid line.
    if (grid) for (const v of below ? [...values].reverse() : values) {
      const gap = (py(v) - edge) * (below ? 1 : -1);
      if (gap > 0 && gap < row) edge = py(v);
    }
    if (Math.abs(edge - tip) > row) line([Math.round(cx), tip], [Math.round(cx), edge], ink);
    label(note, mid, edge + (below ? 1 : -1) * (row / 2 + 1));
  }

  let baseline = bottom + (notes && low < 0 ? row : 0);
  for (const [i, { caption }] of labels)
    caption.split("\n").forEach((text, j) => label(text, px(i), baseline + row * (j + 1)));
  baseline += lines * row;
  if (table.x) {
    baseline += row;
    label(table.x, centre, baseline);
  }
  if (legend) {
    const slots = series.map(s => size + 5 + Math.ceil(width(s.name)) + 8);
    const total = slots.reduce((sum, v) => sum + v, 0);
    if (total > w) throw Error("Shorten the series names, hide the legend or enlarge the chart.");
    let start = Math.round(centre - total / 2);
    series.forEach(({ name }, s) => {
      rect(start, baseline + row - Math.floor(size / 2), size, size, paints[s]);
      label(name, start + size + 5 + width(name) / 2, baseline + row);
      start += slots[s];
    });
  }
  return pieces;
}
