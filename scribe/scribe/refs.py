"""SCRIBE references: message IDs, the REF chunk, patching and a thread store (SPEC section 28).

A message names an earlier message by a truncated hash of its bytes. The REF chunk (type `p`, lower
case, so every v1 decoder skips it) says how: reply, quote, annotate (overlay), supersede (correction),
ack, forward or thread root. Everything here is receiver-side logic; the wire cost is one chunk.

    id = SHA-256("SCRIBE-ID1" || canonical(stream))[:n]          n in {4, 5, 6, 8}
    canonical = version | libset [liblist] | for each chunk: typ(with compression flag) len payload
                (no file magic, no caps field, no CRCs; payload exactly as framed)
"""
from __future__ import annotations

import copy
import hashlib
from dataclasses import dataclass, field

from . import format as F
from .format import R, W

CHUNK = "p"
ID_DOMAIN = b"SCRIBE-ID1"
ID_LENS = (4, 5, 6, 8)                                    # selectable by the 2-bit length code
REL = {"reply": 0, "quote": 1, "annotate": 2, "supersede": 3, "ack": 4, "forward": 5, "root": 6}
REL_NAME = {v: k for k, v in REL.items()}
REL_EXT = 7                                               # relation number >= 7: `u (rel - 7)` follows b0
K_OPS, K_REC, K_GEO, K_TIME, K_CELL, K_RECT, K_FIELD = range(7)
SEL_NAME = {K_OPS: "ops", K_REC: "records", K_GEO: "bbox", K_TIME: "time", K_CELL: "cell", K_RECT: "rect",
            K_FIELD: "fields"}


# ------------------------------------------------------------------ canonical form and the ID
def canonical(b: bytes, with_crc: bool = True) -> bytes:
    """The bytes an ID is computed over. `b` is a stream or a file (the magic is dropped). The `caps`
    field, CRCs and the file magic are left out; chunk payloads are taken exactly as framed (still
    compressed if they were sent compressed), so no dictionary is needed to compute an ID."""
    b = F.as_stream(bytes(b))
    r = R(b)
    out = bytearray([r.u8()])
    r.u()                                                  # caps: advisory, may be rewritten by a gateway
    start = r.p
    libset = r.u()
    if libset == 0:
        for _ in range(r.u()):
            r.u(); r.u(); r.raw(2)
    out += b[start:r.p]
    while r.more():
        s = r.p
        r.u8()
        n = r.u()
        r.raw(n)
        out += b[s:r.p]
        if with_crc:
            r.raw(2)
    return bytes(out)


def full_digest(b: bytes, with_crc: bool = True) -> bytes:
    return hashlib.sha256(ID_DOMAIN + canonical(b, with_crc)).digest()


def message_id(b, n: int = 4, with_crc: bool = True) -> bytes:
    """Truncated message ID. `b` is stream/file bytes or a Doc."""
    if n not in ID_LENS:
        raise ValueError(f"ID length must be one of {ID_LENS}")
    if not isinstance(b, (bytes, bytearray)):
        b = F.encode(b, file=False)
    return full_digest(bytes(b), with_crc)[:n]


def short(i: bytes, n: int = 2) -> str:
    """Display form of an ID: `#a3f1` (first n bytes, hex)."""
    return "#" + bytes(i[:n]).hex()


def callsign_hash(call: str) -> int:
    """16-bit stand-in for a callsign (CRC-16/CCITT-FALSE of the upper-case ASCII)."""
    return F.crc16(call.strip().upper().encode("ascii"))


# ------------------------------------------------------------------ selectors
@dataclass(frozen=True)
class Selector:
    kind: int
    a: tuple = ()
    raw: bytes = b""                                       # kept for a kind this decoder does not know

    @property
    def name(self):
        return SEL_NAME.get(self.kind, f"kind{self.kind}")

    def __str__(self):
        if self.kind in (K_OPS, K_REC, K_FIELD):
            f, n = self.a
            return f"{self.name}[{f}:{f + n}]"
        if self.kind == K_CELL:
            return "table %d row %d col %d" % self.a
        if self.kind == K_GEO:
            e, la0, lo0, dla, dlo = self.a
            u = 10.0 ** -(4 + e)
            return f"bbox {la0 * u:.5f},{lo0 * u:.5f} +{dla * u:.5f},{dlo * u:.5f}"
        if self.kind == K_TIME:
            return "time %d ms +%d ms" % self.a
        if self.kind == K_RECT:
            return "rect (%d,%d) %dx%d" % self.a
        return f"{self.name} (unknown)"


