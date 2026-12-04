"""Phase 3 stock/core and fictional offline OTA interoperability research."""
import hashlib
import json
import subprocess
import sys
import os
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / "vectors.json"
sys.path[:0] = [str(ROOT / "scribe")]
from scribe import format as F, refs  # noqa: E402


def u(n):
    w = F.W()
    w.u(n)
    return bytes(w.b)


def chunk(t, p):
    head = t.encode("ascii") + u(len(p)) + p
    return head + F.crc16(head).to_bytes(2, "big")


def frame_digest(raw, *, transfer_complete=True):
    """Research known-answer oracle for tiny files with default library set."""
    if not transfer_complete:
        return None
    raw = F.as_stream(raw)
    r = F.R(raw)
    assert r.u8() == 1
    r.u()  # identity excludes capability advertisements
    assert r.u() == 1
    fragments = []
    while r.more():
        start = r.p
        r.u8()
        size = r.u()
        if size > r.end - r.p - 2:
            return None
        r.raw(size)
        payload = raw[start:r.p]
        if F.crc16(payload) != int.from_bytes(r.raw(2), "big"):
            return None
        fragments.append(payload)
    assert fragments  # this research suite has complete objects with at least one chunk
    return hashlib.sha256(b"SCRIBE-ID1\x01\x01" + b"".join(fragments)).hexdigest()


def read(raw, policy="reject"):
    report = []
    try:
        doc = F.decode(raw, policy=policy, report=report)
    except F.ScribeReject:
        return {"status": "reject"}
    return {
        "status": "ok",
        "types": "".join(c.type for c in doc),
        "drawing_ops": [[op[0] for op in c.ops] for c in doc if c.type == "D"],
        "report_classes": [s.split(" ", 1)[0] for _, s in report],
    }


def preserve():
    fixture = ROOT / "conformance/valid/unknown_extension_op.sbrd"
    raw = fixture.read_bytes()
    encoded = F.encode(F.decode(raw, policy="best-effort"))
    exact_id = frame_digest(raw)
    assert exact_id and exact_id == refs.full_digest(raw).hex()
    assert frame_digest(F.as_stream(raw)) == exact_id
    assert frame_digest(raw[:-1]) is None
    assert frame_digest(raw[:-1] + bytes([raw[-1] ^ 1])) is None
    assert frame_digest(raw, transfer_complete=False) is None
    assert len(raw) == 144 and len(encoded) == 118 and frame_digest(encoded) != exact_id
    # Index and compare published budget measurements without exporting any input case names/values.
    gate = subprocess.check_output(
        [sys.executable, "tools/check_slot_budgets.py"], cwd=ROOT, text=True,
        env={**os.environ, "PYTHONPATH": str(ROOT / "scribe")},
    ).strip()
    assert gate == "1281/1281 template and input budgets passed."
    return {"alpha_slot_gate": gate, "published_fixture": fixture.name,
            "received_bytes": len(raw), "canonical_reencode_bytes": len(encoded),
            "received_id": exact_id, "canonical_reencode_id": frame_digest(encoded),
            "truncated_id": None, "crc_failed_id": None, "file_stream_id_equal": True,
            "recommendation": "Preserve verified carried bytes; do not relabel decode/re-encode as preserve."}


