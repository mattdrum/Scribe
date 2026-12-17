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
    for index, value in enumerate(islice(messages, MAX_MESSAGES + 1)):
        # Duplicate notices also consume one of the bounded input visits.
        if index == MAX_MESSAGES:
            notices[MAX_MESSAGES - 1:] = [OMITTED]
            break
        if not value:
            continue
        text = clip_message(value)
        if text in seen:
            continue
        seen.add(text)
        notices.append(text)
    return notices


def wrap_banner(messages, max_width, *, width, charge):
    """Keep diagnostic policy here; share word layout with forms and captions."""
    from .textlayout import banner_lines
    return banner_lines(messages, max_width, MAX_BANNER_LINES, OMITTED, width=width, charge=charge)
