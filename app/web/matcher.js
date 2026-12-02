// Suggest-or-replace policy from scribe/matcher.py (SPEC 30.8).
// A replacement is applied only when it is a strong match and strictly shorter.
// Anything lossy, ambiguous, or merely close is a suggestion or is kept.

export const REPLACE = "replace";
export const SUGGEST = "suggest";
export const KEEP = "keep";
const STRONG = new Set(["exact", "normalized", "alias"]);

export function norm(s) {
  return (s || "").toLowerCase().replace(/[^a-z0-9+]/g, "");
}

function longest(a, b, alo, ahi, blo, bhi) {
  let besti = alo, bestj = blo, best = 0;
  let prev = new Map();
  for (let i = alo; i < ahi; i++) {
    const next = new Map();
    for (let j = blo; j < bhi; j++) {
      if (a[i] !== b[j]) continue;
      const k = (prev.get(j - 1) || 0) + 1;
      next.set(j, k);
      if (k > best) { best = k; besti = i - k + 1; bestj = j - k + 1; }
    }
    prev = next;
  }
  return [besti, bestj, best];
}

function matchingBlocks(a, b) {
  const blocks = [];
  const queue = [[0, a.length, 0, b.length]];
  while (queue.length) {
    const [alo, ahi, blo, bhi] = queue.pop();
    const [i, j, k] = longest(a, b, alo, ahi, blo, bhi);
    if (k) {
      if (alo < i && blo < j) queue.push([alo, i, blo, j]);
      blocks.push([i, j, k]);
      if (i + k < ahi && j + k < bhi) queue.push([i + k, ahi, j + k, bhi]);
    }
  }
  blocks.sort((p, q) => p[0] - q[0] || p[1] - q[1]);
  const out = [];
  let i1 = 0, j1 = 0, k1 = 0;
  for (const [i2, j2, k2] of blocks) {
    if (i1 + k1 === i2 && j1 + k1 === j2) k1 += k2;
    else { if (k1) out.push([i1, j1, k1]); i1 = i2; j1 = j2; k1 = k2; }
  }
  if (k1) out.push([i1, j1, k1]);
  out.push([a.length, b.length, 0]);
  return out;
}

export function ratio(a, b) {
  if (!a && !b) return 1;
  const matches = matchingBlocks(a, b).reduce((s, x) => s + x[2], 0);
  return (2 * matches) / (a.length + b.length);
}

export function score(query, target, aliases = []) {
  if (query === target) return [1, "exact"];
  if (aliases.includes(query)) return [1, "alias"];
  const q = norm(query), t = norm(target);
  if (q && q === t) return [0.99, "normalized"];
  if (q && aliases.some((a) => q === norm(a))) return [0.99, "alias"];
  if (!q || !t) return [0, "fuzzy"];
  return [Math.round(ratio(q, t) * 0.95 * 1000) / 1000, "fuzzy"];
}

export function decide(original, candidates, originalCost = null, policy = {}) {
  const auto = policy.auto_threshold ?? 0.97;
  const suggest = policy.suggest_threshold ?? 0.75;
  const margin = policy.ambiguity_margin ?? 0.04;
  const preserve = policy.preserve_exact_wording ?? false;
  const requireShorter = policy.require_shorter ?? true;
  const cands = [...candidates].sort((a, b) => b.score - a.score);
  const d = { action: KEEP, original, score: 0, reason: "", candidate: null, alternatives: cands.slice(1, 4), saved: 0 };
  if (!cands.length) { d.reason = "no-match"; return d; }
  const best = cands[0];
  d.score = best.score;
  d.candidate = best;
  if (best.score < suggest) { d.reason = "low-confidence"; return d; }
  if (best.common_word && best.text !== original) { d.reason = "common-word"; return d; }
  if (cands.length > 1 && !STRONG.has(best.reason) && cands[1].text !== best.text && best.score - cands[1].score < margin) {
    d.reason = "ambiguous";
    return d;
  }
  const strong = STRONG.has(best.reason) || best.score >= auto;
  const identical = best.text === original;
  if (!strong) { d.action = SUGGEST; d.reason = "fuzzy"; return d; }
  if (preserve && !identical) { d.action = SUGGEST; d.reason = "preserve-exact-wording"; return d; }
  const shorter = best.cost != null && originalCost != null && best.cost < originalCost;
  if (requireShorter && !shorter) {
    d.action = identical ? KEEP : SUGGEST;
    d.reason = "not-shorter";
    return d;
  }
  d.action = REPLACE;
  d.reason = STRONG.has(best.reason) ? best.reason : "fuzzy-high";
  d.saved = shorter ? originalCost - best.cost : 0;
  return d;
}
