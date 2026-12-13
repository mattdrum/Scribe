"""End-to-end regression cases for the archived converter."""
import json
import os
from pathlib import Path
import subprocess
import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import pytest

from scribe import format as F, records, refs
from scribe.render import render_png

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/migrate-0.1-to-0.2"
H = F.Chunk("H", w=48, h=32, bg=1)
D = F.Chunk("D", ops=[("FILL", 4), ("RECT", (1, 2), 12, 8)])


def cli(program, *args):
    python = os.environ.get("SCRIBE_PYTHON", sys.executable)
    return subprocess.run([python, TOOL / program, *args], capture_output=True, text=True, cwd=ROOT)


def signed(key, chunks=(H, D)):
    prefix = F.encode(F.Doc(chunks))
    op = records.sign_stream(prefix, key, "K2XYZ", full_key=True)
    return F.as_file(prefix + F.frame_chunk(F.Chunk("r", ops=[op])))


def test_convert_batch(tmp_path):
    src, out = tmp_path / "alpha", tmp_path / "converted"
    src.mkdir()
    parent = F.encode(F.Doc([H, D]), file=True)
    child = F.encode(F.Doc([H, refs.ref_chunk([refs.Ref("reply", refs.message_id(parent, 6))])]))
    t = F.Chunk("T", tid=7, w=48, h=32, bg=1, ops=[("FONT", 0), ("TSIZE", 8), ("FIELD", (0, 16), 0)])
    meta = records.kv(records.META, TITLE="A card", AUTHOR="K2XYZ", CREATED=2345, LANG="en")
    kept = records.kv(records.META, AUTHOR="K2XYZ 🌙")
    demo = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    for name, wire in {
        "parent": parent, "child": child, "template": F.encode([t]),
        "fill": F.encode([F.Chunk("F", tid=7, tcrc=F.template_crc(t), values=["FN31pr"])]),
        "meta": F.encode([H, F.Chunk("r", ops=[("META", meta)])]),
        "kept": F.encode([H, F.Chunk("r", ops=[("META", kept)])]), "demo": signed(demo),
    }.items():
        (src / f"{name}.sbrd").write_bytes(wire)
    report = tmp_path / "report.json"
    run = cli("migrate.py", src, "--out", out, "--report", report)
    assert run.returncode == 0, run.stdout + run.stderr
    result = json.loads(report.read_text())
    assert result["counts"]["pass"] == 7
    assert result["meta_kept"] == {"AUTHOR": 1}

    def wire(name):
        return (out / f"{name}.sbrd").read_bytes()

    plain = F.decode(wire("parent"))
    assert (plain.grammar, plain.form, plain.nocrc) == (2, "file", False)
    assert render_png(plain).get_height() == H.h
    assert F.decode(wire("child")).form == "stream"
    assert refs.refs_of(F.decode(wire("child")))[0].id == refs.message_id(wire("parent"), 6)
    fill, template = F.decode(wire("fill"))[0], F.decode(wire("template"))[0]
    assert fill.values == ["FN31pr"]
    assert fill.tcrc == template.received_tcrc != F.template_crc(t)
    doc = F.decode(wire("meta"))
    assert doc.msg == {"from": "K2XYZ", "subject": "A card", "time": 2345}
    assert doc[0].ops == [("META", records.kv(records.META, LANG="en"))]
    assert F.decode(wire("kept"))[0].ops == [("META", kept)]
    check_signed(wire("demo"), demo)


def check_signed(wire, key):
    r = F.R(F.as_stream(wire))
    F.read_header(r, F.Doc())
    while r.more():
        start = r.p
        typ = r.u8() & 127
        r.raw(r.u())
        r.raw(2)
        if typ == ord("r"):
            op = F.decode(wire)[-1].ops[0]
            assert op[:3] == ("SIG", 1, "K2XYZ")
            key.public_key().verify(op[4], r.b[:start])
            return
    pytest.fail("missing signature")


