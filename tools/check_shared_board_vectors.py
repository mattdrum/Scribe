"""Replay a proposed board's offline vectors. Production relation handling is unchanged."""
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import format as F, records, refs
from scribe.transport.wire import Fetch, encode_fetch

VECTORS = ROOT / "docs/research/shared-board"
CALLS = {"W1AW", "K2XYZ", "WA4XAB", "KA0XTT", "W1QTH"}
HIDE_RELATION = 10
PAINT = {"POLYLINE", "LINE", "CIRCLE", "TEXT", "RECT"}


def inspect(obj):
    raw = bytes.fromhex(obj["stream_hex"])
    msg = refs.parse_message(raw)
    assert all(r.rel not in {7, 8, 9} for r in msg.refs), "reserved/test relation in board fixture"
    assert len(raw) == obj["bytes"] and hashlib.sha256(raw).hexdigest() == obj["sha256"]
    assert msg.digest.hex() == obj["digest"] and msg.digest[:8].hex() == obj["id8"]
    return msg


def projection(board, received):
    """Rebuild using admitted bytes and locally retained authorship claims only."""
    depths = {board: 0}
    gaps = set()
    def depth(key):
        if key not in received and key != board:
            gaps.add(key)
            return 1
        if key not in depths:
            depths[key] = 1 + depth(received[key]["previous"])
        return depths[key]
    order = sorted(received, key=lambda key: (depth(key), key))
    blocked_by = {}
    rejected = set()
    controls = set()
    for key in order:
        node = received[key]
        for j, link in enumerate(node["hides"]):
            target = link.id.hex()
            slot = (key, len(node["ops"]) + j)
            if target not in received:
                gaps.add(target)
                continue
            peer = received[target]
            if node["author"] != peer["author"] and node["author"] != node["host_at_turn"]:
                rejected.add(key)
                continue
            start, count = link.target.a
            assert count and start + count <= len(peer["ops"]) + len(peer["hides"])
            controls.add(slot)
            for i in range(start, start+count):
                blocked_by.setdefault((target,i), []).append(slot)
    def visible(slot):
        return not any(visible(k) for k in blocked_by.get(slot, ()))
    paint = [f"{key}:{i}" for key in order for i, op in enumerate(received[key]["ops"])
             if op[0] in PAINT and visible((key,i))]
    active = {key for key, index in controls if key not in rejected and visible((key,index))}
    return order, paint, gaps, rejected, active


def agree_successors(trace):
    """Two desks that hear the same assignments in different orders elect the same host."""
    by_call = {}
    for event in trace["events"]:
        if event["kind"] != "assign" or event.get("sequence", 0) > 5:
            continue
        message = inspect(event["message"])
        (line,) = [op[-1] for c in message.doc for op in c.ops if op[0] == "TEXT"]
        assigned, sequence = map(int, line.split())
        (quoted,) = [ref for ref in message.refs if ref.rel_name == "quote"]
        join = next(e for e in trace["events"] if e["kind"] == "join" and e["message"]["id8"] == quoted.id.hex())
        (join_line,) = [op[-1] for c in inspect(join["message"]).doc for op in c.ops if op[0] == "TEXT"]
        call = join_line.split()[1]
        by_call[call] = dict(call=call, number=assigned, sequence=sequence)
    agreement = trace["successor_agreement"]
    hosts = []
    for order in agreement["desk_orders"].values():
        assert set(order) == set(by_call)
        members = {by_call[call]["number"]: dict(by_call[call], join_order=i) for i, call in enumerate(order)}
        live = {n: m for n, m in members.items() if m["call"] not in agreement["expire"]}
        host = min(live, key=lambda n: live[n]["sequence"])
        hosts.append(live[host]["call"])
    assert hosts == [agreement["expected_host"]] * len(hosts)
    # Distinct local admission ranks, same successor.
    orders = list(agreement["desk_orders"].values())
    assert orders[0] != orders[1]
    rank = lambda order, call: order.index(call)
    assert rank(orders[0], agreement["expected_host"]) != rank(orders[1], agreement["expected_host"])


