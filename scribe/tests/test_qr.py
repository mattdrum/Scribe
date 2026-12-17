"""scribe qr / qr-decode: byte-mode QR export of .sbrd files, smallest version per ECC level, multi-QR sequences."""
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from scribe import format as F, qr as Q
from scribe.format import decode

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = {
    "qsl_template": "samples/qsl_template.sbrd",
    "qrp_schematic": "samples/schematic/qrp_tx_schem_netlist.sbrd",
    "ham_map": "samples/p3/ham.sbrd",
    "tree_animation": "samples/p2/tree3d.sbrd",
}


def load(name):
    return (ROOT / SAMPLES[name]).read_bytes()


def scan(codes, scale=5):
    return Q.decode_images([Q.to_image(c, scale=scale) for c in codes])[0]


def test_byte_capacities_match_the_standard():
    # ISO/IEC 18004 byte-mode capacities
    assert Q.capacity(1, "L") == 17 and Q.capacity(10, "M") == 213 and Q.capacity(40, "L") == 2953
    assert Q.capacity(40, "M") == 2331 and Q.capacity(40, "Q") == 1663 and Q.capacity(40, "H") == 1273


@pytest.mark.parametrize("name", list(SAMPLES))
@pytest.mark.parametrize("ecc", list("LMQH"))
def test_round_trip_every_sample_every_ecc_level(name, ecc):
    data = load(name)
    codes, notes = Q.export(data, ecc)
    assert len(codes) == 1 and not notes
    back = scan(codes)
    assert back == F.as_file(data)                       # the QR carries the file form, magic included
    assert back[:8] == F.FILE_MAGIC
    # a decoder renders the scanned bytes exactly like the original
    a, b = decode(back), decode(data)
    assert [F.chunk_payload(c) for c in a] == [F.chunk_payload(c) for c in b]


@pytest.mark.parametrize("name", list(SAMPLES))
def test_version_is_the_smallest_that_fits_and_grows_with_ecc(name):
    data = F.as_file(load(name))
    v = Q.versions(data)
    assert v["L"] <= v["M"] <= v["Q"] <= v["H"]
    for e, ver in v.items():
        assert Q.capacity(ver, e) >= len(data) > Q.capacity(ver - 1, e) if ver > 1 else True


def test_default_ecc_level_is_m_and_stream_form_input_gets_the_magic():
    stream = F.as_stream(load("ham_map"))
    codes, _ = Q.export(stream)                          # default M
    assert codes[0].error == "M" and scan(codes)[:8] == F.FILE_MAGIC


def test_past_version_40_warns_and_builds_a_sequence_from_chunks():
    data = load("ham_map") * 0 + (ROOT / "samples/p3/sar.sbrd").read_bytes()          # 1956 B: too big for one code at Q
    with pytest.raises(Q.QrTooBig):
        Q.make(F.as_file(data), "Q")
    codes, notes = Q.export(data, "Q")
    assert len(codes) >= 2 and notes and "does not fit a single QR" in notes[0]
    assert all(c.version <= 40 for c in codes)
    assert scan(codes) == F.as_file(data)                # merged back byte for byte
    parts = Q.split_parts(data, "Q")
    assert Q.merge_parts(parts[::-1]) == F.as_file(data)         # scan order does not matter
    with pytest.raises(ValueError, match="duplicate QR part index"):
        Q.merge_parts(parts + parts[:1])
    # each part is a complete, renderable SCRIBE file on its own (partial picture, like a lost SSTV line)
    for p in parts:
        assert p[:8] == F.FILE_MAGIC
        d = decode(p)
        assert d.canvas["w"] == decode(data).canvas["w"]
    with pytest.raises(ValueError, match="missing QR part"):
        Q.merge_parts(parts[:1])


def test_sequence_respects_max_version_and_reports_what_cannot_be_split():
    big = (ROOT / "samples/xmas.sbrd").read_bytes()      # 889 B: picture + animation + audio chunks
    parts = Q.split_parts(big, "L", max_version=15)      # a v15 L code holds 520 B
    assert len(parts) == 3 and all(len(p) <= Q.capacity(15, "L") for p in parts)
    assert Q.merge_parts(parts) == F.as_file(big)
    with pytest.raises(Q.QrTooBig, match="smaller --chunk"):     # one 359 B draw chunk cannot fit a v10 code
        Q.split_parts(load("tree_animation"), "L", max_version=10)
    sar = (ROOT / "samples/p3/sar.sbrd").read_bytes()
    with pytest.raises(Q.QrTooBig, match="simplify"):    # a single 1.6 KB track record cannot be cut
        Q.export(sar, "H")


def test_parts_of_different_sets_do_not_mix():
    a = Q.split_parts((ROOT / "samples/p3/sar.sbrd").read_bytes(), "Q")
    b = Q.split_parts((ROOT / "samples/xmas.sbrd").read_bytes(), "L", max_version=15)
    with pytest.raises(ValueError, match="different sets"):
        Q.merge_parts([a[0], b[0]])


@pytest.mark.parametrize("nocrc", [False, True])
def test_oversized_records_chunk_is_cut_at_record_boundaries(nocrc):
    # records are independent ops, so an r chunk may be dealt over several codes
    from scribe.builder import Builder
    from scribe import maps
    b = Builder(100, 100)
    m = maps.MapBuilder(b)
    for i in range(60):
        m.waypoint(36.19 + i * 1e-3, -82.7, f"WP{i:02d}", "pin")
    doc = b.build(include=("H", "r"))
    if nocrc:
        doc.grammar, doc.nocrc = 2, True
    raw = F.encode(doc)
    parts = Q.split_parts(raw, "L", max_version=6)
    assert len(parts) > 1
    back = decode(Q.merge_parts(parts))
    assert sum(len([o for o in c.ops if o[0] == "WPT"]) for c in back if c.type == "r") == 60