def sel_ops(first, count=1): return Selector(K_OPS, (first, count))
def sel_records(first, count=1): return Selector(K_REC, (first, count))
def sel_fields(first, count=1): return Selector(K_FIELD, (first, count))
def sel_cell(table, row, col): return Selector(K_CELL, (table, row, col))
def sel_rect(x, y, w, h): return Selector(K_RECT, (x, y, w, h))
def sel_time(start_ms, dur_ms): return Selector(K_TIME, (start_ms, dur_ms))


def sel_bbox(lat0, lon0, lat1, lon1, e: int = 0) -> Selector:
    """Geo box. Unit = 10^-(4+e) degrees (e=0: 1e-4 deg, about 11 m). (lat0, lon0) is the south-west corner."""
    u = 10 ** (4 + e)
    la0, lo0 = round(min(lat0, lat1) * u), round(min(lon0, lon1) * u)
    return Selector(K_GEO, (e, la0, lo0, round(abs(lat1 - lat0) * u), round(abs(lon1 - lon0) * u)))


def _enc_sel(s: Selector) -> bytes:
    w = W()
    w.u8(s.kind)
    if s.raw and s.kind not in SEL_NAME:
        w.raw(s.raw)
    elif s.kind in (K_OPS, K_REC, K_FIELD):
        w.u(s.a[0]); w.u(s.a[1])
    elif s.kind == K_CELL:
        for v in s.a: w.u(v)
    elif s.kind == K_GEO:
        e, la0, lo0, dla, dlo = s.a
        w.u8(e); w.s(la0); w.s(lo0); w.u(dla); w.u(dlo)
    elif s.kind == K_TIME:
        w.u(s.a[0]); w.u(s.a[1])
    elif s.kind == K_RECT:
        w.s(s.a[0]); w.s(s.a[1]); w.u(s.a[2]); w.u(s.a[3])
    return bytes(w.b)


def _dec_sel(b: bytes) -> Selector:
    r = R(b)
    k = r.u8()
    try:
        if k in (K_OPS, K_REC, K_FIELD):
            return Selector(k, (r.u(), r.u()))
        if k == K_CELL:
            return Selector(k, (r.u(), r.u(), r.u()))
        if k == K_GEO:
            return Selector(k, (r.u8(), r.s(), r.s(), r.u(), r.u()))
        if k == K_TIME:
            return Selector(k, (r.u(), r.u()))
        if k == K_RECT:
            return Selector(k, (r.s(), r.s(), r.u(), r.u()))
    except ValueError:
        pass
    return Selector(k, (), bytes(b[1:]))


# ------------------------------------------------------------------ REF entries
@dataclass
class Ref:
    """One reference. `id` is 4, 5, 6 or 8 bytes. `origin` is the parent's originator: a callsign (str),
    a 16-bit hash (int) or None (same scope as the sender / unknown). `same_origin` = inherit the previous
    entry's origin."""
    rel: int
    id: bytes
    origin: object = None
    target: Selector | None = None
    same_origin: bool = False

    def __post_init__(self):
        if isinstance(self.rel, str):
            self.rel = REL[self.rel]
        self.id = bytes(self.id)
        if len(self.id) not in ID_LENS:
            raise ValueError(f"ID length {len(self.id)} not in {ID_LENS}")

    @property
    def rel_name(self):
        return REL_NAME.get(self.rel, f"rel{self.rel}")

    def origin_text(self):
        if isinstance(self.origin, int):
            return f"@{self.origin:04x}"
        return self.origin

    def __str__(self):
        o = f" {self.origin_text()}" if self.origin is not None else ""
        t = f" [{self.target}]" if self.target else ""
        return f"{self.rel_name}{o} {short(self.id, len(self.id))}{t}"


def encode_entries(refs) -> bytes:
    w = W()
    for e in refs:
        rel = REL_EXT if e.rel >= REL_EXT else e.rel
        b0 = (rel << 5) | (ID_LENS.index(len(e.id)) << 3) | ((e.origin is not None) << 2) \
            | ((e.target is not None) << 1) | int(bool(e.same_origin))
        w.u8(b0)
        if e.rel >= REL_EXT:
            w.u(e.rel - REL_EXT)
        w.raw(e.id)
        if e.origin is not None:
            if isinstance(e.origin, int):
                w.u(2); w.raw(e.origin.to_bytes(2, "big"))
            else:
                c = e.origin.strip().upper().encode("ascii")
                if len(c) < 3:
                    raise ValueError("callsign shorter than 3 characters")
                w.u(len(c)); w.raw(c)
        if e.target is not None:
            sb = _enc_sel(e.target)
            w.u(len(sb)); w.raw(sb)
    return bytes(w.b)


