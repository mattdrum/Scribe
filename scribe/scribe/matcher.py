"""Shared suggest-or-replace policy for every SCRIBE dictionary (equipment, lexicon, places, phrase book).

Non-normative encoder guidance (SPEC section 30.8). A dictionary *coding* is lossless and needs no policy: a token
decodes to exactly the text it replaced. A *replacement* changes the wording (``ic7300`` -> ``Icom IC-7300``,
``Rohn 25`` -> ``Rohn 25G``), so an editor applies one only when it is safe:

* **replace** (automatic) only on an exact, normalised-exact (case/punctuation only) or alias match, or a fuzzy score at
  or above ``auto_threshold``; and only when the coded form is strictly shorter on air than leaving the text;
* **suggest** (shown to the user, the message is not changed) in the middle band ``suggest_threshold <= score <
  auto_threshold``, or when a good match is not shorter, or when ``preserve_exact_wording`` is set and the match is not
  byte-identical;
* **keep** (nothing offered) below ``suggest_threshold``, when two different candidates are within
  ``ambiguity_margin`` of each other, inside a protected span (quoted text, a callsign, a number next to a unit), or for
  an entry flagged as a common word unless the case matches exactly (``Mobile`` the city, ``mobile`` the word).

Every decision carries its score and a reason string so the editor can explain itself.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field

REPLACE, SUGGEST, KEEP = "replace", "suggest", "keep"
STRONG = ("exact", "normalized", "alias")


@dataclass
class Policy:
    auto_threshold: float = 0.97
    suggest_threshold: float = 0.75
    ambiguity_margin: float = 0.04
    preserve_exact_wording: bool = False
    require_shorter: bool = True


@dataclass
class Candidate:
    text: str                       # the wording the receiver will show if this candidate is used
    score: float
    reason: str = "fuzzy"           # exact | normalized | alias | fuzzy
    cost: int | None = None         # bytes on air when coded (None = unknown, treated as not shorter)
    key: object = None              # caller's handle (dictionary index, Item, ...)
    common_word: bool = False


@dataclass
class Decision:
    action: str
    original: str
    score: float = 0.0
    reason: str = ""
    candidate: Candidate | None = None
    alternatives: list = field(default_factory=list)
    span: tuple | None = None
    saved: int = 0                  # bytes saved by the replacement (replace only)

    @property
    def replaced(self) -> bool:
        return self.action == REPLACE


# ------------------------------------------------------------------ protected spans
QUOTE_RE = re.compile(r'"[^"\n]*"|\u201c[^\u201d\n]*\u201d|(?<![A-Za-z0-9])\'[^\'\n]+\'(?![A-Za-z0-9])')
CALL_RE = re.compile(r"(?<![A-Za-z0-9/])(?:[A-Z0-9]{1,4}/)?(?:[A-Z]{1,2}|[0-9][A-Z]|[A-Z][0-9])[0-9]{1,2}[A-Z]{1,4}"
                     r"(?:/[A-Z0-9]{1,4})?(?![A-Za-z0-9])")
UNITS = r"(?:kW|mW|W|watts?|V|mA|Ah|A|dBm|dBi|dBd|dB|GHz|MHz|kHz|Hz|cm|mm|km/h|km|m|ft|feet|in|el|ohms?|\u03a9|%|\u00b0[CF]?|lbs?|kg|mph|wpm|WPM)"
NUM_UNIT_RE = re.compile(r"(?<![A-Za-z0-9.])\d+(?:\.\d+)?\s?" + UNITS + r"(?![A-Za-z0-9])")


def protected_spans(text: str):
    """[(start, end, kind)] of spans an encoder must not replace inside: quotes, callsigns, number+unit."""
    out = [(m.start(), m.end(), "quote") for m in QUOTE_RE.finditer(text)]
    out += [(m.start(), m.end(), "callsign") for m in CALL_RE.finditer(text)]
    out += [(m.start(), m.end(), "number+unit") for m in NUM_UNIT_RE.finditer(text)]
    return sorted(out)


def overlaps(span, spans):
    a, b = span
    for s, e, kind in spans:
        if a < e and s < b:
            return kind
    return None


# ------------------------------------------------------------------ scoring
def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9+]", "", (s or "").lower())


def score(query: str, target: str, aliases=()):
    """(score 0..1, reason) for a query against one entry's wording."""
    if query == target:
        return 1.0, "exact"
    if query in aliases:
        return 1.0, "alias"
    q, t = norm(query), norm(target)
    if q and q == t:
        return 0.99, "normalized"
    if q and any(q == norm(a) for a in aliases):
        return 0.99, "alias"
    if not q or not t:
        return 0.0, "fuzzy"
    return round(difflib.SequenceMatcher(None, q, t).ratio() * 0.95, 3), "fuzzy"