def test_record_selector_follows_log_across_chunks(tmp_path):
    title = ("META", records.kv(records.META, TITLE="Logbook"))
    logs = [("QSO", records.kv(records.QSO, CALL=call)) for call in ("K2XYZ", "W1AW")]
    parent = F.encode([H, F.Chunk("r", ops=[title]), F.Chunk("r", ops=logs)])
    old_id = refs.message_id(parent)
    # Non-minimal first index, non-minimal count, and an opaque trailing byte.
    def entries(parent_id, selector):
        flags = (refs.REL["supersede"] << 5) | 2
        return bytes([flags]) + parent_id + selector + refs.encode_entries([refs.Ref("reply", parent_id)])

    child_refs = entries(old_id, bytes([6, refs.K_REC, 0x81, 0, 0x81, 0, 0xfe]))
    (tmp_path / "child.sbrd").write_bytes(F.encode([H, F.Chunk("p", data=child_refs)]))
    (tmp_path / "parent.sbrd").write_bytes(parent)
    out, report = tmp_path / "out", tmp_path / "report.json"
    run = cli("migrate.py", tmp_path, "--out", out, "--report", report)
    assert run.returncode == 0, run.stdout + run.stderr
    converted = (out / "parent.sbrd").read_bytes()
    child = F.decode((out / "child.sbrd").read_bytes())
    new_id = refs.message_id(converted)
    assert child[0].data == entries(new_id, bytes([5, refs.K_REC, 0, 0x81, 0, 0xfe]))
    first, count = refs.refs_of(child)[0].target.a
    selected = refs._flat(F.decode(converted), "r")[first:first + count]
    assert [c.ops[i] for c, i in selected] == [logs[0]]
    assert json.loads(report.read_text())["cards"][str(tmp_path / "child.sbrd")]["record_selectors_remapped"] == 1


@pytest.mark.parametrize(("fields", "reason"), [
    ({"TITLE": "Logbook"}, "removed META"),
    ({"TITLE": "Logbook", "LANG": "en"}, "selects different ops"),
])
def test_record_selector_over_migrated_meta_fails(tmp_path, fields, reason):
    parent = F.encode([H, F.Chunk("r", ops=[("META", records.kv(records.META, **fields))])])
    ref = refs.make_ref(parent, "reply", target=refs.sel_records(0))
    child = tmp_path / "child.sbrd"
    child.write_bytes(F.encode([H, refs.ref_chunk([ref])]))
    (tmp_path / "parent.sbrd").write_bytes(parent)
    out, report = tmp_path / "out", tmp_path / "report.json"
    run = cli("migrate.py", tmp_path, "--out", out, "--report", report)
    assert run.returncode == 1
    row = json.loads(report.read_text())["cards"][str(child)]
    assert row["status"] == "fail" and reason in row["reason"]
    assert (out / "parent.sbrd").exists() and not (out / child.name).exists()


def test_unaffected_record_selector_keeps_bytes(tmp_path):
    ops = [("QSO", records.kv(records.QSO, CALL="W1AW")), ("META", records.kv(records.META, TITLE="Logbook"))]
    parent = F.encode([H, F.Chunk("r", ops=ops)])
    old_id = refs.message_id(parent)
    # Preserve extended relation, origin, length and index encodings across the ID rewrite.
    prefix = bytes([(refs.REL_EXT << 5) | 6, 0x80, 0])
    suffix = b"\x84\x00W1AW\x84\x00" + bytes([refs.K_REC, 0x80, 0, 1])
    (tmp_path / "parent.sbrd").write_bytes(parent)
    (tmp_path / "child.sbrd").write_bytes(F.encode([H, F.Chunk("p", data=prefix + old_id + suffix)]))
    out, report = tmp_path / "out", tmp_path / "report.json"
    run = cli("migrate.py", tmp_path, "--out", out, "--report", report)
    assert run.returncode == 0, run.stdout + run.stderr
    new_id = refs.message_id((out / "parent.sbrd").read_bytes())
    assert F.decode((out / "child.sbrd").read_bytes())[0].data == prefix + new_id + suffix
    assert json.loads(report.read_text())["cards"][str(tmp_path / "child.sbrd")]["record_selectors_remapped"] == 0


@pytest.mark.parametrize("pem", [False, True])
def test_owner_resign(tmp_path, pem):
    key = Ed25519PrivateKey.generate()
    src, private, out = tmp_path / "owner.sbrd", tmp_path / "key", tmp_path / "out"
    original = signed(key)
    src.write_bytes(original)
    private.write_bytes(Ed25519PrivateKey.generate().private_bytes_raw())
    run = cli("resign.py", "--key", private, src, "--out", out)
    assert run.returncode != 0 and "does not match" in run.stdout
    assert not out.exists()
    if pem:
        private.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                              serialization.NoEncryption()))
    else:
        private.write_bytes(key.private_bytes_raw())
    run = cli("resign.py", "--key", private, src, "--out", out)
    assert run.returncode == 0, run.stdout + run.stderr
    check_signed((out / src.name).read_bytes(), key)
    assert src.read_bytes() == original


def linked_cards():
    meta = ("META", records.kv(records.META, TITLE="Logbook"))
    parent = F.encode([H, F.Chunk("r", ops=[meta])])
    template = F.Chunk("T", tid=7, w=48, h=32, bg=1,
                       ops=[("FONT", 0), ("TSIZE", 8), ("FIELD", (0, 16), 0)])
    fill = F.Chunk("F", tid=7, tcrc=F.template_crc(template), values=["W1AW"])
    return parent, F.encode([template]), fill


