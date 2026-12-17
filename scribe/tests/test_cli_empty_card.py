import subprocess
import sys
from pathlib import Path

import pytest

from scribe import format as F, tplref


SCRIBE_DIR = Path(__file__).resolve().parents[1]


def cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "scribe", *args], cwd=SCRIBE_DIR,
        capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize("raw", [b"", F.FILE_MAGIC, F.FILE_MAGIC + b"\xff"], ids=[
    "zero", "magic-only", "undecodable",
])
@pytest.mark.parametrize(("command", "suffix", "status"), [
    ("info", None, 0), ("dump", None, 0), ("render", ".png", 0),
    ("svg", ".svg", 0), ("disasm", ".scribe-asm", 0),
    ("qr", None, 1), ("qr", ".png", 1), ("pack", ".sbrd", 1),
])
def test_empty_open(tmp_path, raw, command, suffix, status):
    source = tmp_path / "in.sbrd"
    source.write_bytes(raw)
    output = tmp_path / ("out" + suffix) if suffix else None
    result = cli(command, source, *([output] if output else []))
    assert (result.returncode, result.stdout, result.stderr) == (status, "empty card\n", "")
    assert list(tmp_path.iterdir()) == [source]


@pytest.mark.parametrize("kind", ["blank", "template", "partial"])
def test_recoverable_open(tmp_path, kind):
    doc = F.Doc()
    doc.grammar = 2
    if kind == "template":
        doc.append(tplref.chunk(tplref.TplRef(template=7)))
    else:
        doc.canvas = dict(w=80, h=60, bg=0, ops=[])
    if kind == "partial":
        doc.append(F.Chunk("D", ops=[("CIRCLE", (30, 30), 10)]))
    complete = F.encode(doc, file=True)
    raw = complete + b"D\x7f" if kind == "partial" else complete
    source = tmp_path / "in.sbrd"
    source.write_bytes(raw)

    for command in ("info", "dump"):
        result = cli(command, source)
        assert result.returncode == 0, result.stderr
        assert "empty card" not in result.stdout
        assert "Traceback" not in result.stderr
        if kind == "partial" and command == "dump":
            assert "CIRCLE" in result.stdout
            assert "error" in result.stdout

    for command, suffix in [
        ("render", ".png"), ("svg", ".svg"), ("disasm", ".scribe-asm"),
        ("qr", ".png"), ("pack", ".sbrd"),
    ]:
        output = tmp_path / (command + suffix)
        result = cli(command, source, output)
        assert result.returncode == 0, result.stderr
        assert output.stat().st_size > 0
        assert "empty card" not in result.stdout
        assert "Traceback" not in result.stderr
        if command == "pack":
            packed = F.decode(output.read_bytes())
            original = F.decode(complete)
            assert packed == original
            assert getattr(packed, "canvas", None) == getattr(original, "canvas", None)
        if command == "qr" and kind != "partial":
            scanned = tmp_path / "scanned.sbrd"
            result = cli("qr-decode", output, scanned)
            assert result.returncode == 0, result.stderr
            assert scanned.read_bytes() == raw

    result = cli("id", source)
    if kind == "partial":
        assert result.returncode == 1
        assert "no complete SCRIBE-ID1:" in result.stderr
        assert "Traceback" not in result.stderr
    else:
        assert result.returncode == 0, result.stderr


def test_partially_supported_card_keeps_strict_validation(tmp_path):
    doc = F.Doc([F.Chunk("H", w=80, h=60)])
    doc.caps = 1 << 31
    source = tmp_path / "in.sbrd"
    source.write_bytes(F.encode(doc, file=True))

    result = cli("info", source)
    assert result.returncode == 0
    assert "REJECT: unknown capability bits" in result.stdout
    for command, suffix in [("render", ".png"), ("svg", ".svg")]:
        output = tmp_path / ("out" + suffix)
        result = cli(command, source, output)
        assert result.returncode == 1
        assert result.stderr.startswith("rejected: unknown capability bits")
        assert "Traceback" not in result.stderr
        assert not output.exists()

    result = cli("render", source, tmp_path / "out.png", "--best-effort")
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "out.png").stat().st_size > 0
