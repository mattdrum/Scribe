"""Offline checks for the X2 proposal. The wrapper is a fixture model, without a service allocation."""
import base64
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import format as F, records, refs
from scribe.transport.wire import Fetch, encode_fetch

CORPUS = ROOT / "docs/research/exchanges-x2"


def load(prefix):
    return json.loads(next(CORPUS.glob(prefix + "*.json")).read_text())


def stream(obj):
    return base64.b64decode(obj["stream_b64"], validate=True)


def check_identity(obj):
    raw = stream(obj)
    message = refs.parse_message(raw)
    assert len(raw) == obj["bytes"] and hashlib.sha256(raw).hexdigest() == obj["sha256"]
    assert message.digest.hex() == obj["digest"] and message.digest[:8].hex() == obj["id8"]
    return message


def check_catalog(data):
    catalog = {obj["key"]: obj for obj in data["objects"]}
    assert len(catalog) == len(data["objects"])
    for obj in catalog.values():
        message = check_identity(obj)
        assert message.origin == obj["author"]
        assert len(message.refs) == len(obj["refs"])
        assert all(len(r.id) == 8 for r in message.refs), obj["key"]
        for actual, expected in zip(message.refs, obj["refs"]):
            assert actual.rel_name == expected["relation"]
            assert actual.id.hex() == expected["id8"] == catalog[expected["parent"]]["id8"]
        signatures = records.verify_stream(stream(obj), {})
        assert signatures == ([] if obj["signature"] == "unsigned" else [(obj["author"], True)])
    return catalog


def route_result(leg, obj, declared_count, seen, *, destination=False):
    path = leg["path"]
    calls = [leg["origin"], *path]
    if (not 0 <= declared_count <= leg["limit"] <= 15 or declared_count != len(path)
            or any(not call.isascii() or not 1 <= len(call) <= 15 for call in calls)
            or len(set(calls)) != len(calls) or calls[-1] != leg["sender"]
            or calls[0] != obj["author"] or leg["receiver"] in calls):
        return "invalid"
    wrapper = 2 + sum(1 + len(call) for call in calls)
    if leg["wrapper_B"] != wrapper or leg["wrapped_B"] != wrapper + obj["bytes"]:
        return "invalid"
    if hashlib.sha256(stream(obj)).hexdigest() != leg["payload_sha256"]:
        return "damaged"
    if obj["digest"] in seen:
        return "duplicate"
    seen.add(obj["digest"])
    return "hold" if declared_count == leg["limit"] and not destination else "admit"


def check_wrapper_controls(data, obj):
    """Read the proposed field layout inside an already-selected fixture service."""
    raw = stream(obj)
    for case in data["cases"]:
        packet = bytes.fromhex(case["fields_hex"]) + raw
        limit, count = divmod(packet[0], 16)
        offset = 1
        names = []
        try:
            for _ in range(1 + count):
                size = packet[offset]
                offset += 1
                if not 1 <= size <= 15 or size > len(packet)-offset:
                    raise ValueError("invalid station length")
                names.append(packet[offset:offset+size].decode("ascii"))
                offset += size
            if packet[offset:] != raw:
                raise ValueError("incorrect stream boundary")
            wrapper = 1 + offset
            leg = dict(limit=limit, origin=names[0], path=names[1:], sender=data["observed_sender"],
                       receiver=data["receiver"], wrapper_B=wrapper, wrapped_B=wrapper+len(raw),
                       payload_sha256=obj["sha256"])
            seen = {obj["digest"]} if case.get("already_held") else set()
            result = route_result(leg, obj, count, seen, destination=case.get("receiver_is_destination", True))
        except (ValueError, IndexError):
            result = "invalid"
        expected = case["expected"]
        assert result == ("admit" if expected == "admit as claimed" else expected), case["case"]


def anchored(raw, anchors):
    """Check local fixture key binding independently of self-contained verification."""
    message = refs.parse_message(raw)
    keys = [op[3] for chunk in message.doc for op in chunk.ops if op[0] == "SIG"]
    return (len(keys) == 1 and anchors.get(message.origin) == bytes(keys[0]).hex()
            and records.verify_stream(raw, {}) == [(message.origin, True)])