def replay_roster(session, catalog):
    """Resolve numbered turns from their original grant binding and host at admission."""
    trace = json.loads((VECTORS/session["authority_roster"]).read_text())
    assert trace["board"] == session["board"]["id8"] and trace["timeout_s"] == 600
    all_objects = dict(catalog)
    all_objects.update((obj["key"], obj) for obj in trace["objects"])
    bindings = {}
    archive = {}
    pending = {}
    issuers = {}
    host = sender = None
    rejected_log = []
    host_hides = []
    previous_time = -1
    for event in trace["events"]:
        now = event["at"]
        assert now >= previous_time
        previous_time = now
        expired = sorted(n for n, member in bindings.items() if now - member["heard"] >= trace["timeout_s"])
        for n in expired:
            del bindings[n]
        if host in expired:
            host = min(bindings, key=lambda n: bindings[n]["sequence"], default=None)
            sender = host
        if sender in expired:
            sender = None

        kind = event["kind"]
        if kind == "inspect":
            assert (expired, host, sender) == (event["gone"], event["host"], event["sender"])
            continue
        if kind == "join":
            message = inspect(event["message"])
            (line,) = [op[-1] for c in message.doc for op in c.ops if op[0] == "TEXT"]
            verb, call = line.split()
            assert verb == "Join" and call in CALLS and all(m["call"] != call for m in bindings.values())
            assert all(p["call"] != call for p in pending.values())
            assert event["binding"] not in archive and message.digest[:8].hex() not in pending
            pending[message.digest[:8].hex()] = dict(call=call, binding=event["binding"], joined=now, heard=now)
            continue
        if kind == "assign":
            message = inspect(event["message"])
            (line,) = [op[-1] for c in message.doc for op in c.ops if op[0] == "TEXT"]
            number_text, sequence_text = line.split()
            assigned, sequence = int(number_text), int(sequence_text)
            assert str(assigned) == number_text and str(sequence) == sequence_text
            assert assigned == event["assigned"] and sequence == event["sequence"]
            (quoted,) = [ref for ref in message.refs if ref.rel_name == "quote"]
            assert len(quoted.id) == 8 and all(ref.rel != HIDE_RELATION for ref in message.refs)
            join = pending.pop(quoted.id.hex())
            assert join["binding"] == event["binding"]
            assert assigned not in bindings and assigned == next(n for n in range(1, len(bindings)+2) if n not in bindings)
            used = {m["sequence"] for m in archive.values()}
            assert sequence not in used and sequence == (max(used) + 1 if used else 1)
            if event.get("opener"):
                assert host is None
            else:
                sender_member = bindings.get(event["number"])
                assert sender_member is not None and sender_member["binding"] == event["sender_binding"]
                assert event["number"] == host
                sender_member["heard"] = now
            member = dict(call=join["call"], number=assigned, binding=join["binding"],
                          joined=join["joined"], heard=join["heard"], sequence=sequence)
            bindings[assigned] = member
            archive[join["binding"]] = member
            if host is None:
                host = sender = assigned
            continue

        number = event["number"]
        member = bindings.get(number)
        if member is None or member["binding"] != event["binding"]:
            assert event["expected"] == "stale binding"
            if member is None:
                assert "current_lease_last_heard" not in event
            else:
                assert member["heard"] == event["current_lease_last_heard"]
            if event.get("kind") == "op":
                assert event["object"] not in issuers
            continue
        assert "call" not in event
        member["heard"] = now
        if kind == "heard":
            continue
        if kind == "designate":
            if number != host:
                assert event["expected"] == "only host may designate" and sender == event["sender_after"]
                continue
            assert bindings[event["delegate"]]["binding"] == event["delegate_binding"]
            sender = event["delegate"]
            continue
        if kind == "snapshot":
            assert event["tip"] == session["prices"]["snapshot"]["id8"]
            outcome = "accepted" if number == sender else "sender not designated"
            assert outcome == event["expected"]
            continue

        assert kind == "op"
        obj = all_objects[event["object"]]
        msg = inspect(obj)
        author = member["call"]
        host_call = bindings[host]["call"]
        assert author == obj["claimed_author"] and obj["key"] not in issuers
        issuers[obj["key"]] = (author, host_call)
        if "hide" in obj:
            target = all_objects[obj["hide"]["target"]]
            assert msg.refs[-1].rel == HIDE_RELATION and msg.refs[-1].id.hex() == target["id8"]
            if author == host_call:
                host_hides.append(obj["id8"])
            elif author != issuers[target["key"]][0]:
                rejected_log.append(dict(at=now, issuer=author, object_id=obj["id8"],
                                         target_id=target["id8"], reason="sender was neither author nor board host"))

    assert rejected_log == trace["expected_log"] and host_hides == trace["expected_host_hides"]
    assert not pending
    assert {str(n): m["call"] for n, m in bindings.items()} == trace["final_bindings"]
    assert {str(n): m["sequence"] for n, m in bindings.items()} == trace["final_sequences"]
    for expected in [trace["former_binding"], trace["new_binding"]]:
        member = archive[expected["binding"]]
        assert (member["number"], member["call"], member["heard"], member["sequence"]) == (
            expected["number"], expected["call"], expected["last_heard"], expected["sequence"])
    assert trace["former_binding"]["number"] == trace["new_binding"]["number"]
    assert trace["former_binding"]["sequence"] != trace["new_binding"]["sequence"]
    assert all(obj["bytes"] == trace["assignment_bytes"] == 28 for obj in trace["assignments"])
    assert trace["assignment_total_B"] == sum(obj["bytes"] for obj in trace["assignments"]) == 168
    agree_successors(trace)
    assert issuers["opening-arrow"][0] == "W1AW" and issuers["reused-number-hide"][0] == "W1QTH"
    for item in trace["expected_kept_hides"]:
        assert issuers[item["key"]] == (item["issuer"], item["host_at_turn"])
        assert all(entry["object_id"] != all_objects[item["key"]]["id8"] for entry in rejected_log)
    for key in trace["expected_stale_hides"]:
        assert key not in issuers
        stale_id = all_objects[key]["id8"]
        assert all(entry["object_id"] != stale_id for entry in rejected_log)
        assert stale_id not in host_hides
    return issuers


