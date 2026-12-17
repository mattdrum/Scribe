"""Bounded, linear stroke-font text layout; measure without creating paths."""

import re

from . import hershey

FORM_LINES = 64


class Words:
    """Read and measure each word once, independent of candidate font sizes."""

    def __init__(self, text, width, charge, *, literal_spaces=False):
        charge(len(text) + 1)
        self.space = width(" ")
        # Forms preserve explicit line breaks and runs of ASCII spaces; notices
        # normalize all whitespace. Split once, never reconstruct prefixes.
        groups = (p.split(" ") for p in text.split("\n")) if literal_spaces else (
            (m.group() for m in re.finditer(r"\S+", text)),
        )
        self.groups = tuple(tuple((word, width(word)) for word in group) for group in groups)
        self.keep_empty = literal_spaces
        self.charge = charge

    def _lines(self, width, limit, *, collect=0):
        emitted = 0
        for group in self.groups:
            used, active, line = 0.0, False, []
            for word, word_width in group:
                self.charge(1)
                if active and used + self.space + word_width > width:
                    yield (" ".join(line), used) if emitted < collect else None
                    emitted += 1
                    if emitted >= limit:
                        return
                    used, active, line = 0.0, False, []
                if active or word:
                    used += (self.space if active else 0.0) + word_width
                    active = True
                    if emitted < collect:
                        line.append(word)
            if active or self.keep_empty:
                yield (" ".join(line), used) if emitted < collect else None
                emitted += 1
                if emitted >= limit:
                    return

    def measured_lines(self, width, limit=FORM_LINES):
        return list(self._lines(width, limit, collect=limit)) if limit > 0 else []

    def bounded_lines(self, width, limit=FORM_LINES):
        """Return measured rows and whether an additional (unmaterialized) row exists."""
        rows = self._lines(width, limit + 1, collect=limit)
        kept = []
        for row in rows:
            if row is None:
                return kept, True
            kept.append(row)
        return kept, False

    def lines(self, width, limit=FORM_LINES):
        return [text for text, _ in self.measured_lines(width, limit)]

    def line_count(self, width, limit=FORM_LINES):
        return sum(1 for _ in self._lines(width, limit)) if limit > 0 else 0


def banner_lines(messages, max_width, max_lines, omitted, *, width, charge):
    def indicator():
        for label in (omitted, "More...", "..."):
            if width(label) <= max_width:
                return label
        return "+"

    out = []
    for msg in messages:
        if msg == omitted:
            msg = indicator()
        rows = Words(msg, width, charge).lines(max_width, max_lines - len(out) + 1)
        out.extend(rows)
        if len(out) > max_lines:
            return out[:max_lines - 1] + [indicator()]
    return out


def advance(fid, text, size, charge):
    """Meter character visits before measuring a run, never build strokes."""
    charge(len(text))
    return hershey.advance_width(fid, text, size)


def charge_strokes(fid, text, charge):
    """Debit metadata reads then all stroke geometry before allocating paths."""
    charge(len(text))
    charge(4 * hershey.stroke_work(fid, text))
