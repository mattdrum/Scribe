"""One legacy CHART sheet in both grammars and a standalone bar export."""

import hashlib
import json
from pathlib import Path

from scribe import format as F
from scribe.svgio import to_svg

SAMPLES = json.loads((Path(__file__).resolve().parents[2] / "conformance/app/chart-cards.json").read_text())


def test_chart_cards():
    assert [case["name"] for case in SAMPLES] == ["classic-g1", "classic-g2", "daily-reports"]
    for case in SAMPLES:
        wire = bytes.fromhex(case["hex"])
        assert len(wire) == case["bytes"]
        doc = F.decode(wire, policy="reject")
        assert not doc.undecodable and not doc.warnings
        assert F.encode(doc, file=True) == wire
        svg = to_svg(doc, hershey_paths=True)
        assert hashlib.sha256(svg.encode()).hexdigest() == case["python_svg"]
        ops = [op for c in doc for op in c.ops]
        charts = [(op[4], op[5]) for op in ops if op[0] == "CHART"]
        datasets = [op for op in ops if op[0] == "DATASET"]
        if case["name"].startswith("classic"):
            assert case["name"] == f"classic-g{getattr(doc, 'grammar', 1)}"
            assert charts == [(7, style) for style in (0, 1, 2, 16, 17, 18)]
            assert len(datasets) == 1 and datasets[0][1] == 7
            assert dict(datasets[0][2])[10] == -1  # YEXP
        else:
            assert not charts and not datasets
            bars = [op for op in ops if op[0] == "RECT"]
            assert len(bars) == 22
            assert bars[16][3] == max(op[3] for op in bars)
            assert ("COLOR", 48, 21, 125, 129) in ops
            assert [op[2] for op in ops if op[0] == "TEXT"] == [
                "Daily satellite reports (example)", "0", "10", "20", "30", "29 reports, Nov. 27",
                "Nov 11", "Nov 15", "Nov 19", "Nov 23", "Dec 2", "Nov 27", "Peak day",
            ]


def test_unknown_chart_frame_skips_only_its_bounded_body():
    case = json.loads((Path(__file__).resolve().parents[2] / "conformance/app/chart-skip.json").read_text())
    classic = next(c for c in SAMPLES if c["name"] == case["fallback"])
    original = bytes.fromhex(classic["hex"])
    source = F.decode(original, policy="reject")
    # Put a deliberately opaque two-byte-length frame after the first plot.
    # No template ID, revision, mask or CHARTX encoder is assigned here.
    drawing, first = F.W(2), F.W(2)
    F.encode_ops(source[0].ops, drawing)
    F.encode_ops(source[0].ops[:1], first)
    payload = bytes(drawing.b)
    frame = b"\xd4\x80\x01" + b"Review only. No registered CHARTX body.".ljust(128)
    cut = len(first.b)
    expected = original.replace(F._frame("D", payload), F._frame("D", payload[:cut] + frame + payload[cut:]))
    wire = bytes.fromhex(case["hex"])
    assert wire == expected and len(wire) == case["bytes"]
    for policy in ("reject", "best-effort"):
        doc = F.decode(wire, policy=policy)
        assert list(doc.warnings) == [case["notice"]]
        assert not doc.undecodable
        assert F.encode(doc, file=True) == original