def main():
    data = json.loads((VECTORS/"session.json").read_text())
    policy = data["ref_width_policy"]
    assert policy["new_REF_B"] == 8 and policy["legacy_read_B"] == [4, 5, 6]
    root = inspect(data["board"]).digest[:8].hex()
    catalog = {o["key"]: o for o in data["objects"]}
    issuers = replay_roster(data, catalog)
    ids = {key: o["id8"] for key, o in catalog.items()}
    nodes = {}
    for key, o in catalog.items():
        msg = inspect(o)
        assert all(len(r.id) == 8 for r in msg.refs)
        assert o["claimed_author"] in CALLS and all(c.type != "H" for c in msg.doc)
        assert [r.rel_name for r in msg.refs[:2]] == ["annotate","reply"]
        parent = msg.refs[1].id.hex()
        assert msg.refs[0].id.hex() == root and parent == (root if o["reply"] == "board" else ids[o["reply"]])
        ops = [op for c in msg.doc if c.type == "D" for op in c.ops]
        assert len(ops) == o["drawing_ops"]
        for r in msg.refs[2:]:
            assert r.rel == HIDE_RELATION and r.target.kind == 0 and r.id.hex() == ids[o["hide"]["target"]]
            assert r.target.a == (o["hide"]["first"],o["hide"]["count"])
        author, host_at_turn = issuers[key]
        nodes[o["id8"]] = dict(author=author, host_at_turn=host_at_turn, previous=parent, hides=msg.refs[2:], ops=ops)
    assert len(nodes) == len(catalog) == 10 and sum(o["bytes"] for o in catalog.values()) == 536
    assert sum(n["previous"] == ids["opening-arrow"] for n in nodes.values()) == 3
    expected = data["expected"]
    def check_complete(view):
        order, paint, gaps, rejected, active = view
        assert order == [ids[k] for k in expected["order"]]
        assert not gaps and paint == expected["visible_paint"] and sorted(paint) == expected["visible_set"]
        assert rejected == {ids[k] for k in expected["rejected_logged"]}
        assert active == {ids[k] for k in expected["applied_hides"]}
        assert ids[expected["inactive_hide"]] not in active
    rng = random.Random(data["shuffles"]["seed"])
    permutations = set()
    while len(permutations) < data["shuffles"]["orders"]:
        order = tuple(rng.sample(list(nodes),len(nodes)))
        if order in permutations:
            continue
        permutations.add(order)
        desk = {}
        for key in order:
            desk[key] = nodes[key]
            view = projection(root, desk)
        check_complete(view)
    assert len(permutations) == 500
    loss = data["loss"]
    missing = {ids[k] for k in loss["missing"]}
    desk = {k:v for k,v in nodes.items() if k not in missing}
    gaps = projection(root, desk)[2]
    reply_gaps = {v["previous"] for v in desk.values() if v["previous"] not in desk and v["previous"] != root}
    assert gaps == missing == reply_gaps and sorted(gaps) == loss["ids_to_fetch"]
    assert encode_fetch(Fetch(tuple(bytes.fromhex(i) for i in sorted(gaps)),src=1)).hex() == loss["fetch_hex"]
    for key in missing:
        desk[key] = nodes[key]
    check_complete(projection(root, desk))
    vector = json.loads((VECTORS/"ref_hide.json").read_text())
    assert vector["relation"] == HIDE_RELATION and vector["extended_offset"] == HIDE_RELATION - 7
    entry = refs.Ref(HIDE_RELATION,bytes.fromhex(vector["id8"]),target=refs.sel_ops(2,1))
    encoded = refs.encode_entries([entry])
    assert encoded[:2] == bytes.fromhex("fa03") and encoded.hex() == vector["entry_hex"]
    assert len(encoded) == vector["entry_bytes"] == 14
    assert len(bytes.fromhex(catalog["author-hide"]["stream_hex"])) == 39
    assert F.frame_chunk(refs.ref_chunk([entry])).hex() == vector["chunk_hex"]
    prices = data["prices"]
    assert {k:v["bytes"] for k,v in prices.items()} == dict(bundle_erase=113,bundle_erase_6=107,paint_over=41,
        signed_hide=126,snapshot_drawing=234,snapshot=337,snapshot_quotes6=317,snapshot_all6=315)
    assert set(policy["legacy_price_comparisons_only"]) == {"bundle_erase_6", "snapshot_quotes6", "snapshot_all6"}
    for key, obj in prices.items():
        msg = inspect(obj)
        if key in {"bundle_erase", "bundle_erase_6", "signed_hide"}:
            assert [r.rel for r in msg.refs] == [2, 0, HIDE_RELATION]
        if key not in policy["legacy_price_comparisons_only"]:
            assert all(len(r.id) == 8 for r in msg.refs)
    for k,n in (("opening-arrow",75),("circle",40),("note",46),("three-marks",99),("author-hide",39)):
        assert catalog[k]["bytes"] == n
    sig = prices["signed_hide"]
    pub = bytes.fromhex(sig["public_key_hex"])
    assert records.verify_stream(bytes.fromhex(sig["stream_hex"]),{records.key_id(pub):pub}) == [("K2XYZ",True)]
    snap = inspect(prices["snapshot"])
    assert [(r.rel_name,r.id.hex()) for r in snap.refs] == [("root",root)]+[("quote",ids[k]) for k in expected["order"]]
    late = data["late_join"]
    tip = snap.digest[:8]
    assert [(r.rel_name,r.id) for r in inspect(late["announcement"]).refs] == [("quote",tip)]
    assert encode_fetch(Fetch((tip,),src=1)).hex() == late["request_hex"]
    assert [(r.rel_name,r.id) for r in inspect(late["receipt"]).refs] == [("ack",tip)]
    assert late["snapshot_service_B"] == 11+prices["snapshot"]["bytes"]+late["receipt"]["bytes"] == 364
    assert late["ten_individual_service_B"] == sum(o["bytes"]+27 for o in catalog.values()) == 806
    print("10 board turns, 500 distinct shuffles, two-parent repair, relation-10 hide (14 B entry, 39 B object) and price vectors passed. Roster handoff, snapshot designation, rejected-hide log, number reuse, hide/timeout race and host-assigned join numbers passed.")


if __name__ == "__main__":
    main()
