#!/usr/bin/env python3
# One-time, archived, unsupported SCRIBE 0.1 to 0.2 converter.
"""Convert and verify a closed set of cards before publishing any replacements."""
import argparse
import hashlib
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from scribe import format as F, hdr02, records, refs, tiles
from verify import checker, verify

DEMO = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
CLASSES = ("pass", "held", "fail", "skip-invalid", "already-0.2", "needs-owner-resign")
ROLES = {"TITLE": "subject", "AUTHOR": "from", "CREATED": "time"}
FIXTURES = ("conformance/invalid", "conformance/truncated", "app/core/tests/fuzz_regressions")


def frames(wire):
    """Offsets into the exact stream covered by Ed25519, including compressed records."""
    stream = F.as_stream(wire)
    r = F.R(stream)
    header = F.Doc()
    F.read_header(r, header, policy="best-effort")
    while r.more():
        start = r.p
        typ = chr(r.u8() & 127)
        r.raw(r.u())
        if not getattr(header, "nocrc", False):
            r.raw(2)
        yield typ, start, stream[start:r.p]


def decode(wire):
    receipt = []
    doc = F.decode(wire, policy="best-effort", report=receipt)
    for typ, state in receipt:
        if state not in {"ok", "unknown-skipped", "unknown-critical", "library-update-refused"}:
            raise ValueError(f"{typ}: {state}")
    if doc.undecodable or any(w.startswith("Skipped ") for w in doc.warnings):
        raise ValueError("incomplete decode")
    return doc


def encode(doc):
    return F.encode(doc, compress="robust", with_crc=True)


def binding(c):
    return c.tid, c.received_tcrc


def checked_signature(key, prefix, op):
    _, alg, _, kid, sig = op
    pub = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    if kid not in (pub, records.key_id(pub)):
        return False
    try:
        if alg != 1:
            raise ValueError("unsupported signature algorithm")
        key.public_key().verify(sig, prefix)
    except InvalidSignature:
        raise ValueError("invalid signature over signed stream prefix") from None
    return True


def meta_size(op):
    return len(F.chunk_payload(F.Chunk("r", ops=[op]))) if op else 0


def move_meta(op, msg, kept):
    remaining = []
    for k, value in op[1]:
        name = records.META[1].get(k)
        role = ROLES.get(name)
        if role:
            candidate = {**msg, role: value}
            try:
                decoded, _ = hdr02.decode_message(hdr02.encode_message(candidate))
                if decoded != candidate or role in msg:
                    raise ValueError("no lossless header representation")
            except ValueError:
                kept[name] += 1
            else:
                msg.update(candidate)
                continue
        remaining.append((k, value))
    return ("META", remaining) if remaining or not op[1] else None


def rewrite_refs(data, lookup):
    # Copy carried bytes, including non-minimal varints and inherited origins.
    out = F.W()
    r = F.R(data)
    while r.more():
        entry = r.p
        flags = r.u8()
        if flags >> 5 == refs.REL_EXT:
            r.u()
        start = r.p
        old = bytes(r.raw(refs.ID_LENS[(flags >> 3) & 3]))
        after_id = r.p
        if flags & 4:
            r.raw(r.u())
        length_at = r.p
        target = None
        if flags & 2:
            size = r.u()
            payload = r.raw(size)
            if not payload:
                raise ValueError("empty reference selector")
            if payload[0] == refs.K_REC:
                selector = F.R(payload, pos=1)
                first = selector.u()
                after_first = selector.p
                target = refs.sel_records(first, selector.u())
        new_id, new_first = lookup(old, target)
        out.raw(data[entry:start])
        out.raw(new_id)
        if target is None or new_first == first:
            out.raw(data[after_id:r.p])
            continue
        # Keep the encoded count and any trailing selector extension verbatim.
        replacement = F.W()
        replacement.u8(refs.K_REC)
        replacement.u(new_first)
        replacement.raw(payload[after_first:])
        out.raw(data[after_id:length_at])
        if len(replacement.b) == size:
            out.raw(data[length_at:r.p - size])
        else:
            out.u(len(replacement.b))
        out.raw(replacement.b)
    return bytes(out.b)


