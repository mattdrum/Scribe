#!/usr/bin/env python3
"""Regenerate the shipped grammar-2 air receipts and the assets measured from them."""
from __future__ import annotations

import hashlib
import json
import os
import re
import runpy
import subprocess
import sys
import tempfile
from collections import defaultdict
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scribe import asm, format as F, records, refs
from scribe.airtrim import encode_for_air
from scribe.transport import chunkmap

# Published fixture seed. This tool has no key-loading interface.
DEMO = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
PUB = DEMO.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
MESH = Path("web/smoke/fixtures/W1QTH-signed-mesh.sbrd")
FROZEN = {
    Path("samples/gallery/holiday_qsl/holiday_qsl.sbrd"),
    Path("samples/gallery/pota_spot/pota_spot.sbrd"),
    Path("scribe/samples/p2/ext_demo.sbrd"),  # deliberate unknown critical and opaque q chunk
}


def encode_sample(doc, file=None):
    """Encode a newly built, unsigned example at its final on-air size."""
    if getattr(doc, "grammar", None) != 2:
        doc = F.to_grammar2(doc)
    if file is None:
        file = getattr(doc, "form", "stream") == "file"
    wire = encode_for_air(F.encode(doc), compress="robust")
    return wire if file else F.as_stream(wire)


def signed_sample(doc, signer, full_key):
    prefix = encode_sample(doc, file=False)
    sig = records.sign_stream(prefix, DEMO, signer, full_key)
    return F.as_file(prefix + record_frame([sig], prefix))


def _document(chunks):
    doc = F.Doc(chunks)
    doc.grammar = 2
    return doc


def record_frame(ops, prefix):
    return F.encode(_document([F.Chunk("r", ops=ops)]), header=False,
                    with_crc=chunkmap.has_crc(prefix), compress="robust")


def integrity_trailers(doc, wire):
    """Detach and authenticate each integrity frame before editing its covered prefix."""
    trailers = []
    while doc and doc[-1].type == "r" and doc[-1].ops and all(
        op[0] in ("HASH", "SIG") for op in doc[-1].ops
    ):
        trailers.insert(0, doc.pop())
    if any(op[0] in ("HASH", "SIG") for ch in doc for op in ch.ops):
        raise ValueError("sample integrity records must be in trailing integrity frames")
    stream = F.as_stream(wire)
    unsigned = stream
    if trailers:
        _, spans = chunkmap.spans(stream)  # refs.full_digest already validated all frames
        unsigned = stream[:spans[len(doc)][0]]
        for frame, (start, _, _) in zip(trailers, spans[len(doc):], strict=True):
            prefix = stream[:start]
            for op in frame.ops:
                if op[0] == "HASH":
                    if op[1:3] != (1, 0) or hashlib.sha256(prefix).digest()[:len(op[3])] != op[3]:
                        raise ValueError("invalid SHA-256 prefix hash")
                else:
                    if op[1] != 1 or op[3] not in (PUB, records.key_id(PUB)):
                        raise ValueError("sample is not signed by the published demo key")
                    DEMO.public_key().verify(op[4], prefix)
    return unsigned, trailers


def finish(doc, trailers):
    prefix = F.encode(doc, file=False, compress="robust", trim=True)
    for frame in trailers:
        ops = []
        for op in frame.ops:
            if op[0] == "HASH":
                ops.append((*op[:3], hashlib.sha256(prefix).digest()[:len(op[3])]))
            else:
                ops.append(records.sign_stream(prefix, DEMO, op[2], len(op[3]) == 32))
        prefix += record_frame(ops, prefix)
    return F.as_file(prefix) if doc.form == "file" else prefix


def inventory():
    # The conformance producer owns its positive aliases. Library/protocol
    # vectors, negative decoder fixtures and research captures are outside this corpus.
    patterns = ("samples/*.sbrd", "scribe/samples/*.sbrd", "app/web/*.sbrd",
                "web/samples/*.sbrd", "web/smoke/fixtures/*.sbrd", "docs/media/readme-*/*.sbrd",
                "docs/media/night-field/examples/*.sbrd")
    paths = subprocess.check_output(["git", "ls-files", "-z", "--", *patterns], cwd=ROOT)
    return [Path(os.fsdecode(p)) for p in paths.split(b"\0") if p]