def core():
    header = F.encode(F.Doc([F.Chunk("H", w=32, h=32, bg=2)]))
    p = F.chunk_payload(F.Chunk("D", ops=[("NOP",)]))
    draw = chunk("D", p)
    drafts = {
        "known_optional_xop_then_known": (
            F.encode(F.Doc([F.Chunk("H", w=32, h=32, bg=2), F.Chunk("D", ops=[
                ("NOP",), ("XOP", 12001, b"sample"), ("NOP",)])])),
            "skip optional semantics, keep following NOP"),
        "optional_chunk_then_good_draw": (
            header + chunk("x", u(12001) + b"sample") + draw,
            "skip optional semantics, keep independent draw"),
        "mandatory_x_then_good_draw": (
            header + chunk("X", u(12001) + b"sample") + draw,
            "complete carried identity; independent draw remains; dependent section incomplete"),
        "mandatory_cap_with_good_draw": (
            F.set_caps(header + draw, add=1 << 30, remove=0),
            "header must allow independent fallback discovery before strict whole-stream decision"),
        "candidate_e0_between_known_ops": (
            header + chunk("D", p + b"\xe0" + u(2) + b"ab" + b"\x00") + draw,
            "V1 candidate: skip bounded E0 exactly and keep both NOPs and independent draw"),
        "candidate_e8_between_known_ops": (
            header + chunk("D", p + b"\xe8" + u(2) + b"ab" + b"\x00") + draw,
            "V1 candidate: mark local scope incomplete; do not execute dependent suffix"),
        "mandatory_xopm_then_independent_draw": (
            F.encode(F.Doc([F.Chunk("H", w=32, h=32, bg=2), F.Chunk("D", ops=[
                ("NOP",), ("XOPM", 12001, b"sample"), ("NOP",)]),
                F.Chunk("D", pass_=1, ops=[("NOP",)])])),
            "V1 candidate: suppress the dependent draw suffix but keep the independent draw"),
        "private_length_f0_retains_suffix": (
            F.encode(F.Doc([F.Chunk("H", w=32, h=32, bg=2), F.Chunk("D", ops=[
                ("NOP",), ("PRIV_F0", b"ab"), ("NOP",)])])),
            "unknown private presentation semantics inert, proper byte skip"),
    }
    rows = {}
    for name, (data, future_rule) in drafts.items():
        digest = frame_digest(data)
        assert digest == refs.full_digest(data).hex(), name
        assert frame_digest(data[:-1]) is None, name
        rows[name] = dict(stream_hex=data.hex(), bytes=len(data), complete_id=digest,
                          strict=read(data), best_effort=read(data, "best-effort"),
                          phase4_expected=future_rule)
    assert rows["mandatory_x_then_good_draw"]["strict"]["status"] == "reject"
    assert rows["mandatory_x_then_good_draw"]["best_effort"]["types"].endswith("D")
    assert rows["mandatory_cap_with_good_draw"]["strict"]["status"] == "reject"
    assert rows["optional_chunk_then_good_draw"]["strict"]["types"].endswith("D")
    assert rows["private_length_f0_retains_suffix"]["strict"]["drawing_ops"][-1][-1] == "NOP"
    assert rows["candidate_e0_between_known_ops"]["strict"]["types"] == "H"
    assert rows["candidate_e8_between_known_ops"]["strict"]["types"] == "H"
    return rows


def scalar_vectors():
    from scribe import maps
    w = F.W()
    w.u(127)
    w.u(128)
    w.s(-1)
    w.s(64)
    encoded = bytes(w.b)
    assert encoded.hex() == "7f8001018001"
    raw = F.R(bytes.fromhex("8000"))
    assert raw.u() == 0 and raw.p == 2 and u(0).hex() == "00"
    time = (maps.TIME_EPOCH - 1, maps.TIME_EPOCH, maps.TIME_EPOCH + 1)
    time_rows = []
    for t in time:
        track = ("GTRACK", 1, "", 2, [[(0, 0, None, t)]])
        blob = F.encode(F.Doc([F.Chunk("r", ops=[track])]))
        assert F.decode(blob)[0].ops[0][4][0][0][3] == t
        time_rows.append({"stream_hex": blob.hex(), "source_unix_s": t, "bytes": len(blob)})
    human = "Cafe\u0301"
    nfc = unicodedata.normalize("NFC", human)
    texts = {}
    for v in [human, nfc, "River 12 \u05e9\u05dc\u05d5\u05dd"]:
        tw = F.W()
        tw.str(v, coding=False)
        payload = bytes(tw.b)
        assert F.R(payload).str() == v
        texts[ascii(v)] = payload.hex()
    return {"scalar_known_answers": encoded.hex(), "legacy_zero": "8000",
            "canonical_zero": "00", "geographic_seconds": time_rows,
            "exact_legacy_text": texts, "status": "Stock primitives verified; no new normalization, rounding, or bidi implementation."}


def typed_descriptor():
    # Deliberately invented lab representation; the enclosing x record is stock.
    # 1 = u number using catalog "mm", 2 = raw UTF-8 string. No registry entry or ID reserved here.
    objects = [(12 + i, ["dry", "rain", "trace", "clear"][i % 4]) for i in range(8)]
    payloads = []
    for n, label in objects:
        t = label.encode("utf8")
        payloads.append((u(n), u(len(t)) + t))
    layouts = {}
    for count in [1, 2, 4, 8]:
        values = payloads[:count]
        layouts[str(count)] = {}
        for mode in ("untagged", "per_object_types", "per_field_types", "shared_recoverable_types"):
            # Keep record frame cost in each comparison, with identical opaque values.
            prefix = b"\x01\x65" + u(count)
            if mode == "shared_recoverable_types":
                prefix += b"\x02\x01\x02"
            for a, b in values:
                if mode == "per_object_types":
                    prefix += b"\x02\x01\x02" + a + b
                elif mode == "per_field_types":
                    prefix += b"\x01" + a + b"\x02" + b
                else:
                    prefix += a + b
            wire = F.encode(F.Doc([F.Chunk("x", ext_id=12001, data=prefix)]))
            assert F.decode(wire)[0].data == prefix
            layouts[str(count)][mode] = {"bytes": len(wire), "stream_hex": wire.hex()}
    return {"layouts": layouts, "scope": "stock outer ancillary framing; lab-only opaque payload; no assignment",
            "scope_loss": "Without the locally recoverable descriptor or known schema, only ID notice is truthful.",
            "recommendation": "Share types once only when descriptor and data are in the same independently recoverable unit; compare per-field tags if sparse or heterogeneous."}