def decode_entries(p: bytes):
    """-> (entries, complete). A truncated tail is dropped (complete = False). Unknown relations and
    selector kinds are kept so a receiver can show them as such."""
    r = R(p)
    out, prev_origin = [], None
    while r.more():
        try:
            b0 = r.u8()
            rel = b0 >> 5
            if rel == REL_EXT:
                rel = REL_EXT + r.u()
            n = ID_LENS[(b0 >> 3) & 3]
            i = bytes(r.raw(n))
            origin = None
            if b0 & 4:
                ol = r.u()
                ob = bytes(r.raw(ol))
                if ol == 2:
                    origin = int.from_bytes(ob, "big")
                elif ol >= 3:
                    origin = ob.decode("ascii", "replace")
            elif b0 & 1:
                origin = prev_origin
            tgt = None
            if b0 & 2:
                sl = r.u()
                tgt = _dec_sel(bytes(r.raw(sl)))
            out.append(Ref(rel, i, origin, tgt, bool(b0 & 1) and not b0 & 4))
            prev_origin = origin
        except (ValueError, IndexError):
            return out, False
    return out, True


def ref_chunk(refs) -> F.Chunk:
    c = F.Chunk(CHUNK)
    c.data = encode_entries(list(refs))
    return c


def refs_of(doc) -> list[Ref]:
    """Every REF entry of a decoded Doc, in stream order."""
    out = []
    for c in doc:
        if c.type == CHUNK:
            out += decode_entries(c.data)[0]
    return out


def with_refs(doc, refs) -> F.Doc:
    """A copy of `doc` with a REF chunk placed straight after the H chunk (or first). A REF chunk early in
    the stream lets a PARTS receiver learn the parent from the first shard."""
    d = F.Doc()
    d.__dict__.update(doc.__dict__)
    chunks = [c for c in doc if c.type != CHUNK]
    i = 1 if chunks and chunks[0].type == "H" else 0
    d[:] = chunks[:i] + [ref_chunk(refs)] + chunks[i:]
    return d


def make_ref(parent, rel, n: int = 4, origin=None, target: Selector | None = None) -> Ref:
    """Ref to `parent` (stream/file bytes or a Doc)."""
    return Ref(rel, message_id(parent, n), origin, target)


# ------------------------------------------------------------------ messages and a store
@dataclass
class Message:
    raw: bytes                                             # stream form
    digest: bytes
    doc: F.Doc
    origin: str | None = None
    refs: list = field(default_factory=list)
    arrived: float = 0.0

    @property
    def id(self):
        return self.digest[:4]

    def id_n(self, n=4):
        return self.digest[:n]


def parse_message(b: bytes, origin: str | None = None) -> Message:
    raw = F.as_stream(bytes(b))
    doc = F.decode(raw, policy="best-effort")
    if origin is None:
        origin = originator_of(doc)
    return Message(raw, full_digest(raw), doc, origin, refs_of(doc))


def _meta(doc) -> dict:
    from . import records as RC
    for c in doc:
        if c.type == "r":
            for op in c.ops:
                if op[0] == "META":
                    try:
                        return RC.unkv(RC.META, op[1])
                    except Exception:
                        return {}
    return {}


def originator_of(doc) -> str | None:
    """The originator named inside the message: the META AUTHOR, if present (otherwise the transport knows)."""
    a = _meta(doc).get("AUTHOR")
    return str(a).upper() if a else None


def title_of(doc) -> str | None:
    t = _meta(doc).get("TITLE")
    return str(t) if t else None


def _origin_matches(ref_origin, msg_origin) -> bool:
    if ref_origin is None or msg_origin is None:
        return True                                        # unscoped: match on the ID alone
    if isinstance(ref_origin, int):
        return callsign_hash(msg_origin) == ref_origin
    return ref_origin.upper() == msg_origin.upper()


