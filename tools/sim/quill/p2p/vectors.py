"""Verify proposal-only setup, downgrade and timing examples without a transmitter."""

import json
from math import ceil
from pathlib import Path
from turns import DURATION, FEEDBACK, GUARD, Ladder, SETUP, SIZE

PATH = (
    Path(__file__).resolve().parents[4] / "conformance/proposals/quill-p2p-session.json"
)


def offer(text):
    fields = text.split()
    if (
        len(fields) != 6
        or fields[0] != "QP?"
        or fields[1] != "1"
        or fields[2] != "compact112"
    ):
        return None
    _, _, _, nonce, mask, ceiling = fields
    if len(nonce) != 8 or any(c not in "0123456789ABCDEF" for c in nonce):
        return None
    if mask not in ("1", "3", "7") or ceiling not in ("300", "2200", "2800"):
        return None
    return nonce, int(mask), int(ceiling)


def verify(v):
    for r in v["setup"]:
        parsed = offer(r["offer"])
        expected = None
        if parsed and r["receive_version"] == 1:
            nonce, mask, ceiling = parsed
            shared = mask & r["local_mask"]
            allowed = 1 if ceiling < 2200 else (3 if ceiling < 2800 else 7)
            shared &= allowed
            if shared & 1:
                expected = f"QP! 1 compact112 {nonce} {shared} {ceiling}"
        assert expected == r["accept"]
    for r in v["replies"]:
        # Only the intersection explicitly offered and accepted may change a session.
        nonce, mask, cap = offer(r["offer"])
        words = r["reply"].split()
        valid = (
            len(words) == 6
            and words[:3] == ["QP!", "1", "compact112"]
            and words[3] == nonce
            and words[4] in ("1", "3", "7")
            and not (int(words[4]) & ~mask)
            and words[5] == str(cap)
        )
        assert valid == r["establish"]
    for r in v["rates"]:
        ladder = Ladder()
        seen = []
        for report in r["reports"]:
            ladder.observe(report)
            seen.append(ladder.level)
        assert seen == r["levels"]
    assert SETUP == v["setup_seconds"]
    for r in v["timing"]:
        level = r["level"]
        n = ceil(r["bytes"] / SIZE[level])
        grants = n if level == 0 else ceil(n / 16)
        assert (
            round(n * DURATION[level] + grants * (2 * GUARD + FEEDBACK), 3)
            == r["seconds"]
        )


if __name__ == "__main__":
    verify(json.loads(PATH.read_text()))
    print("P2P proposal vectors verified")
