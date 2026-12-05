"""Small, work-admitted presentation of received diagnostics."""
from itertools import islice

SAMPLE_OPS = 12
MAX_MESSAGES = 16
MAX_MESSAGE_CHARS = 256      # at most 1024 UTF-8 bytes per retained message
MAX_BANNER_LINES = 8
OMITTED = "Additional warnings omitted."


class SkippedOps:
    """Keep a bounded sample and count the rest without retaining each code."""

    def __init__(self):
        self.sample = []
        self.count = 0

    def append(self, code):
        self.count += 1
        if len(self.sample) < SAMPLE_OPS:
            self.sample.append(code)

    def message(self):
        codes = ", ".join(f"0x{code:02x}" for code in self.sample)
        omitted = self.count - len(self.sample)
        if omitted:
            codes += f", and {omitted} more"
        return f"Skipped {self.count} unknown op(s) ({codes}) from a newer core version."


def clip_message(text):
    return text if len(text) <= MAX_MESSAGE_CHARS else text[:MAX_MESSAGE_CHARS - 1] + "…"


def bounded_messages(messages):
    notices = []
    seen = set()
    for value in islice(messages, MAX_MESSAGES + 1):
        if not value:
            continue
        text = clip_message(value)
        if text in seen:
            continue
        if len(notices) == MAX_MESSAGES:
            notices[-1] = OMITTED
            break
        seen.add(text)
        notices.append(text)
    return notices


def wrap_banner(messages, max_width, *, width, charge):
    """Measure each word once; keep a fixed number of displayed lines."""
    out = []
    space = width(" ")
    for msg in messages:
        charge(len(msg) + 1)
        words = msg.split()
        line, used = [], 0.0
        for word in words:
            w = width(word)
            if line and used + space + w > max_width:
                out.append(" ".join(line))
                if len(out) == MAX_BANNER_LINES:
                    out[-1] = OMITTED
                    return out
                line, used = [], 0.0
            used += (space if line else 0.0) + w
            line.append(word)
        if line:
            out.append(" ".join(line))
        if len(out) == MAX_BANNER_LINES:
            # No further iteration or word-layout work for this banner.
            return out
    return out
