// Local editor settings only. Never include the source document or dataset.
import { cssOf, parseHex } from "./document-colors.js";

export const MAX_STYLE_BYTES = 32 * 1024;
const type = "scribe-bar-style";

export function encodeBarStyle(series, options, point) {
  const { min, max, step, grid, legend, ascii, colours, labels } = options;
  const data = {
    type, version: 1, seriesLengths: series.map(s => s.vals.length),
    min, max, step, grid, legend, ascii, colours: colours.map(rgb => cssOf(...rgb)),
    point: point + 1,
    labels: [...labels].map(([i, { caption, annotations }]) => ({ point: i + 1, caption, annotations })),
  };
  const bytes = new TextEncoder().encode(JSON.stringify(data));
  if (bytes.length > MAX_STYLE_BYTES) throw Error("The bar style is too large to save.");
  return bytes;
}

// Admit only the values the controls can represent. The caller renders a
// candidate against the selected chart before replacing any visible edits.
export function decodeBarStyle(bytes, series) {
  function invalid() { throw Error("Choose a valid Scribe bar style file."); }
  if (bytes.length > MAX_STYLE_BYTES) invalid();
  let data;
  try {
    data = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
  } catch { invalid(); }
  if (data?.type !== type || data.version !== 1) invalid();
  const { seriesLengths, min, max, step, grid, legend, ascii, point } = data;
  const perSeries = a => Array.isArray(a) && a.length === series.length;
  if (!perSeries(seriesLengths) || series.some((s, i) => seriesLengths[i] !== s.vals.length))
    throw Error("Use a style with the same number of series and points in each series.");
  const count = Math.max(...seriesLengths);
  const inRange = n => Number.isInteger(n) && n >= 1 && n <= count;
  if (!inRange(point) || ![min, max, step].every(Number.isFinite) ||
      ![grid, legend, ascii].every(v => typeof v === "boolean") || !perSeries(data.colours)) invalid();
  const colours = data.colours.map(hex => {
    if (typeof hex !== "string" || !/^#[0-9a-f]{6}$/i.test(hex)) invalid();
    const { r, g, b } = parseHex(hex);
    return [r, g, b];
  });
  // Up to 64 captions and 64 annotations, possibly on disjoint rows.
  if (!Array.isArray(data.labels) || data.labels.length > 128) invalid();
  const text = s => typeof s === "string" && s.length <= 256 && s === s.trim() && !s.includes("\r");
  const labels = new Map();
  for (const entry of data.labels) {
    if (!inRange(entry?.point) || labels.has(entry.point - 1)) invalid();
    const { caption, annotations } = entry;
    if (!text(caption) || !perSeries(annotations) ||
        !annotations.every(note => text(note) && !note.includes("\n")) ||
        (!caption && !annotations.some(Boolean))) invalid();
    labels.set(entry.point - 1, { caption, annotations });
  }
  return { min, max, step, grid, legend, ascii, labels, colours, point: point - 1 };
}