class Store:
    """In-memory message store with the lookups a viewer needs. Keyed by the full digest; references
    resolve by prefix (and origin when given). Two different messages that match one reference make it
    ambiguous, and an ambiguous reference counts as not found."""

    def __init__(self):
        self.msgs: dict[bytes, Message] = {}

    def add(self, b: bytes, origin: str | None = None, arrived: float = 0.0) -> Message:
        m = parse_message(b, origin)
        m.arrived = arrived
        old = self.msgs.get(m.digest)
        if old is not None:
            return old                                     # duplicate: same ID, same bytes
        self.msgs[m.digest] = m
        return m

    def __len__(self):
        return len(self.msgs)

    def __contains__(self, digest):
        return digest in self.msgs

    def find(self, ref: Ref):
        hits = [m for d, m in self.msgs.items() if d.startswith(ref.id) and _origin_matches(ref.origin, m.origin)]
        return hits[0] if len(hits) == 1 else None

    def ambiguous(self, ref: Ref) -> bool:
        return len([1 for d, m in self.msgs.items() if d.startswith(ref.id) and _origin_matches(ref.origin, m.origin)]) > 1

    def parents(self, m: Message):
        return [(r, self.find(r)) for r in m.refs]

    def children(self, m: Message):
        out = []
        for c in self.msgs.values():
            for r in c.refs:
                if m.digest.startswith(r.id) and _origin_matches(r.origin, m.origin):
                    out.append((r, c))
        return out

    def orphans(self):
        """Messages with a reference whose parent is missing."""
        return [m for m in self.msgs.values() if any(r.rel != REL["root"] and self.find(r) is None for r in m.refs)]

    def root_of(self, m: Message):
        """Walk to the thread root: a `root` entry wins, else follow the first reply/annotate/... parent."""
        seen = set()
        while m.digest not in seen:
            seen.add(m.digest)
            nxt = None
            for r in m.refs:
                if r.rel == REL["root"]:
                    return self.find(r) or m
            for r in m.refs:
                p = self.find(r)
                if p is not None:
                    nxt = p
                    break
            if nxt is None:
                return m
            m = nxt
        return m

    def superseded_by(self, m: Message):
        """Valid corrections of `m` (see `correction_valid`), newest first by id order for a stable pick."""
        out = []
        for r, c in self.children(m):
            if r.rel == REL["supersede"] and correction_valid(m, c):
                out.append(c)
        return sorted(out, key=lambda c: c.digest, reverse=True)

    def head(self, m: Message):
        """Follow valid supersede edges to the newest version. Returns (head, conflict)."""
        conflict = False
        seen = set()
        while m.digest not in seen:
            seen.add(m.digest)
            nxt = self.superseded_by(m)
            if not nxt:
                break
            conflict |= len(nxt) > 1
            m = nxt[0]
        return m, conflict


def correction_valid(parent: Message, child: Message) -> bool:
    """A correction is honoured only when it comes from the parent's originator (when both are known), or
    when the stream carries a signature (SIG op) that a receiver has verified. Anything else is shown as a reply."""
    if parent.origin and child.origin:
        return parent.origin.upper() == child.origin.upper()
    return True if (parent.origin is None and child.origin is None) else _signed(child)


def _signed(m: Message) -> bool:
    for c in m.doc:
        for op in c.ops:
            if op[0] == "SIG":
                return True
    return False


# ------------------------------------------------------------------ patching (supersede with a selector)
def _flat(doc, ctype):
    """[(chunk, index)] over every op of chunks of `ctype`, in stream order."""
    return [(c, i) for c in doc if c.type == ctype for i in range(len(c.ops))]


def apply_supersede(parent_doc, child_doc, target: Selector | None):
    """The patched message a correction stands for. No selector: the child replaces the parent. ops/records:
    the child's D (r) chunk ops replace that range of the parent's. fields: the child's first F chunk values
    replace that range of the parent's first F chunk. Returns (doc, note)."""
    child = [c for c in child_doc if c.type != CHUNK]
    if target is None:
        d = F.Doc(); d.__dict__.update(child_doc.__dict__); d[:] = child
        return d, "replaced"
    out = F.Doc(); out.__dict__.update(parent_doc.__dict__)
    chunks = [copy.copy(c) for c in parent_doc if c.type != CHUNK]
    for c in chunks:
        c.ops = list(c.ops)
        c.values = list(c.values)
    out[:] = chunks
    if target.kind in (K_OPS, K_REC):
        ct = "D" if target.kind == K_OPS else "r"
        first, count = target.a
        new_ops = [op for c in child if c.type == ct for op in c.ops]
        flat = _flat(out, ct)
        if first > len(flat):
            return out, "target out of range; not applied"
        victims = flat[first:first + count]
        if victims:
            host, at = victims[0]
        else:                                              # empty range or append: at the end of that chunk kind
            host = next((c for c in reversed(chunks) if c.type == ct), None)
            at = len(host.ops) if host else 0
        if host is None:
            return out, "target out of range; not applied"
        gone = {(id(c), i) for c, i in victims}
        before = sum(1 for c, i in victims if c is host and i < at)
        for c in {id(v[0]): v[0] for v in victims}.values():
            c.ops = [op for j, op in enumerate(c.ops) if (id(c), j) not in gone]
        host.ops[at - before:at - before] = new_ops
        return out, f"{len(victims)} {'ops' if ct == 'D' else 'records'} replaced by {len(new_ops)}"
    if target.kind == K_FIELD:
        first, count = target.a
        pf = next((c for c in chunks if c.type == "F"), None)
        cf = next((c for c in child if c.type == "F"), None)
        if pf is None or cf is None:
            return out, "no field chunk; not applied"
        vals = list(pf.values)
        vals[first:first + count] = list(cf.values)
        pf.values = vals
        return out, (f"field {first} replaced" if count == 1 else f"fields {first} to {first + count - 1} replaced")
    return out, f"selector {target.name} not usable for a correction; shown as a reply"