def ext69(body):
    return F.encode(F.Doc([F.Chunk("x", ext_id=69, data=body)]), file=False)


SCHEMA = b'{"kind":"number","unit":"mm"}'
PIN = hashlib.sha256(SCHEMA).digest()
# Fictional selectors in an isolated experiment, never proposed registry assignments.
OBJECT_TYPE, OBJECT_ID, VERSION = 4, 101, 1
MANIFEST = {"object_type": OBJECT_TYPE, "object": OBJECT_ID, "version": VERSION,
            "hash": PIN.hex(), "length": len(SCHEMA)}


def ota_request():
    # ADR 0013 §9 optional scope and digest_have absent for known single selector.
    return ext69(bytes([1, 0, 1, 1, OBJECT_TYPE, OBJECT_ID]))


def ota_reply(body=SCHEMA, object_type=OBJECT_TYPE, version=VERSION, alg=1, digest=None):
    payload = bytes([1, 1, 1, object_type, OBJECT_ID, version, alg])
    return ext69(payload + (hashlib.sha256(body).digest() if digest is None else digest)
                 + u(len(body)) + body)


def provider(request, *, confirmed):
    """The bounded offline provider honors exactly one fictional manifest selector."""
    if not confirmed or len(request) > 64 or frame_digest(request) is None:
        return None
    doc = F.decode(request)
    if len(doc) != 1 or doc[0].type != "x" or doc[0].ext_id != 69:
        return None
    if doc[0].data != bytes([1, 0, 1, 1, OBJECT_TYPE, OBJECT_ID]):
        return None
    return ota_reply()


def timing_model():
    """Illustrative half-duplex cycle schedule, not a measured profile or RF airtime."""
    results = {}
    for name, seconds in (("HF_90s_research_cycle", 90), ("VHF_18s_research_cycle", 18)):
        # One request at next cycle opening; response at following opening.
        # If first reply is lost, 1 cycle later the request can retry and the reply takes one more.
        cases = {}
        for name2, turn_count in (("no_loss", 1), ("one_reply_lost", 3)):
            samples = [round(seconds * (turn_count + k / 100), 3) for k in range(101)]
            cases[name2] = {"mean_seconds": round(sum(samples) / len(samples), 3),
                            "min_seconds": samples[0], "max_seconds": samples[-1]}
        results[name] = cases
    return {"assumptions": "Uniform initial wait over one schedule cycle, one turn per message, one lost reply retry case; excludes airtime, turnaround, manifest setup, other loss and scheduling contention. VHF is not actionable.",
            "results": results}


class Cache:
    """Fictional bounded cache; an in-memory confirmed harness, not an OTA handler."""
    max_entries = 1
    max_bytes = 64
    timeout = 3
    retry_cap = 1

    def __init__(self):
        self.pending = None
        self.cached = None
        self.retries = 0
        self.terminal_at = None
        self.installed_at = None

    def show(self, typed):
        if self.cached == PIN:
            return "rainfall: 12 mm"
        return "unknown object 101: field 1: 12 mm" if typed else "unknown object 101"

    def request(self, t, *, confirmed, hint_unique=True):
        if (not confirmed or not hint_unique or self.cached or self.terminal_at is not None
                or (self.pending is not None and t < self.pending)):
            return None
        if self.pending is not None:
            if self.retries == self.retry_cap:
                self.pending = None
                self.terminal_at = t
                return None
            self.retries += 1
        self.pending = t + self.timeout
        return ota_request()

    def receive(self, data, t, *, authorized_broadcast=False):
        # A pinned passive listener may accept a verified broadcast in an active bounded session.
        if (self.terminal_at is not None or self.cached
                or (self.pending is None and not authorized_broadcast)
                or (self.pending is not None and t >= self.pending)):
            return False
        try:
            if frame_digest(data) is None:
                return False
            doc = F.decode(data)
            if len(doc) != 1 or doc[0].type != "x" or doc[0].ext_id != 69:
                return False
            r = F.R(doc[0].data)
            fields = tuple(r.u8() for _ in range(7))
            if fields != (1, 1, 1, OBJECT_TYPE, OBJECT_ID, VERSION, 1):
                return False
            digest = r.raw(32)
            length = r.u()
            if length != MANIFEST["length"] or length > self.max_bytes or length != r.end - r.p:
                return False
            if self.max_entries != 1 or digest != PIN or hashlib.sha256(r.raw(length)).digest() != PIN:
                return False
        except (ValueError, IndexError):
            return False
        self.cached = digest
        self.pending = None
        self.installed_at = t
        return True

    def evict(self, t):
        if self.cached and t - self.installed_at >= 10:
            self.cached = None
            return True
        return False


