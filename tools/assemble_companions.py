#!/usr/bin/env python3
"""Write spec/transport.md and spec/quill.md from the study documents."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = "https://raw.githubusercontent.com/mattdrum/Scribe/main/quill/"

TRANSPORT = """\
# SCRIBE 1.0 draft — Part 2: PARTS transport

**Status:** SCRIBE 1.0 draft. The keywords MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 when capitalised. PARTS is independent of the drawing grammar: it carries any byte string. A SCRIBE message on a packet link is the **stream form** (no file magic).

The normative behaviour is the reference code in `scribe/scribe/transport/`. This part restates it. The historical prototype note is `scribe/scribe/transport/TRANSPORT_SPEC.md`.

"""

QUILL = """\
# SCRIBE 1.0 draft — Part 3: QUILL-HF and QUILL-V

**Status: design and feasibility. Not a waveform you can put on the air, and not a conformance test.** Nothing in this part has been built into a modem or measured on the air. SCRIBE does not depend on QUILL. A transmission of SCRIBE MAY use any other digital mode that can carry the bytes.

Where this part says "recommended", that is the target the study would build next. The MER figures are outputs of `quill/sim.py`, `quill/sim_fast.py` and `quill/vhf_calc.py`. They are not minimum requirements for an implementation. The study codec is an IRA LDPC, not the exact 5G NR base graphs named as the design choice.

The code lives in `quill/`, not in a path outside this repository.

"""


def main():
    transport = (ROOT / "scribe/scribe/transport/TRANSPORT_SPEC.md").read_text()
    # drop the one-line prototype status; the preface replaces it
    lines = transport.splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    while lines and not lines[0].strip():
        lines = lines[1:]
    (ROOT / "spec/transport.md").write_text(TRANSPORT + "\n".join(lines).lstrip() + "\n")

    quill = (ROOT / "quill/REPORT.md").read_text()
    quill = quill.replace("/workspace/vecrad_modem", "quill/")
    quill = quill.replace("](plot_", f"]({RAW}plot_")
    # the report's own title is a blockquote plus a heading; keep the body
    (ROOT / "spec/quill.md").write_text(QUILL + quill)
    print("wrote spec/transport.md and spec/quill.md")


if __name__ == "__main__":
    main()
