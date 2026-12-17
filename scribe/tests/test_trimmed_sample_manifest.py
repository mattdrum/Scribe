"""The shipped aliases, bindings and integrity records describe the final air bytes."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest
from PIL import Image
from scribe import audio, format as F, forms, records, refs, render

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import trim_samples as samples


def gallery(name):
    return ROOT / "samples/gallery" / name / (name + ".sbrd")


def test_exact_example_aliases_and_catalog():
    folder = ROOT / "app/web/examples"
    sources = {p.name: p for p in (ROOT / "samples/gallery").glob("*/*.sbrd")}
    sources["qso_report.sbrd"] = ROOT / "samples/adif-qso-report/qso_report.sbrd"
    catalog = json.loads((folder / "catalog.json").read_bytes())
    assert {folder / row["file"] for row in catalog} == set(folder.rglob("*.sbrd"))
    for row in catalog:
        alias = folder / row["file"]
        raw = sources[alias.name].read_bytes()
        assert alias.read_bytes() == raw and row["bytes"] == len(raw)
    for summary in (ROOT / "conformance/valid").glob("*.json"):
        source = ROOT / json.loads(summary.read_bytes())["source"]
        assert summary.with_suffix(".sbrd").read_bytes() == source.read_bytes()
    assert gallery("map_sar").read_bytes() == (ROOT / "samples/refs/sar_markup/parent.sbrd").read_bytes()


def test_shipped_receipts_and_bindings():
    wires = {p: (ROOT / p).read_bytes() for p in samples.inventory() if p not in samples.FROZEN}
    docs = {p: F.decode(raw) for p, raw in wires.items()}
    templates = {(ch.tid, ch.received_tcrc) for doc in docs.values() for ch in doc if ch.type == "T"}
    for path, doc in docs.items():
        assert "subject" not in getattr(doc, "msg", {}), path
        for ch in doc:
            if ch.type == "F":
                assert (ch.tid, ch.tcrc) in templates, path
            assert all(op[0] != "META" for op in ch.ops), path
        for ref in refs.refs_of(doc):
            assert any(refs.message_id(w, len(ref.id)) == ref.id for w in wires.values()), path

    for path in [samples.MESH, Path("docs/media/readme-v2/signed.sbrd"),
                 Path("scribe/samples/p2/qsl_signed.sbrd"), gallery("signed_message").relative_to(ROOT)]:
        sig, = (op for ch in docs[path] for op in ch.ops if op[0] == "SIG")
        assert sig[3] in (samples.PUB, records.key_id(samples.PUB))
        assert records.verify_stream(wires[path], {records.key_id(samples.PUB): samples.PUB}) == [(sig[2], True)]
    checksum, filename = (ROOT / samples.MESH.with_suffix(".sbrd.sha256")).read_text().split()
    assert filename == samples.MESH.name and checksum == hashlib.sha256(wires[samples.MESH]).hexdigest()

    for name, row in json.loads((ROOT / "samples/refs/bytes.json").read_bytes()).items():
        if "id" in row:
            wire = wires[Path("samples/refs") / (name + ".sbrd")]
            assert (row["on_air"], row["file"], row["id"]) == (
                len(F.as_stream(wire)), len(wire), refs.message_id(wire, 8).hex())


def test_rebinding_and_resigning_change_a_three_generation_chain():
    def wire(*chunks, header=True):
        doc = F.Doc(chunks)
        doc.grammar = 2
        return F.encode(doc, compress="robust", header=header)

    template = F.Chunk("T", tid=7, w=48, h=32, ops=[("META", [(7, "local")]), ("TEXT", (2, 16), "Test")])
    parent = wire(template)
    digest = hashlib.sha256(parent).digest()
    parent += wire(F.Chunk("r", ops=[("HASH", 1, 0, digest)]), header=False)
    parent += wire(F.Chunk("r", ops=[records.sign_stream(parent, samples.DEMO, "K2XYZ", True)]), header=False)
    fill = F.Chunk("F", tid=7, tcrc=F.decode(parent)[0].received_tcrc, values=["W1AW"])
    child = wire(refs.ref_chunk([refs.make_ref(parent, "reply", 8)]), fill)
    last = wire(refs.ref_chunk([refs.make_ref(child, "reply", 4), refs.make_ref(parent, "root", 8)]))
    old = dict(last=last, child=child, parent=parent)
    new = samples.air_receipts(old)
    assert all(new[k] != v for k, v in old.items())
    assert samples.air_receipts(new) == new
    t, hashed, signed = F.decode(new["parent"])
    assert t.ops == [("TEXT", (2, 16), "Test")]
    assert hashed.ops == [("HASH", 1, 0, hashlib.sha256(wire(t)).digest())]
    assert signed.ops[0][3] == samples.PUB
    assert records.verify_stream(new["parent"], {}) == [("K2XYZ", True)]
    assert F.decode(new["child"])[1].tcrc == t.received_tcrc != fill.tcrc
    assert [r.id for r in refs.refs_of(F.decode(new["child"]))] == [refs.message_id(new["parent"], 8)]
    assert [r.id for r in refs.refs_of(F.decode(new["last"]))] == [
        refs.message_id(new["child"], 4), refs.message_id(new["parent"], 8)]

    signed.ops[0] = (*signed.ops[0][:3], bytes(32), signed.ops[0][-1])
    with pytest.raises(ValueError, match="demo key"):
        samples.air_receipts({"foreign": wire(t) + wire(hashed, signed, header=False)})


def test_regenerate_cards_twice(tmp_path, monkeypatch):
    # Run the publishing path against an isolated copy of every card and its listings.
    paths = samples.inventory()
    files = set(paths)
    for path in paths:
        for suffix in (".asm", ".scribe-asm"):
            listing = path.with_suffix(suffix)
            if (ROOT / listing).is_file():
                files.add(listing)
    files.update(map(Path, ("README.md", "samples/gallery/README.md", "app/web/examples/catalog.json",
                            "samples/hero/hero.hex", str(samples.MESH) + ".sha256")))
    for path in files:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, tmp_path / path)
    monkeypatch.chdir(tmp_path)
    alias = Path("app/web/examples/qsl_card/qsl_card.sbrd")
    alias.unlink()
    samples.regenerate_cards()
    assert alias.read_bytes() == gallery("qsl_card").read_bytes()
    before = {path: path.read_bytes() for path in files}
    samples.regenerate_cards()
    assert all(path.read_bytes() == raw == (ROOT / path).read_bytes() for path, raw in before.items())


def test_published_picture_audio_and_form_content(tmp_path):
    for name in ("qsl_card", "audio_jingle", "ics213_form"):
        source = gallery(name)
        doc = F.decode(source.read_bytes())
        image = render.surface_to_pil(render.render_png(doc))
        with Image.open(source.with_suffix(".png")) as published:
            assert image.size == published.size
            assert image.tobytes() == published.convert("RGB").tobytes()
    jingle = gallery("audio_jingle")
    wav = tmp_path / "jingle.wav"
    audio.write_wav(wav, audio.render_audio(F.decode(jingle.read_bytes())))
    assert wav.read_bytes() == jingle.with_suffix(".wav").read_bytes()
    doc = F.decode(gallery("ics213_form").read_bytes())
    ch, = (c for c in doc if c.ext_id == forms.EXT_ID)
    assert forms.from_chunk(ch).values["subject"] == "Generator fuel"
    # Original extension payload, including all answers and their field IDs.
    assert hashlib.sha256(ch.data).hexdigest() == "92bc1b03da81ec44f768d66a1c75bce078ea3917c273b56e402d2503147a1177"