def ota():
    receiver, late = Cache(), Cache()
    fallback = receiver.show(True)
    assert fallback == "unknown object 101: field 1: 12 mm"
    assert receiver.show(False) == "unknown object 101"
    assert receiver.request(0, confirmed=False) is None
    assert receiver.request(0, confirmed=True, hint_unique=False) is None
    request = receiver.request(0, confirmed=True)
    assert request and receiver.request(1, confirmed=True) is None
    assert provider(request, confirmed=False) is None
    assert provider(ext69(bytes([1, 0, 1, 1, OBJECT_TYPE, 102])), confirmed=True) is None
    reply = provider(request, confirmed=True)
    assert reply is not None
    invalid = {"wrong_type": ota_reply(object_type=5), "wrong_version": ota_reply(version=2),
               "wrong_algorithm": ota_reply(alg=2), "wrong_pin": ota_reply(SCHEMA.replace(b"mm", b"cm")),
               "wrong_body_against_pin": ota_reply(SCHEMA.replace(b"mm", b"cm"), digest=PIN),
               "wrong_size": ota_reply(SCHEMA + b" ", digest=PIN),
               "missing_crc_tail": reply[:-1]}
    for data in invalid.values():
        assert not receiver.receive(data, 1)
    assert receiver.show(True) == fallback
    card = F.encode(F.Doc([F.Chunk("H", w=32, h=32, bg=2), F.Chunk("D", ops=[("NOP",)])]))
    object_id = frame_digest(card)
    assert receiver.receive(reply, 2)
    assert frame_digest(card) == object_id
    assert receiver.show(True) == "rainfall: 12 mm"
    assert late.receive(reply, 2, authorized_broadcast=True)
    assert late.show(True) == receiver.show(True)
    assert not receiver.receive(reply, 2)
    assert not receiver.evict(11) and receiver.evict(12)
    assert receiver.show(True) == fallback
    lost = Cache()
    assert lost.request(0, confirmed=True)
    assert not lost.receive(reply, 3)
    assert lost.request(3, confirmed=True) == request
    assert not lost.receive(reply, 6)
    assert lost.request(6, confirmed=True) is None and lost.request(7, confirmed=True) is None
    assert not lost.receive(reply, 7, authorized_broadcast=True)
    assert lost.retries == 1 and lost.show(True) == fallback
    # Main parses outer framing; it has no end-to-end ext 69 state machine.
    assert F.decode(request)[0].ext_id == F.decode(reply)[0].ext_id == 69
    assert F.encode(F.decode(reply)) == reply
    manifest = json.dumps(MANIFEST, sort_keys=True, separators=(",", ":")).encode()
    return {
        "source": "research-only ADR0013 §9 example in stock byte-01 outer chunks",
        "manifest_ascii": manifest.decode(), "manifest_bytes": len(manifest),
        "request_hex": request.hex(), "request_bytes": len(request),
        "reply_hex": reply.hex(), "reply_bytes": len(reply), "retry_bytes": len(request),
        "rejected": {k: v.hex() for k, v in invalid.items()},
        "resident_schema_bytes": len(SCHEMA), "no_loss_latency_lab_ticks": 2,
        "reply_loss_retry_at_tick": 3, "reply_loss_terminal_after_tick": 6,
        "cached_then_evicted_at_lab_tick": 12,
        "immediate_typed": fallback, "immediate_untyped": "unknown object 101",
        "warm": "rainfall: 12 mm",
        "schedule_latency_model_only": timing_model(),
        "hardware_rf_seconds": None,
    }


def main():
    result = {"baseline_preserve": preserve(), "core_link": core(), "scalars": scalar_vectors(),
              "typed_descriptor_lab": typed_descriptor(), "ota_tables": ota()}
    record = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if "--write" in sys.argv:
        OUT.write_text(record)
    else:
        assert OUT.read_text() == record, "checked-in known answers differ"
    print("Core research OK: 1281 budget comparisons and preserve, framed core, and OTA known answers")


if __name__ == "__main__":
    main()