# ------------------------------------------------------------------ the decision
def decide(original: str, candidates, original_cost: int | None = None, policy: Policy | None = None,
           span=None, protected=None) -> Decision:
    """Choose replace / suggest / keep for `original` given scored candidates (any order)."""
    p = policy or Policy()
    cands = sorted(candidates, key=lambda c: -c.score)
    d = Decision(KEEP, original, span=span, alternatives=cands[1:4])
    if protected and span is not None:
        kind = overlaps(span, protected)
        if kind:
            d.reason = f"protected:{kind}"
            return d
    if not cands:
        d.reason = "no-match"
        return d
    best = cands[0]
    d.score, d.candidate = best.score, best
    if best.score < p.suggest_threshold:
        d.reason = "low-confidence"
        return d
    if best.common_word and best.text != original:
        d.reason = "common-word"            # e.g. 'mobile' (word) vs 'Mobile' (place): exact case only
        return d
    if len(cands) > 1 and best.reason not in STRONG and cands[1].text != best.text \
            and best.score - cands[1].score < p.ambiguity_margin:
        d.reason = "ambiguous"
        return d
    strong = best.reason in STRONG or best.score >= p.auto_threshold
    identical = best.text == original
    if not strong:
        d.action, d.reason = SUGGEST, "fuzzy"
        return d
    if p.preserve_exact_wording and not identical:
        d.action, d.reason = SUGGEST, "preserve-exact-wording"
        return d
    shorter = best.cost is not None and original_cost is not None and best.cost < original_cost
    if p.require_shorter and not shorter:
        d.action, d.reason = (KEEP, "not-shorter") if identical else (SUGGEST, "not-shorter")
        return d
    d.action, d.reason = REPLACE, best.reason if best.reason in STRONG else "fuzzy-high"
    d.saved = (original_cost - best.cost) if shorter else 0
    return d


# ------------------------------------------------------------------ phrase-book / place scan
@dataclass
class Entry:
    text: str
    aliases: tuple = ()
    common_word: bool = False
    key: object = None


def scan(text: str, entries, policy: Policy | None = None, cost=None, max_words: int = 6):
    """Find replace/suggest decisions for a small word lexicon (places, phrase book) in free text.
    cost(entry) -> bytes when coded; the original's cost is its UTF-8 length + 1. Returns non-overlapping decisions
    (replace and suggest, plus the keeps that explain themselves: common-word, ambiguous, protected); sure matches win
    overlaps, then the higher score, then the longer span."""
    p = policy or Policy()
    prot = protected_spans(text)
    words = [(m.start(), m.end()) for m in re.finditer(r"[^\s,;:!.?()]+(?:[.?!](?=\S))?", text)]
    found = []
    for i in range(len(words)):
        for k in range(min(max_words, len(words) - i), 0, -1):
            a, b = words[i][0], words[i + k - 1][1]
            frag = text[a:b]
            cands = []
            for e in entries:
                if abs(len(e.text.split()) - k) > 1:
                    continue
                s, why = score(frag, e.text, e.aliases)
                if s >= p.suggest_threshold * 0.9:
                    cands.append(Candidate(e.text, s, why, cost(e) if cost else 1 + (e.key or 0).bit_length() // 7 + 1,
                                           e, e.common_word))
            if not cands:
                continue
            dec = decide(frag, cands, len(frag.encode()) + 1, p, (a, b), prot)
            if dec.action != KEEP or dec.reason in ("common-word", "ambiguous") or dec.reason.startswith("protected"):
                found.append(dec)
    rank = {REPLACE: 0, KEEP: 1, SUGGEST: 2}         # a sure match first, then protected/common-word keeps, then hints
    found.sort(key=lambda d: (rank[d.action], -d.score, -(d.span[1] - d.span[0]), d.span[0]))
    out, taken = [], []
    for d in found:
        if any(d.span[0] < e and s < d.span[1] for s, e in taken):
            continue
        taken.append(d.span)
        out.append(d)
    return sorted(out, key=lambda d: d.span[0])


def apply(text: str, decisions) -> str:
    """Apply only the `replace` decisions (suggestions are for the user)."""
    for d in sorted((d for d in decisions if d.action == REPLACE), key=lambda d: -d.span[0]):
        text = text[:d.span[0]] + d.candidate.text + text[d.span[1]:]
    return text