def check_ref_widths(catalog):
    vectors = json.loads((CORPUS / "ref-widths.json").read_text())
    original = catalog[vectors["target_key"]]
    store = refs.Store()
    target = store.add(stream(original))
    assert target.digest.hex() == vectors["target_digest"]
    assert [v["width_B"] for v in vectors["legacy_reads"]] == [4, 5, 6]
    assert vectors["new_write"]["width_B"] == 8
    for v in [*vectors["legacy_reads"], vectors["new_write"]]:
        width = v["width_B"]
        raw = bytes.fromhex(v["stream_hex"])
        assert hashlib.sha256(raw).hexdigest() == v["stream_sha256"]
        links = refs.parse_message(raw).refs
        assert len(links) == 1 and links[0].rel_name == "quote"
        link = links[0]
        assert link.id == target.digest[:width] and link.id.hex() == v["parent_prefix"]
        assert store.find(link).digest == target.digest
        assert refs.encode_entries(links).hex() == v["entry_hex"]
        frame = F.frame_chunk(refs.ref_chunk(links))
        assert frame.hex() == v["chunk_hex"]
        assert (len(link.id)+1, len(frame), len(raw)) == (v["entry_B"], v["chunk_B"], v["stream_B"])
        assert len(F.frame_chunk(refs.ref_chunk(links*20))) == v["twenty_unscoped_quotes_chunk_B"]
    new_link = refs.Ref("quote", target.digest[:8])
    assert F.encode(F.Doc([refs.ref_chunk([new_link])])).hex() == vectors["new_write"]["stream_hex"]


def forwarding(data, catalog):
    for leg in data["outbound"] + data["receipt_return"] + [data["alternate"]]:
        obj = catalog[leg["object"]]
        assert route_result(leg, obj, len(leg["path"]), set(), destination=True) == "admit"
        assert records.verify_stream(stream(obj), {}) == [(obj["author"], True)]
        if "remaining_named_relays" in leg:
            assert leg["remaining_named_relays"] == leg["limit"] - len(leg["path"])
    assert [sum(r["wrapped_B"] for r in data[k]) for k in ("outbound", "receipt_return")] == [738, 806]
    leg = data["outbound"][-1]
    card = catalog["message"]
    check_wrapper_controls(data["wrapper_controls"], card)
    seen = set()
    assert route_result(leg, card, 3, seen, destination=True) == "admit"
    assert route_result(data["alternate"], card, 1, seen) == "duplicate" and len(seen) == 1
    assert route_result(leg, card, 3, set()) == "hold"
    assert route_result(dict(leg, wrapper_B=1), card, 3, set()) == "invalid"
    assert route_result(leg, card, 2, set()) == "invalid"
    assert route_result(dict(leg, sender=leg["origin"]), card, 3, set()) == "invalid"
    assert route_result(dict(leg, path=[leg["sender"]]*3), card, 3, set()) == "invalid"
    receipt = catalog["human-receipt"]
    assert anchored(stream(receipt), data["fixture_key_pins"])
    assert not anchored(stream(receipt), {}) and not anchored(stream(receipt), {receipt["author"]: "00"*32})
    altered = bytearray(stream(receipt))
    idx = altered.index(bytes.fromhex(card["id8"]))
    altered[idx] ^= 1
    mutant = dict(receipt, stream_b64=base64.b64encode(altered).decode())
    assert route_result(data["receipt_return"][0], mutant, 0, set()) == "damaged"
    # Repair the changed chunk CRC as well. Inner signature must still fail.
    reader = F.R(bytes(altered))
    F.read_header(reader, F.Doc(), policy="best-effort")
    start = reader.p
    assert reader.u8() == ord("p")
    length = reader.u()
    reader.raw(length)
    altered[reader.p:reader.p+2] = F.crc16(altered[start:reader.p]).to_bytes(2, "big")
    assert refs.parse_message(bytes(altered)).digest.hex() != receipt["digest"]
    assert records.verify_stream(bytes(altered), {}) == [(receipt["author"], False)]


def fetch_hex(obj):
    return encode_fetch(Fetch((bytes.fromhex(obj["id8"]),), src=1)).hex()