@dataclass(eq=False)
class Card:
    path: Path
    raw: bytes = b""
    doc: F.Doc | None = None
    wire: bytes | None = None
    record_indices: list[int | None] = field(default_factory=list)
    row: dict = field(default_factory=lambda: {"status": "fail", "notes": [], "meta_kept": Counter()})

    def note(self, text):
        if text not in self.row["notes"]:
            self.row["notes"].append(text)

    def remap_records(self, target):
        first, count = target.a
        if first > len(self.record_indices):
            raise ValueError(f"record selector starts outside parent {self.path}")
        mapped = self.record_indices[first:first + count]
        if not mapped:  # Empty selection or append at the end of the parent.
            return sum(i is not None for i in self.record_indices[:first])
        if None in mapped:
            at = first + mapped.index(None)
            chunk, index = refs._flat(self.doc, "r")[at]
            raise ValueError(f"record selector covers removed {chunk.ops[index][0]} at index {at}")
        if any(index != mapped[0] + offset for offset, index in enumerate(mapped)):
            raise ValueError("record selector would become non-contiguous")
        return mapped[0]


class Batch:
    def __init__(self, binary, destinations, in_place, key=None):
        self.binary, self.key = binary, key
        self.destinations = destinations
        self.in_place = in_place
        self.parents = defaultdict(list)
        self.templates = {}
        self.providers = defaultdict(list)
        self.active = set()

    def index(self, card):
        if any(card.path.is_relative_to(ROOT / sub) for sub in FIXTURES):
            card.row.update(status="skip-invalid", reason="deliberate decoder fixture")
            if self.in_place:
                card.raw = card.path.read_bytes()
            return
        card.raw = card.path.read_bytes()
        try:
            doc = decode(card.raw)
            if doc.version == 2:
                card.row["status"] = "already-0.2"
                return
            if doc.version != 1:
                raise ValueError("not an alpha card")
            has_marker = any(typ == "q" for typ, _, _ in frames(card.raw))
            digest = None if has_marker else refs.full_digest(card.raw)
        except ValueError as error:
            card.row.update(status="skip-invalid", reason=str(error))
            return

        # Alpha receivers skip unknown ancillary chunks. Preserve their opaque
        # payloads and positions using the grammar-2 decoder's forwarding path.
        for i, (typ, _, frame) in enumerate(frames(card.raw)):
            if typ not in F.CHUNK_TYPES and typ.islower():
                doc.insert(i, decode(b"\x02\x00" + frame)[0])
        card.doc = doc
        if digest is not None:
            for n in refs.ID_LENS:
                self.parents[digest[:n]].append(card)
        else:
            from scribe.qr import _read_part
            try:
                marker = _read_part(card.raw)
            except ValueError:
                # Some alpha extension demos used q for an opaque, pre-QR chunk.
                marker = None
            if marker:
                raise ValueError("QR sequence member requires reassembly before migration")
            card.note("opaque q chunk preserved; alpha has no complete message identity")
        for c, (_, _, frame) in zip(doc, frames(card.raw), strict=True):
            if c.type != "T":
                continue
            template = F.Doc([c])
            template.grammar = 2
            wire = encode(template)
            new = decode(wire)[0]
            old_key = binding(c)
            self.providers[old_key].append(card)
            other = self.templates.get(old_key)
            if other and F.chunk_payload(other[0]) != F.chunk_payload(c):
                self.templates[old_key] = False  # An ambiguous 16-bit receipt.
            elif other is None:
                self.templates[old_key] = (c, new, frame, next(frames(wire))[2])

    def resolve_ref(self, card, old, target):
        parents = self.parents.get(old, [])
        if not parents:
            if target is not None:
                raise ValueError(f"record selector cannot be verified: missing parent {old.hex()}")
            card.note(f"dangling as before: {old.hex()}")
            return old, None
        resolutions = set()
        for parent in parents:
            self.convert(parent)
            if parent.wire is None:
                raise ValueError(f"parent failed verification: {parent.path}")
            first = parent.remap_records(target) if target is not None else None
            resolutions.add((refs.message_id(parent.wire, len(old)), first))
        if len(resolutions) != 1:
            raise ValueError(f"ambiguous parent ID {old.hex()}")
        return resolutions.pop()

    def verify_record_refs(self, card, got):
        def selected(doc, target):
            first, count = target.a
            return [c.ops[i] for c, i in refs._flat(doc, "r")[first:first + count]]

        remapped = 0
        for old, new in zip(refs.refs_of(card.doc), refs.refs_of(got), strict=True):
            if old.target is None or old.target.kind != refs.K_REC:
                continue
            if new.target is None or new.target.kind != refs.K_REC:
                raise ValueError("converted reference lost its record selector")
            for parent in self.parents[old.id]:
                if new.id != refs.message_id(parent.wire, len(old.id)):
                    raise ValueError("converted record selector references a different parent")
                before = selected(parent.doc, old.target)
                after = selected(decode(parent.wire), new.target)
                if before != after:
                    raise ValueError(f"record selector selects different ops in {parent.path}")
            remapped += old.target != new.target
        return remapped

    def resolve_template(self, card, old):
        pair = self.templates.get(old)
        if pair is False:
            raise ValueError(f"ambiguous template receipt {old}")
        if pair is None:
            card.note(f"open: template missing (tid {old[0]}, CRC {old[1]:04x})")
            return None
        providers = self.providers[old]
        if any(p is card for p in providers):
            return pair
        for provider in providers:
            if provider.path not in self.active:
                self.convert(provider)
                if provider.wire is not None:
                    return pair
        raise ValueError(f"no verified template provider for {old}")

    def convert(self, card):
        if card.doc is None or card.wire is not None or "reason" in card.row:
            return
        if card.path in self.active:
            raise ValueError("cyclic parent references")
        self.active.add(card.path)
        try:
            self._convert(card)
            dest = self.destinations.get(card.path)
            if not self.in_place and dest is not None:
                publish(dest, card.wire, card.path.stat().st_mode & 0o777)
        except Exception as error:
            card.wire = None
            card.row.update(status="fail", reason=str(error) or type(error).__name__)
        finally:
            self.active.remove(card.path)

    def _convert(self, card):
        doc = deepcopy(card.doc)
        doc.grammar, doc.nocrc = 2, False
        templates, msg, signatures, hashes = {}, {}, [], []
        key = self.key or DEMO
        owner_needed = False
        moved_at = []
        meta_bytes = 0
        next_record = 0
        stream = F.as_stream(card.raw)
        for c, (_, start, _) in zip(doc, frames(card.raw), strict=True):
            if c.type == "T":
                c.received_tcrc = F.crc16(F.chunk_payload(c, version=2))
            elif c.type == "F":
                old = (c.tid, c.tcrc)
                pair = self.resolve_template(card, old)
                if pair is not None:
                    templates[old] = pair
                    c.tcrc = pair[1].received_tcrc
            elif c.type == "p":
                c.data = rewrite_refs(c.data, lambda old, target: self.resolve_ref(card, old, target))
            elif c.type == "r":
                ops = []
                for op in c.ops:
                    if op[0] == "META":
                        original = op
                        before = len(msg)
                        op = move_meta(op, msg, card.row["meta_kept"])
                        if len(msg) != before:
                            moved_at.append(start)
                            meta_bytes += meta_size(original) - meta_size(op)
                        if op is None:
                            card.record_indices.append(None)
                            continue
                    if op[0] == "HASH":
                        if op[1] != 1 or op[2] != 0:
                            raise ValueError("unsupported HASH algorithm or scope")
                        if hashlib.sha256(stream[:start]).digest()[:len(op[3])] != bytes(op[3]):
                            raise ValueError("alpha HASH does not match the stream prefix")
                        hashes.append((c, len(ops)))
                    if op[0] == "SIG":
                        if checked_signature(key, stream[:start], op):
                            signatures.append((c, len(ops), start))
                        elif self.key:
                            raise ValueError("alpha signature does not match the supplied key")
                        else:
                            card.note("needs owner re-sign")
                            owner_needed = True
                            card.record_indices.append(None)
                            continue
                    card.record_indices.append(next_record)
                    next_record += 1
                    ops.append(op)
                c.ops = ops
        if msg:
            if any(start <= max(moved_at) for _, _, start in signatures):
                raise ValueError("design question: moving unsigned META would extend signature coverage")
            doc.msg = msg
            card.row["meta_moved"] = list(msg)
            card.row["alpha_meta_bytes_removed"] = meta_bytes
        for i, c in enumerate(doc):
            if c.type == "H":
                doc.canvas = dict(w=c.w, h=c.h, bg=c.bg, ops=c.ops)
                del doc[i]  # the palette travels in the header; no pass-zero carrier needed
                break
        wire = encode(doc)
        # HASH and SIG both cover the stream prefix before their chunk, so refresh them in
        # stream order; each rewrite changes the prefix covered by later integrity records.
        order = {id(c): i for i, c in enumerate(doc)}
        integrity = [(order[id(c)], j, "HASH", c) for c, j in hashes]
        integrity += [(order[id(c)], j, "SIG", c) for c, j, _ in signatures]
        for _, j, kind, chunk in sorted(integrity, key=lambda item: item[:2]):
            i = next(i for i, c in enumerate(doc) if c is chunk)
            start = list(frames(wire))[i][1]
            op = chunk.ops[j]
            prefix = F.as_stream(wire)[:start]
            if kind == "HASH":
                chunk.ops[j] = ("HASH", op[1], op[2], hashlib.sha256(prefix).digest()[:len(op[3])])
            else:
                chunk.ops[j] = records.sign_stream(prefix, key, op[2], len(op[3]) == 32)
            wire = encode(doc)
        got = decode(wire)
        card.row["record_selectors_remapped"] = self.verify_record_refs(card, got)
        for c, (_, start, _) in zip(got, frames(wire), strict=True):
            for op in c.ops:
                if op[0] == "SIG" and not checked_signature(key, F.as_stream(wire)[:start], op):
                    raise ValueError("converted signature verification failed")
                if op[0] == "HASH" and hashlib.sha256(F.as_stream(wire)[:start]).digest()[:len(op[3])] != bytes(op[3]):
                    raise ValueError("converted HASH verification failed")
        full_keys = signatures and all(len(c.ops[j][3]) == 32 for c, j, _ in signatures)
        card.row["frames"], badge_diff = verify(self.binary, card.doc, card.raw, doc, got, wire,
                                                templates, full_keys, owner_needed and not signatures)
        if badge_diff:
            card.note("Rust default pixels differ only by the removed signature badge")
        card.row["status"] = "needs-owner-resign" if owner_needed else "pass"
        card.row.update(alpha_bytes=len(card.raw), converted_bytes=len(wire),
                        signatures_verified=len(signatures))
        card.wire = wire


