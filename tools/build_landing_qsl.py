#!/usr/bin/env python3
"""Rebuild the first-visit QSL without changing the canonical conformance QSL."""
import argparse
from pathlib import Path

from scribe.builder import Builder
from scribe.format import encode, to_grammar2
from samples_gen import draw_qsl, qsl_fields

OUTPUT = Path(__file__).resolve().parents[1] / "web/samples/landing-qsl.sbrd"


def landing_qsl():
    card = Builder(640, 512)
    fields = qsl_fields()
    fields[0] = "K2XYZ"
    draw_qsl(card, card, fields, call="W1AW", name=None, qth="Newington, CT FN31")
    return encode(to_grammar2(card.build(include=("H", "S", "D", "A"))), compress="robust", file=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    wire = landing_qsl()
    if args.check:
        if OUTPUT.read_bytes() != wire:
            parser.error("outdated landing QSL; rerun tools/build_landing_qsl.py")
    else:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_bytes(wire)
    print(f"{OUTPUT.name}: {len(wire)} bytes")


if __name__ == "__main__":
    main()
