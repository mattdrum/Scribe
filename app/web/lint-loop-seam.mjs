// Authoring-time lint for animation loop seams. Same rules and message
// text as scribe.animlint. A looping TIMELINE jumps when a cycling
// TRACK's period does not divide the duration (within one 10 ms tick).
// Non-cycling tracks whose last key value differs from the first also
// jump; that note is lower severity. Not a decoder or renderer check.

const CYCLE = 0x80;

export function formatSeconds(ticks) {
  ticks = ticks | 0;
  if (ticks % 100 === 0) return (ticks / 100) + " s";
  return (ticks / 100).toFixed(2).replace(/0+$/, "") + " s";
}

export function dividesWithinTick(duration, period) {
  if (period <= 0) return true;
  const n = Math.max(1, Math.round(duration / period));
  return Math.abs(n * period - duration) <= 1;
}

function chunksOf(doc) {
  if (!doc) return [];
  if (Array.isArray(doc)) return doc;
  return doc.chunks ?? [];
}

function lastTimeline(chunks) {
  let found;
  for (const chunk of chunks) {
    if (chunk?.type !== "A") continue;
    for (const op of chunk.ops ?? []) {
      if (op && op[0] === "TIMELINE" && op.length >= 4) found = op;
    }
  }
  return found;
}

function divisors(n) {
  const out = [];
  if (n <= 0) return out;
  let i = 1;
  while (i * i <= n && i <= 100000) {
    if (n % i === 0) {
      out.push(i);
      const q = n / i;
      if (q !== i) out.push(q);
    }
    i++;
  }
  if (!out.length) out.push(n);
  return out;
}

export function suggestPeriods(duration, period) {
  if (duration <= 0) return [];
  const divs = divisors(duration);
  let closest = divs[0];
  for (const d of divs) {
    const better = Math.abs(d - period) < Math.abs(closest - period)
      || (Math.abs(d - period) === Math.abs(closest - period) && d > closest);
    if (better) closest = d;
  }
  const out = [];
  if (closest !== period) out.push(closest);
  if (duration !== period && !out.includes(duration)) out.push(duration);
  return out;
}

function useClause(duration, period) {
  const labels = suggestPeriods(duration, period).map(formatSeconds);
  if (!labels.length) return "";
  return "; use " + labels.join(" or ");
}

export function lintLoopSeams(doc) {
  const chunks = chunksOf(doc);
  const tl = lastTimeline(chunks);
  if (!tl || !tl[3]) return [];
  const duration = tl[1] | 0;
  if (duration <= 0) return [];
  const durS = formatSeconds(duration);
  const out = [];
  let index = 0;
  for (const chunk of chunks) {
    if (chunk?.type !== "A") continue;
    for (const op of chunk.ops ?? []) {
      if (!op || op[0] !== "TRACK") continue;
      index++;
      const keys = op[4] ?? [];
      if (keys.length < 2) continue;
      const ease = op[3] | 0;
      const firstT = keys[0][0], firstV = keys[0][1];
      const lastT = keys.at(-1)[0], lastV = keys.at(-1)[1];
      if (ease & CYCLE) {
        const period = (lastT | 0) - (firstT | 0);
        if (period > 0 && !dividesWithinTick(duration, period)) {
          out.push(
            "track " + index + " period " + formatSeconds(period)
            + " does not divide " + durS + " loop" + useClause(duration, period),
          );
        }
      } else if (firstV !== lastV) {
        out.push(
          "note: track " + index + " start and end values differ; the "
          + durS + " loop will jump",
        );
      }
    }
  }
  return out;
}