def inputs(paths):
    if not paths:
        names = subprocess.check_output(["git", "-C", ROOT, "ls-files", "-z", "--", "*.sbrd"])
        return [ROOT / os.fsdecode(n) for n in names.split(b"\0") if n]
    files = set()
    for p in map(Path, paths):
        files.update(p.rglob("*.sbrd") if p.is_dir() else [p])
    return sorted({p.resolve() for p in files})


def display(path):
    return str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path)


def publish(path, data, mode=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            if mode is not None:
                os.fchmod(f.fileno(), mode)
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def dependency_groups(cards):
    # Index the original inputs independently of how far each conversion got.
    # A skipped card can still contain intact references or template chunks.
    providers, users = defaultdict(set), defaultdict(set)
    for card in cards:
        try:
            digest = refs.full_digest(card.raw)
        except ValueError:
            pass  # Incomplete streams have no message ID.
        else:
            for size in refs.ID_LENS:
                providers[digest[:size]].add(card)
        doc = card.doc
        if doc is None:
            try:
                doc = F.decode(card.raw, policy="best-effort")
            except ValueError:
                continue
        for ref in refs.refs_of(doc):
            users[ref.id].add(card)
        for chunk in doc:
            if chunk.type == "T":
                providers[binding(chunk)].add(card)
            elif chunk.type == "F":
                users[chunk.tid, chunk.tcrc].add(card)

    neighbors = defaultdict(set)
    for link, consumers in users.items():
        if link in providers:
            # All matches form one component, including duplicate providers.
            anchor = next(iter(providers[link]))
            for member in consumers | providers[link]:
                neighbors[anchor].add(member)
                neighbors[member].add(anchor)
    seen = set()
    for card in cards:
        if card in seen:
            continue
        group, pending = [], [card]
        seen.add(card)
        while pending:
            member = pending.pop()
            group.append(member)
            for neighbor in neighbors[member] - seen:
                seen.add(neighbor)
                pending.append(neighbor)
        yield sorted(group, key=lambda member: member.path)


def publish_group(group, destinations):
    blocker = next((c for c in group if c.row["status"] != "pass"), None)
    if blocker is None:
        originals, modes, written = {}, {}, []
        try:
            for card in group:
                dest = destinations[card.path]
                modes[dest] = card.path.stat().st_mode & 0o777
                if dest == card.path:
                    if dest.read_bytes() != card.raw:
                        raise ValueError("input changed during verification")
                    originals[dest] = card.raw, modes[dest]
                elif dest.exists():
                    originals[dest] = dest.read_bytes(), dest.stat().st_mode & 0o777
            for card in group:
                dest = destinations[card.path]
                publish(dest, card.wire, modes[dest])
                written.append(dest)
            return
        except (ValueError, OSError) as error:
            blocker = card
            blocker.row.update(status="fail", reason=str(error))
            for dest in reversed(written):
                if dest in originals:
                    publish(dest, *originals[dest])
                else:
                    dest.unlink()
    for card in group:
        if card.row["status"] == "pass":
            card.row["status"] = "held"
            card.note(f"held: group not fully verified ({display(blocker.path)})")


def run(paths, out=None, in_place=False, report=None, key=None, protected=()):
    files = inputs(paths)
    if set(files).intersection(protected):
        raise ValueError("private key cannot be used as a card")
    if not files:
        raise ValueError("no input cards")
    out = Path(out).resolve() if out else None
    if out and out.is_relative_to(ROOT) and not in_place:
        raise ValueError("--out inside the repository requires --in-place")
    destinations = {}
    if out or in_place:
        external = [p.parent for p in files if not p.is_relative_to(ROOT)]
        base = Path(os.path.commonpath(external)) if external else ROOT
        for p in files:
            relative = p.relative_to(ROOT if p.is_relative_to(ROOT) else base)
            dest = (out / relative).resolve() if out else p
            if out and not dest.is_relative_to(out):
                raise ValueError(f"output path escapes --out: {dest}")
            if dest in protected:
                raise ValueError("output would replace the private key")
            if dest in destinations.values() or (dest in files and not (in_place and dest == p)):
                raise ValueError(f"output collision: {dest}")
            destinations[p] = dest
    if report:
        report = Path(report).resolve()
        if report.is_relative_to(ROOT) or report in files or report in destinations.values():
            raise ValueError("report must be outside the repository and distinct from card paths")
    tiles.configure(online=False)  # Verification uses the local receiver assets on both sides.
    batch = Batch(checker(), destinations, in_place, key)
    cards = [Card(p) for p in files]
    for c in cards:
        try:
            batch.index(c)
        except Exception as error:
            c.row["reason"] = str(error) or type(error).__name__
    for c in cards:
        batch.convert(c)
    if in_place:
        for group in dependency_groups(cards):
            publish_group(group, destinations)
    rows = {display(c.path): c.row for c in cards}
    counts = Counter(row["status"] for row in rows.values())
    kept = sum((row["meta_kept"] for row in rows.values()), Counter())
    result = dict(counts={k: counts[k] for k in CLASSES}, cards=rows, meta_kept=kept,
                  alpha_meta_bytes_removed=sum(row.get("alpha_meta_bytes_removed", 0) for row in rows.values()),
                  core_fixes=["Python renderer consumes the folded grammar-2 canvas.",
                              "Shared SCHEM catalog includes output and bidirectional port variants."])
    if report is None:
        fd, name = tempfile.mkstemp(prefix="scribe-migration-", suffix=".json", dir="/tmp")
        os.close(fd)
        report = Path(name)
    publish(report, (json.dumps(result, indent=2) + "\n").encode())
    print(", ".join(f"{k} {counts[k]}" for k in CLASSES), f"({report})")
    for status in ("fail", "skip-invalid", "needs-owner-resign"):
        first = next((c for c in cards if c.row["status"] == status), None)
        if first:
            print(status, display(first.path), first.row.get("reason", "needs owner re-sign"))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--in-place", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    try:
        return int(bool(run(**vars(args))["counts"]["fail"]))
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    sys.exit(main())