def compilation(data, catalog):
    sources = [catalog[r["source"]] for r in data["summary_rows"]]
    assert len(sources) == 20 and [o["key"] for o in sources] == [f"pos-{i:02d}" for i in range(1, 21)]
    summary = catalog["roll-up"]
    assert [(r["relation"], r["id8"]) for r in summary["refs"]] == [("quote", o["id8"]) for o in sources]
    assert summary["bytes"] == 723 and sum(o["bytes"] for o in sources) == 2310
    for i, obj in enumerate(sources[4:]):
        assert obj["refs"][0]["parent"] == sources[i]["key"]
    assert catalog["track"]["refs"][0]["parent"] == sources[16]["key"]
    for name, choice in data["summary_choices"].items():
        m = check_identity(choice)
        assert m.origin == summary["author"] and all(len(r.id) == 8 for r in m.refs)
        labels = [op[-1] for chunk in m.doc for op in chunk.ops if op[0] == "TEXT"]
        assert labels == [f"{r['row']} {r['call']} {r['observed_utc']}" for r in data["summary_rows"]]
        expected = [] if name == "attributed" else [(o["author"], o["id8"]) for o in sources]
        assert [(r.origin, r.id.hex()) for r in m.refs if r.rel_name == "quote"] == expected
    request, answer = data["selective_repair"]
    assert request["control_hex"] == fetch_hex(sources[0])
    assert answer["payload_sha256"] == sources[0]["sha256"] and answer["wrapped_B"] == sources[0]["bytes"] + 16


def history(data, catalog):
    for kind, count, total, repair, elapsed in (("form", 5, 967, 862, 1170), ("chat", 10, 583, 765, 1620)):
        tally = data[kind]
        chain = [catalog[f"{kind}-{i}"] for i in range(1, count+1)]
        assert sum(o["bytes"] for o in chain) == total == tally["object_B"]
        assert [o["refs"][0]["parent"] for o in chain[1:]] == [o["key"] for o in chain[:-1]]
        for key, cost in (("direct_total_B", total+9*count), ("one_relay_last_leg_B", total+16*count),
                          ("three_relay_last_leg_B", total+30*count), ("three_relay_all_four_legs_B", 4*total+78*count)):
            assert tally[key] == cost
        spent = cycle = 0
        assert len(tally["parent_fetches"]) == count-1
        for i, (row, obj) in enumerate(zip(tally["parent_fetches"], reversed(chain[:-1]))):
            assert row["target"] == obj["key"] and row["fetch_hex"] == fetch_hex(obj)
            assert row["response_sha256"] == obj["sha256"] and row["visible_objects_in_this_branch"] == i+2
            assert row["control_B"] == 11 and row["object_bytes"] == obj["bytes"] and row["wrapper_B"] == 16
            assert row["request_cycle"] == cycle
            fragments = math.ceil((obj["bytes"] + 16)/112)
            assert row["answer_cycles"] == list(range(cycle+1, cycle+1+fragments))
            cycle += 1 + fragments
            spent += 11 + 16 + obj["bytes"]
        assert spent == repair == tally["late_repair_B"] and cycle*90 == elapsed == tally["cycle_end_elapsed_s"]


def storm(data, catalog):
    late = set(data["late"])
    assert len(late) >= 3 and data["archive"] not in late and all(0 <= s <= 30 for s in data["listen_s"])
    asks = []
    response_bytes = 0
    for row in data["steps"]:
        if row["action"] == "FETCH":
            assert row["hex"] == fetch_hex(catalog[row["target"]])
            assert set(row["suppressed_at"]) == late-{row["sender"]}
            assert all(row["cycle"] - cycle >= 2 for cycle, sender in asks if sender == row["sender"])
            assert sum(row["cycle"]-cycle < 8 for cycle, _ in asks) < 4
            asks.append((row["cycle"], row["sender"]))
        elif row["action"] == "answer":
            assert row["target"] in data["archive_holds"] and set(row["heard_by"]) == late
            assert row["bytes"] == 16 + catalog[row["target"]]["bytes"]
            response_bytes += row["bytes"]
        elif row["action"] == "no answer":
            assert row["archive_missing"] not in data["archive_holds"] and row["bytes"] == 0
    assert data["expected"] == dict(control_B=11*len(asks), answer_B=response_bytes, retained_gap="form-4")


if __name__ == "__main__":
    first, second, third, fourth = (load(f"x2-{i:02d}") for i in range(1, 5))
    catalogs = [check_catalog(d) for d in (first, second, third)]
    assert sum(map(len, catalogs)) == 39
    check_ref_widths(catalogs[0])
    forwarding(first, catalogs[0])
    compilation(second, catalogs[1])
    history(third, catalogs[2])
    storm(fourth, catalogs[2])
    print("4 X2 traces, 39 baseline objects, 2 attributed variants and relay negative controls passed. New REF width and 4/5/6-byte legacy reads passed.")
