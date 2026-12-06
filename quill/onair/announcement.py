"""Testing-mode settings, audible trailer and optional decoder-visible ID field."""

import csv
from dataclasses import dataclass
from html import escape
from functools import lru_cache
import re

import numpy as np
from quill.modem import announce
from quill.modem.lanes import CENTERS, modulate
from . import audio

MORSE = {
    **audio.MORSE,
    ".": ".-.-.-",
    ",": "--..--",
    "?": "..--..",
    "=": "-...-",
    ":": "---...",
    "+": ".-.-.",
    "@": ".--.-.",
    "'": ".----.",
    "(": "-.--.",
    ")": "-.--.-",
    "!": "-.-.--",
    "-": "-....-",
}


@dataclass
class Settings:
    testing: bool = False
    enabled: bool = False
    text: str = announce.DEFAULT
    wpm: int = 20

    def configure(self, enabled, text, wpm, call):
        if not self.testing:
            raise ValueError("select Testing mode first")
        announce.line(call, text)
        if not 12 <= wpm <= 35:
            raise ValueError("choose 12–35 WPM")
        self.enabled, self.text, self.wpm = enabled, text, wpm

    def trailer(self, call, lane):
        if not self.testing or not self.enabled:
            return None
        return render(call, lane, self.text, self.wpm)


def fields(line, wpm):
    unit = 1.2 / wpm
    for wi, word in enumerate(line.split()):
        if wi:
            yield False, 7 * unit
        for ci, letter in enumerate(word):
            if ci:
                yield False, 3 * unit
            for mi, symbol in enumerate(MORSE[letter]):
                if mi:
                    yield False, unit
                yield True, unit if symbol == "." else 3 * unit


@lru_cache(maxsize=16)
def render(call, lane, text, wpm):
    frequency = 1500 + CENTERS[lane]
    packet = announce.pack(call, text)
    base = modulate(packet, len(packet))
    carrier = (
        base * np.exp(2j * np.pi * frequency * np.arange(len(base)) / audio.RATE)
    ).real
    cw = [
        (
            0.5 * audio.tone(frequency, span)
            if keyed
            else np.zeros(round(span * audio.RATE))
        )
        for keyed, span in fields(announce.line(call, text), wpm)
    ]
    # One key-down. Leave seven Morse units between the ordinary call and DE.
    return np.concatenate(
        [
            np.zeros(round(7 * 1.2 / wpm * audio.RATE)),
            *cw,
            np.zeros(audio.RATE // 5),
            carrier / max(abs(carrier)),
        ]
    )


def display(line, *, html=False):
    # A terminal can only receive escape codes constructed here. Received text
    # was already checked by the wire parser. Keep URL paths unambiguous.
    def link(match):
        token = match[0]
        address = token.removeprefix("HTTPS://")
        host, slash, path = address.partition("/")
        url = "https://" + host.lower() + slash + path
        if address == "GITHUB.COM/MATTDRUM/SCRIBE":
            url = "https://github.com/mattdrum/Scribe"
        if html:
            return f'<a href="{escape(url, quote=True)}">{escape(token)}</a>'
        return "\x1b]8;;" + url + "\x1b\\" + token + "\x1b]8;;\x1b\\"

    return re.sub(
        r"(?<!\S)(?:HTTPS://)?(?:[A-Z0-9](?:[A-Z0-9-]*[A-Z0-9])?\.)+[A-Z]{2,}(?:/[A-Z0-9./-]*)?(?!\S)",
        link,
        escape(line) if html else line,
    )


def read_log(path, out):
    """A local, inert HTML view for a physical console without clickable links."""
    print(
        '<!doctype html><meta charset="utf-8"><title>QUILL received station IDs</title>',
        file=out,
    )
    print("<h1>Received station IDs</h1><ul>", file=out)
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            if row["event"] == "rx-announcement":
                print(
                    f'<li><time>{escape(row["utc"])}</time> {display(row["state"], html=True)}</li>',
                    file=out,
                )
    print("</ul>", file=out)