def test_scanning_the_qsl_card_with_the_rig_qr_on_it():
    card = ROOT / "samples/qr/qsl_card_with_rig_qr.png"
    if not card.exists():
        pytest.skip("run tools/make_qr_samples.py first")
    got, _ = Q.decode_images([Image.open(card)])
    assert got == F.as_file(load("qrp_schematic"))
    assert decode(got).canvas["w"] > 0


def test_garbage_image_is_reported_not_crashed():
    with pytest.raises(ValueError, match="no QR code"):
        Q.decode_images([Image.new("RGB", (200, 200), "white")])


@pytest.mark.parametrize("entry", [Q.decode_image, lambda img: Q.decode_images([img])])
@pytest.mark.parametrize("size", [(11, 10), (0, 1)])
def test_public_scan_checks_dimensions_before_copy(monkeypatch, entry, size):
    monkeypatch.setattr(Q.raster, "MAX_PIXELS", 100)

    class HeaderOnly:
        def convert(self, _mode):
            pytest.fail("image pixels were accessed before checking header dimensions")

    img = HeaderOnly()
    img.size = size
    with pytest.raises(ValueError, match="pixel or side limit"):
        entry(img)


def test_scan_admits_exact_limit_without_allocating_oversize_retries(monkeypatch):
    monkeypatch.setattr(Q.raster, "MAX_PIXELS", 100)
    seen = []

    class HeaderOnly:
        size = (10, 10)

        def convert(self, _mode):
            pytest.fail("retry variants would exceed the pixel limit")

    def accept(img):
        seen.append(img)
        return [b"read"]

    monkeypatch.setattr(Q, "BACKENDS", (("test", accept),))
    img = HeaderOnly()
    assert Q.decode_image(img) == ([b"read"], "test")
    assert seen == [img]


def run(*args, cwd=ROOT):
    return subprocess.run([sys.executable, "scribe.py", *args], cwd=cwd, capture_output=True, text=True)


def test_cli_table_encode_scan_and_sequence(tmp_path):
    src = ROOT / SAMPLES["qrp_schematic"]
    r = run("qr", str(src))
    assert r.returncode == 0 and "ECC M: QR version 12" in r.stdout and "ECC H: QR version 17" in r.stdout
    png = tmp_path / "rig.png"
    r = run("qr", str(src), str(png), "--ecc", "Q")
    assert r.returncode == 0 and "version 15, ECC Q" in r.stdout
    out = tmp_path / "rig_back.sbrd"
    r = run("qr-decode", str(png), str(out))
    assert r.returncode == 0 and out.read_bytes() == F.as_file(src.read_bytes())
    # a sequence
    r = run("qr", "samples/p3/sar.sbrd", str(tmp_path / "sar.png"), "--ecc", "Q")
    assert r.returncode == 0 and "WARNING" in r.stderr and (tmp_path / "sar-1of2.png").exists()
    r = run("qr-decode", str(tmp_path / "sar-*.png"), str(tmp_path / "sar_back.sbrd"))
    assert r.returncode == 0 and (tmp_path / "sar_back.sbrd").read_bytes() == (ROOT / "samples/p3/sar.sbrd").read_bytes()
    r = run("qr", "samples/p3/sar.sbrd", str(tmp_path / "x.png"), "--ecc", "H")
    assert r.returncode != 0 and "cannot make QR codes" in r.stderr


def test_qr_part_marker_crc_is_checked_before_index(monkeypatch):
    parts = Q.split_parts(load("ham_map"), "M")
    head, chunks, _ = Q._split(F.as_stream(parts[0]))
    # Simulate an ordinary bad scan changing one bit of the marker CRC.
    marker = chunks[0][1]
    damaged = marker[:-1] + bytes([marker[-1] ^ 1])
    scanned = F.FILE_MAGIC + head + damaged + b"".join(raw for _, raw in chunks[1:])

    def unexpected_index_check(*_args):
        pytest.fail("unchecked QR marker reached index/count validation")

    monkeypatch.setattr(Q.guard, "check_index", unexpected_index_check)
    with pytest.raises(ValueError, match="invalid QR part 'q' chunk CRC"):
        Q.merge_parts([scanned])


def test_qr_merge_checks_every_crc_valid_canvas():
    from scribe.builder import Builder

    def canvas(width):
        return next(raw for kind, raw in Q._split(F.as_stream(F.encode(Builder(width, 100).build())))[1] if kind == "H")

    head, _, _ = Q._split(F.as_stream(F.encode(F.Doc())))
    first = F.FILE_MAGIC + head + Q._part_chunk(1, 2, 0) + canvas(100)
    second = F.FILE_MAGIC + head + Q._part_chunk(2, 2, 0) + canvas(100)
    assert Q.merge_parts([second, first]) == F.FILE_MAGIC + head + canvas(100)
    for inconsistent in (second + canvas(101), second[:-len(canvas(100))] + canvas(101)):
        with pytest.raises(ValueError, match="inconsistent QR canvas"):
            Q.merge_parts([first, inconsistent])


def test_qr_scan_does_not_hide_duplicate_part_indices(monkeypatch):
    part = Q.split_parts(load("ham_map"), "M")[0]
    monkeypatch.setattr(Q, "decode_image", lambda _image: ([part, part], "test"))
    with pytest.raises(ValueError, match="duplicate QR part index"):
        Q.decode_images([None])