def air_receipts(inputs):
    """Index original carried IDs and template receipts before resolving any children."""
    parents = defaultdict(set)
    templates = {}
    prepared = {}
    for wire in set(inputs.values()):
        digest = refs.full_digest(wire)
        for size in refs.ID_LENS:
            parents[digest[:size]].add(wire)
        original = F.decode(wire)
        unsigned, trailers = integrity_trailers(original, wire)
        # Clean the actual receipt. A received T may have a different spelling
        # (and CRC) from its canonical encoding, even before removing META.
        doc = F.decode(encode_for_air(unsigned, compress="robust"))
        doc.form = original.form
        old_templates = [ch for ch in original if ch.type == "T"]
        final_templates = [ch for ch in doc if ch.type == "T"]
        for old, new in zip(old_templates, final_templates, strict=True):
            key = (old.tid, old.received_tcrc)
            if templates.setdefault(key, new.received_tcrc) != new.received_tcrc:
                raise ValueError(f"ambiguous template receipt {key}")
        bindings = [(ch.tid, ch.tcrc) for ch in original if ch.type == "F"]
        prepared[wire] = doc, trailers, bindings

    @cache
    def resolve(wire):
        doc, trailers, bindings = prepared[wire]
        fills = [ch for ch in doc if ch.type == "F"]
        for fill, binding in zip(fills, bindings, strict=True):
            fill.tcrc = templates[binding]
        for ch in doc:
            if ch.type == "p":
                entries, complete = refs.decode_entries(ch.data)
                if not complete:
                    raise ValueError("incomplete sample reference")
                for entry in entries:
                    matches = {refs.message_id(resolve(p), len(entry.id)) for p in parents[entry.id]}
                    if len(matches) != 1:
                        raise ValueError(f"missing or ambiguous sample parent {entry.id.hex()}")
                    entry.id = matches.pop()
                    if entry.same_origin:
                        entry.origin = None  # keep the inherited-origin flag on the wire
                ch.data = refs.encode_entries(entries)
        return finish(doc, trailers)

    return {p: resolve(wire) for p, wire in inputs.items()}


def write(path, data):
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


# These app starter previews have separately authored drawings or example values.
APP_BLOCK_VARIANTS = {"badge", "header", "kv", "map_pin", "qr", "station_info", "text_line"}


def regenerate_cards():
    paths = inventory()
    sources = {p.name: p for p in paths if p.parts[:2] in {
        ("samples", "gallery"), ("samples", "adif-qso-report")}}
    inputs = {}
    for path in paths:
        if path in FROZEN:
            continue
        source = path
        if path.parts[:3] == ("app", "web", "examples"):
            source = sources[path.name]
        elif path.parts[:3] == ("app", "web", "starter") and path.stem not in APP_BLOCK_VARIANTS:
            source = Path("samples/starter", *path.parts[3:])
        elif path == Path("docs/media/night-field/examples/sparkline.sbrd"):
            source = sources["chart_spark.sbrd"]
        inputs[path] = source.read_bytes()
    outputs = air_receipts(inputs)
    for path, wire in outputs.items():
        write(path, wire)
        for suffix in (".asm", ".scribe-asm"):
            listing = path.with_suffix(suffix)
            if listing.is_file() and "front-art" not in path.parts:
                if F.as_stream(asm.assemble(listing.read_text())) != F.as_stream(wire):
                    write(listing, asm.disassemble(wire).encode())
    hero = Path("samples/hero/hero.sbrd").read_bytes()
    write(Path("samples/hero/hero.hex"), "".join(
        f"{i:04x}  {hero[i:i+16].hex(' ')}\n" for i in range(0, len(hero), 16)).encode())
    readme = Path("README.md")
    intro = re.sub(r"\*\*[\d,]+ bytes\*\* for the \[editable hero card",
                   f"**{len(hero):,} bytes** for the [editable hero card", readme.read_text())
    _, spans = chunkmap.spans(F.as_stream(hero))
    overlay = sum(end - start for ch, (start, end, _) in zip(F.decode(hero), spans, strict=True)
                  if any(op[0] in {"MAPVIEW", "WPT"} for op in ch.ops))
    intro = re.sub(r"\*\*[\d,]+ B for the map overlay\*\*", f"**{overlay} B for the map overlay**", intro)
    write(readme, intro.encode())
    # Only the native byte column changes in the gallery's illustrated size table.
    gallery = Path("samples/gallery/README.md")
    def row_size(match):
        source = gallery.parent / match[2] / (match[2] + ".sbrd")
        return match[1] + str(source.stat().st_size)
    table = re.sub(r"^(\| !\[\]\(([^/]+)/thumb\.png\).*? \| )\d+", row_size, gallery.read_text(), flags=re.M)
    write(gallery, table.encode())
    write(MESH.with_suffix(".sbrd.sha256"), f"{hashlib.sha256(outputs[MESH]).hexdigest()}  {MESH.name}\n".encode())
    catalog = Path("app/web/examples/catalog.json")
    rows = json.loads(catalog.read_bytes())
    for row in rows:
        row["bytes"] = (catalog.parent / row["file"]).stat().st_size
    write(catalog, (json.dumps(rows, indent=1) + "\n").encode())