def check_links(child, parent, template):
    doc = F.decode(child)
    assert refs.refs_of(doc)[0].id == refs.message_id(parent)
    fill = next(c for c in doc if c.type == "F")
    assert fill.tcrc == F.decode(template)[0].received_tcrc


def test_resign_with_unsigned_dependencies(tmp_path):
    parent, template, fill = linked_cards()
    key = Ed25519PrivateKey.generate()
    private = tmp_path / "key"
    private.write_bytes(key.private_bytes_raw())
    child = signed(key, [H, refs.ref_chunk([refs.make_ref(parent, "reply")]), fill])
    paths = [tmp_path / f"{name}.sbrd" for name in ("child", "parent", "template")]
    for path, raw in zip(paths, (child, parent, template), strict=True):
        path.write_bytes(raw)
    out = tmp_path / "out"
    run = cli("resign.py", "--key", private, *paths, "--out", out)
    assert run.returncode == 0, run.stdout + run.stderr
    child, parent, template = [(out / p.name).read_bytes() for p in paths]
    check_signed(child, key)
    check_links(child, parent, template)
    for wire in (parent, template):
        doc = F.decode(wire)
        assert doc.grammar == 2
        assert not any(op[0] == "SIG" for c in doc for op in c.ops)


@pytest.mark.parametrize("child_status", ["pass", "fail", "needs-owner-resign", "skip-invalid"])
def test_in_place_dependency_groups(tmp_path, child_status):
    if child_status == 'needs-owner-resign':
        pytest.importorskip('cairosvg')  # the owner card's signature-badge raster check needs it
    parent, template, fill = linked_cards()
    target = refs.sel_records(0) if child_status == "fail" else None
    chunks = [H, refs.ref_chunk([refs.make_ref(parent, "reply", target=target)]), fill]
    child = (signed(Ed25519PrivateKey.generate(), chunks) if child_status == "needs-owner-resign"
             else F.encode(chunks))
    if child_status == "skip-invalid":
        child += b"D"  # Incomplete trailing frame after both dependency links.
    originals = {"child": child, "parent": parent, "template": template, "independent": F.encode([H, D])}
    paths = {name: tmp_path / f"{name}.sbrd" for name in originals}
    for name, path in paths.items():
        path.write_bytes(originals[name])
    report = tmp_path / "report.json"
    run = cli("migrate.py", tmp_path, "--in-place", "--report", report)
    assert run.returncode == int(child_status == "fail"), run.stdout + run.stderr
    result = json.loads(report.read_text())
    assert result["cards"][str(paths["child"])]["status"] == child_status
    assert F.decode(paths["independent"].read_bytes()).grammar == 2
    if child_status == "pass":
        assert result["counts"]["pass"] == 4 and result["counts"]["held"] == 0
        assert all(F.decode(path.read_bytes()).grammar == 2 for path in paths.values())
        check_links(*(paths[k].read_bytes() for k in ("child", "parent", "template")))
    else:
        assert result["counts"]["held"] == 2 and result["counts"]["pass"] == 1
        for name in ("child", "parent", "template"):
            assert paths[name].read_bytes() == originals[name]
        for name in ("parent", "template"):
            row = result["cards"][str(paths[name])]
            assert row["status"] == "held"
            assert any(str(paths["child"]) in note for note in row["notes"])


def test_dry_run(tmp_path):
    sample = ROOT / "scribe/samples/qsl.sbrd"
    schematic = ROOT / "scribe/samples/schematic/opamp_filter_schem_netlist.sbrd"

    def snapshot():
        names = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others",
                                         "--exclude-standard"], cwd=ROOT)
        paths = {ROOT / os.fsdecode(name) for name in names.split(b"\0") if name}
        paths.update(p for base in (ROOT / "scribe", TOOL, ROOT / "app/core/target")
                     for p in base.rglob("*") if p.is_file())
        return {p: p.lstat().st_mtime_ns for p in paths}

    before = snapshot()
    run = cli("migrate.py", sample, schematic, "--report", tmp_path / "report.json")
    assert run.returncode == 0, run.stdout + run.stderr
    assert snapshot() == before
    run = cli("migrate.py", sample, "--out", ROOT)
    assert run.returncode != 0 and "requires --in-place" in run.stderr