def conformance_aliases():
    # Use the same manifest as conformance/build.py --check. Publish just the
    # derived positive fixtures. The independent inputs retain their pinned bytes.
    build = runpy.run_path(str(ROOT / "conformance/build.py"))
    files = build["valid_vectors"](pictures=False)
    for name, data in files.items():
        write(Path("conformance") / name, data)
    sums = Path("conformance/SHA256SUMS")
    checksums = {}
    for line in sums.read_text().splitlines():
        digest, name = line.split("  ", 1)
        checksums[name] = digest
    checksums.update((name, hashlib.sha256(data).hexdigest()) for name, data in files.items())
    write(sums, "".join(f"{checksums[name]}  {name}\n" for name in sorted(checksums)).encode())
    baseline = Path("BASELINE.md")
    digest = hashlib.sha256(sums.read_bytes()).hexdigest()
    text = re.sub(r"^[0-9a-f]{64}  conformance/SHA256SUMS$", digest + "  conformance/SHA256SUMS",
                  baseline.read_text(), flags=re.M)
    write(baseline, text.encode())


def run(*args):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True,
                   env={**os.environ, "SCRIBE_TILES": "offline", "PYTHONPATH": str(ROOT / "scribe")})


def record_size_history():
    import size_ledger

    heading = "## 0.2 on-air trims (Slice 6c)"
    history = size_ledger.HISTORY.read_text()
    if heading in history:
        return
    before = json.loads(size_ledger.LEDGER.read_bytes())
    after = size_ledger.measure()
    total = sum(after["shipped"].values())
    previous = sum(before["shipped"].values())
    lines = [heading, "",
             f'The {len(after["shipped"])} shipped cards total {total:,} bytes, down '
             f'{previous - total:,} bytes from {previous:,}.',
             "The regenerated files omit local metadata, duplicate contact fields and unused template slots."]
    for path, size in after["canaries"].items():
        old = before["canaries"][path]
        if size != old:
            lines.append(f"The sample alias `{path}` changed from {old} to {size} bytes.")
    size_ledger.HISTORY.write_text(history.rstrip() + "\n\n" + "\n".join(lines) + "\n")


def main():
    os.chdir(ROOT)
    run("samples/gallery/build.py", "--native-only")
    run("tools/build_landing_qsl.py")
    # REF producers construct the named thread/correction edges even if an
    # old child is missing. Keep the committed map imagery from its tile cache.
    with tempfile.TemporaryDirectory() as folder:
        stage = Path(folder)
        run("samples/refs/build.py", "--out", folder, "--no-sim")
        for path in sorted(stage.rglob("*")):
            if path.suffix in {".sbrd", ".asm", ".json", ".hex"}:
                write(Path("samples/refs") / path.relative_to(stage), path.read_bytes())
    run("tools/build_readme_gallery.py", "--native-only")
    regenerate_cards()
    run("tools/build_starter.py", "--shipped-costs")
    run("tools/build_readme_templates.py")
    run("tools/dict_savings.py")
    conformance_aliases()
    run("scribe/tools/make_qr_samples.py")
    run("app/tools/export_assets.py", "--golden-decodes")
    run("tools/check_slot_budgets.py")
    run("tools/size_ledger.py", "--check")
    record_size_history()
    run("tools/size_ledger.py", "--write")


if __name__ == "__main__":
    main()