def test_in_place_preserves_owner_and_failed_inputs(tmp_path):
    pytest.importorskip("cairosvg")  # the owner card's signature-badge raster check needs it
    src, out = tmp_path / "src", tmp_path / "out"
    src.mkdir()
    owner, damaged, plain = [src / (n + ".sbrd") for n in ("owner", "damaged", "plain")]
    original = signed(Ed25519PrivateKey.generate())
    owner.write_bytes(original)
    reply = src / "reply.sbrd"
    reply_bytes = F.encode([H, refs.ref_chunk([refs.make_ref(original, "reply")])])
    reply.write_bytes(reply_bytes)
    # Valid CRC but a different signed prefix. Never re-sign it with the demo key.
    demo = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    sig = F.decode(signed(demo))[-1]
    bad = F.encode(F.Doc([H])) + F.frame_chunk(sig)
    damaged.write_bytes(bad)
    plain.write_bytes(F.encode(F.Doc([H, D])))
    report = tmp_path / "report.json"
    run = cli("migrate.py", src, "--in-place", "--report", report)
    assert run.returncode == 1
    result = json.loads(report.read_text())
    assert result["counts"]["needs-owner-resign"] == result["counts"]["fail"] == result["counts"]["pass"] == 1
    assert result["counts"]["held"] == 1
    assert result["cards"][str(reply)]["status"] == "held"
    assert reply.read_bytes() == reply_bytes
    assert F.decode(plain.read_bytes()).grammar == 2
    assert damaged.read_bytes() == bad
    assert owner.read_bytes() == original
    run = cli("migrate.py", owner, plain, "--out", out, "--report", report)
    assert run.returncode == 0, run.stdout + run.stderr
    assert json.loads(report.read_text())["counts"]["already-0.2"] == 1
    assert not any(op[0] == "SIG" for c in F.decode((out / owner.name).read_bytes()) for op in c.ops)


def test_hash_record_is_recomputed_over_the_converted_prefix(tmp_path):
    import hashlib
    src, out = tmp_path / "alpha", tmp_path / "converted"
    src.mkdir()
    prefix = F.encode(F.Doc([H, D, F.Chunk("r", ops=[("META", records.kv(records.META, TITLE="Hashed"))])]))
    digest = hashlib.sha256(prefix).digest()[:8]
    (src / "hashed.sbrd").write_bytes(F.as_file(prefix + F.frame_chunk(F.Chunk("r", ops=[("HASH", 1, 0, digest)]))))
    bad = hashlib.sha256(b"other").digest()[:8]
    (src / "bad.sbrd").write_bytes(F.as_file(prefix + F.frame_chunk(F.Chunk("r", ops=[("HASH", 1, 0, bad)]))))
    report = tmp_path / "report.json"
    run = cli("migrate.py", src, "--out", out, "--report", report)
    result = json.loads(report.read_text())
    rows = {Path(k).name: v for k, v in result["cards"].items()}
    assert rows["hashed.sbrd"]["status"] == "pass", run.stdout + run.stderr
    assert rows["bad.sbrd"]["status"] == "fail"
    wire = (out / "hashed.sbrd").read_bytes()
    stream = F.as_stream(wire)
    doc = F.decode(wire)
    sys.path.insert(0, str(TOOL))
    from migrate import frames
    found = [(op, start) for c, (_, start, _) in zip(doc, frames(wire)) for op in c.ops if op[0] == "HASH"]
    assert len(found) == 1
    op, start = found[0]
    assert len(op[3]) == 8 and bytes(op[3]) != digest
    assert bytes(op[3]) == hashlib.sha256(stream[:start]).digest()[:8]


def _hash_chunk(stream):
    import hashlib
    return F.frame_chunk(F.Chunk("r", ops=[("HASH", 1, 0, hashlib.sha256(stream).digest()[:8])]))


def test_integrity_records_are_recomputed_in_stream_order(tmp_path):
    import hashlib
    src, out = tmp_path / "alpha", tmp_path / "converted"
    src.mkdir()
    meta = F.Chunk("r", ops=[("META", records.kv(records.META, TITLE="Hashed"))])
    stream = F.encode(F.Doc([H, D, meta]))
    stream += _hash_chunk(stream)
    stream += F.frame_chunk(D)
    stream += _hash_chunk(stream)
    demo = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
    stream += F.frame_chunk(F.Chunk("r", ops=[records.sign_stream(stream, demo, "K2XYZ", full_key=True)]))
    stream += F.frame_chunk(D)
    stream += _hash_chunk(stream)
    (src / "chain.sbrd").write_bytes(F.as_file(stream))
    report = tmp_path / "report.json"
    run = cli("migrate.py", src, "--out", out, "--report", report)
    rows = {Path(k).name: v for k, v in json.loads(report.read_text())["cards"].items()}
    assert rows["chain.sbrd"]["status"] == "pass", run.stdout + run.stderr
    wire = (out / "chain.sbrd").read_bytes()
    converted = F.as_stream(wire)
    doc = F.decode(wire)
    sys.path.insert(0, str(TOOL))
    from migrate import frames
    hashes = [(op, start) for c, (_, start, _) in zip(doc, frames(wire)) for op in c.ops if op[0] == "HASH"]
    assert len(hashes) == 3
    for op, start in hashes:
        assert bytes(op[3]) == hashlib.sha256(converted[:start]).digest()[:8]
