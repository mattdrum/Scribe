#!/usr/bin/env python3
"""Verify the checked-in X1 and X1b fixtures offline, using the reference codecs."""
import base64
import hashlib
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
sys.path.insert(0, str(ROOT / "quill/research/net"))
import no_net
import transport
from scribe import forms, refs, tplref

RESEARCH = ROOT / "docs/research"
CORPORA = (("exchanges", "X1", 50, 364, 852), ("exchanges-x1b", "X1b", 12, 267, 1760))
STATIONS = set("KA0XTT WA4XAB KC2XDE KB7XFG KD5XHJ KE3XKL KF6XMN KG8XPQ KI1XRS KJ9XUV W1AW".split())
CALL_FIELDS = {"call", "their_call", "station", "from_call", "to_call", "operator_call",
               "owner", "id_tail_call", "controller", "selected_station"}
BANNED = ("n0sim", "k4" + "mbd")
CALL = re.compile(r"\b[A-Z]{1,2}\d[A-Z]{1,3}\b", re.IGNORECASE)
NON_CALLS = re.compile(r"\b(?:W4X(?=/XX-\d{3}\b)|P2P|S2S)\b", re.IGNORECASE)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inspect_calls(value, allowed):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in CALL_FIELDS:
                require(item in allowed, f"{key}: unlisted callsign {item!r}")
            inspect_calls(key, allowed)
            if key not in {"stream_b64", "frame_hex", "url", "id", "scribe_digest", "scribe_id"}:
                inspect_calls(item, allowed)
    elif isinstance(value, (tuple, list)):
        for item in value:
            inspect_calls(item, allowed)
    elif isinstance(value, str):
        for call in CALL.findall(NON_CALLS.sub("", value)):
            require(call.upper() in allowed, f"unlisted callsign {call!r}")


def inspect_stream(event, admitted, seen, allowed):
    raw = base64.b64decode(event["stream_b64"], validate=True)
    msg = refs.parse_message(raw, origin=event["sender"])
    require(len(raw) == event["bytes"], "SCRIBE byte count")
    require((msg.digest.hex(), msg.id.hex()) == (event["scribe_digest"], event["scribe_id"]), "SCRIBE digest")
    require(msg.origin in allowed, f"original author {msg.origin!r}")
    require(len(msg.refs) == len(event["refs"]), "REF count")
    for actual, expected in zip(msg.refs, event["refs"]):
        target = expected["event"]
        require(target in seen[event["sender"]], f"REF to unavailable occurrence {target}")
        require(admitted[target].startswith(actual.id), f"REF prefix misses occurrence {target}")
        require((actual.rel_name, actual.id.hex()) == (expected["relation"], expected["id"]), "REF relation/ID")
        inspect_calls(actual.origin, allowed)
    for chunk in msg.doc:
        card = tplref.from_chunk(chunk)
        if card:
            require((card.template, card.slots) == (event["content"]["template_id"], event["content"]["slots"]), "decoded card")
            inspect_calls(card.slots, allowed)
        form = forms.from_chunk(chunk)
        if form:
            require((form.form, form.values) == (event["content"]["form_id"], event["content"]["fields"]), "decoded form")
            inspect_calls(form.values, allowed)
        for op in chunk.ops:
            if op[0] == "TEXT":
                inspect_calls(op[-1], allowed)
    admitted[event["step"]] = msg.digest
    if "envelope" in event:
        env = event["envelope"]
        require((env["source"], env["destination"]) == (event["sender"], event["to"]), "envelope endpoints")
        kind = {"DIRECT": no_net.DIRECT, "REPLY": no_net.REPLY}[env["kind"]]
        packet = no_net.Message(env["source"], env["destination"], env["number"], raw, kind, env["hops"]).pack()
        require(len(packet) - len(raw) == env["bytes"] == 34, "peer envelope bytes")
        return packet
    return raw


def check_transfer(event, bodies, bindings):
    data = event["transfer"]
    original = data["original_event"]
    key = (data["session"], data["source"], data["object_id"])
    if original == event["step"]:
        require(key not in bindings, "reused transfer binding")
        bindings[key] = original
    require(bindings.get(key) == original, "original transfer binding")
    frames = transport.fragments(bodies[original], key, compact=True)
    require(len(frames) == data["fragments_total"], "fragment count")
    if event["kind"] == "link ACK":
        packet = bytes.fromhex(event["frame_hex"])
        require(transport.read_ack(packet) == (key, event["content"]["bitmap"]), "ACK binding/bitmap")
        require(len(packet) == event["bytes"] == event["logical_link_bytes"] == 15, "ACK bytes")
        return
    indices = data["fragment_indices_sent"]
    require(indices and len(set(indices)) == len(indices) and all(0 <= i < len(frames) for i in indices), "fragment indices")
    wire = sum(len(frames[i]) for i in indices)
    require(wire == event["logical_link_bytes"], "compact link bytes")
    if event["kind"] == "fragment repair":
        require(event["bytes"] == wire - 12 * len(indices), "repair body bytes")
    else:
        require(indices == list(range(len(frames))), "incomplete full send/repeat")
        if event["kind"] == "repeat":
            require(event["bytes"] == len(bodies[original]) - event.get("envelope", {}).get("bytes", 0), "repeat bytes")
    require(event["airtime_s"] == {"HF250 normal": round(18.616 * len(indices), 3),
                                   "HF250 flutter": round(50.624 * len(indices), 3)}, "compact DATA airtime")


def check_events(data, peers, allowed):
    bodies, admitted, bindings = {}, {}, {}
    seen = {station: set() for station in peers}
    screens = 0
    for step, event in enumerate(data["events"], 1):
        try:
            require(event["step"] == step and event["sender"] in peers and event["to"] in peers | {"ALL", "LOCAL"}, "address/step")
            require(set(event["screens"]) == set(event["reception"]) == peers, "station observations")
            required = {"band_activity", "focus", "thread", "step", "next"}
            if "channel" in data:
                required.update({"outbox", "queue_display"})
            for projection in event["screens"].values():
                require(required <= projection.keys() and isinstance(projection["thread"], list), "screen fields")
            screens += len(event["screens"])
            if "stream_b64" in event:
                bodies[step] = inspect_stream(event, admitted, seen, allowed)
            if "transfer" in event:
                check_transfer(event, bodies, bindings)
            elif event["to"] == "LOCAL":
                require(event["bytes"] == event["logical_link_bytes"] == 0 and not any(event["airtime_s"].values()), "local costs")
            else:
                require(event["logical_link_bytes"] == len(bodies[step]) + 12, "whole-message link bytes")
            for station, status in event["reception"].items():
                if status in ("sent", "copied") and step in admitted:
                    seen[station].add(step)
                if event["kind"] == "fragment repair" and status == "copied":
                    seen[station].add(event["transfer"]["original_event"])
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            raise ValueError(f"step {step}: {exc}") from exc
    return screens


def union_seconds(intervals):
    right = total = 0
    for start, end in sorted(intervals):
        require(0 <= start < end, f"invalid interval [{start}, {end})")
        total += max(0, end - max(right, start))
        right = max(right, end)
    return round(total, 3)


def check_requests(channel, events):
    chair = channel["chair_access"]
    requests = {r["seq"]: r for r in chair["requests"]}
    decisions = chair["decisions"]
    expected = [channel["priority_step"], channel["held_step"]]
    require([d["selected_seq"] for d in decisions] == expected and set(requests) == set(expected), "floor service")
    for request in requests.values():
        matches = [b for b in channel["bursts"] if b["kind"] == "traffic hand-raise" and b["request_seq"] == request["seq"]]
        require(len(matches) == 1, "missing/duplicate traffic hand-raise")
        burst = matches[0]
        require(request["cycle"] % 3 == 0 and 22 <= request["start_s"] % 90 < 42
                and request["cycle"] == int(request["start_s"] // 90), "request outside window")
        require((burst["station"], burst["start_s"], burst["end_s"]) ==
                (request["station"], request["start_s"], request["decoded_s"]), "request receive evidence")
        require(request["request_bytes"] == 8 and burst["control_model_bytes"] == 12
                and request["priority_known"] is False, "V1 request layout/knowledge")
    for decision in decisions:
        eligible = sorted((r for r in requests.values() if r["decoded_s"] < decision["at_s"]),
                          key=lambda r: (r["intent"] != "chat", r["decoded_s"]))
        require([r["seq"] for r in eligible] == decision["eligible_seqs"], "chair candidates")
        seq = decision["selected_seq"]
        require(eligible and eligible[0]["seq"] == seq and requests.pop(seq)["station"] ==
                decision["selected_station"] == events[seq - 1]["sender"], "chair chose an unsupported grant")
        cycle = channel["cycle_ledger"][decision["cycle"]]
        require(cycle["start_s"] == decision["at_s"] and cycle["grant"] == seq, "grant ledger")
        require(not decision["priority_known_before_grant"], "chair inferred priority before DATA")


def check_channel(data):
    channel = data["channel"]
    metrics = channel["metrics"]
    windows = channel["session_windows_s"]
    end = windows[-1][1]
    require(end == metrics["elapsed_s"] and windows[0][0] == 0, "session extent")
    active = union_seconds(windows)
    require(active == metrics["active_session_s"] == round(sum(b - a for a, b in windows), 3), "active time")
    bursts = channel["bursts"]
    for b in bursts:
        require(b["station"] in data["station_roles"] and any(lo <= b["start_s"] < b["end_s"] <= hi for lo, hi in windows),
                "burst outside station/session")
    occupied = union_seconds((b["start_s"], b["end_s"]) for b in bursts)
    require(occupied == metrics["occupied_s"] and round(100 * occupied / active, 3) == metrics["utilization_pct"], "union occupancy")
    require(set(channel["station_timelines"]) == set(data["station_roles"]), "station timeline roster")
    for station, spans in channel["station_timelines"].items():
        cursor = 0
        tx = []
        for start, stop, state, _detail, _pending in spans:
            require(start == cursor and start < stop and state in {"idle", "queued", "waiting", "receiving", "transmitting"},
                    f"{station}: timeline gap, overlap or invalid state at {cursor}")
            if state == "transmitting":
                tx.append((start, stop))
            cursor = stop
        require(cursor == end, f"{station}: incomplete timeline")
        own = [(b["start_s"], b["end_s"]) for b in bursts if b["station"] == station]
        require(union_seconds(tx) == union_seconds(own) == union_seconds(tx + own), f"{station}: TX intervals")
    if channel["access"] == "directed":
        check_requests(channel, data["events"])
    queue = channel["queue"]
    require(len(queue) == len(data["events"]), "queue length")
    for event, row in zip(data["events"], queue):
        require(row["step"] == event["step"] and row["station"] == event["sender"], "outbox owner")
        require(row["queued_s"] <= row["first_attempt_s"] <= row["first_successful_start_s"]
                and round(row["first_attempt_s"] - row["queued_s"], 3) == row["wait_s"], "queue wait")
        submitted, released = row["queue_observations"]
        require(submitted["at_s"] == row["queued_s"] and submitted["eta_s"] is None
                and submitted["net_position"] is None and submitted["position_in_own_outbox"] >= 1,
                "queue position/ETA before grant")
        start = row["first_successful_start_s"]
        require(released["eta_s"] == round(start - released["at_s"], 3), "ETA at release")
        if channel["access"] == "directed":
            beacon = next((b for b in bursts if b["kind"] == "beacon" and b.get("step") == event["step"]), None)
            require(beacon and released["at_s"] == beacon["end_s"] and released["net_position"] == "assigned row"
                    and released["basis"] == "Current decoded grant; next grants unknown.", "HF grant observation")
        else:
            require(released["net_position"] is None and released["eta_s"] == 0 and
                    released["basis"] == "Idle check and voluntary backoff completed; no reserved turn.", "A1 release")
    waits = sorted(r["wait_s"] for r in queue)
    require(waits[math.ceil(.95 * len(waits)) - 1] == metrics["p95_wait_s"], "nearest-rank wait p95")


def check_comment_boundary(event, comment, expected_sizes):
    # Reuse the original framed document, replacing only the template greeting.
    from scribe import format as framing

    doc = framing.decode(base64.b64decode(event["stream_b64"], validate=True))
    for index, chunk in enumerate(doc):
        card = tplref.from_chunk(chunk)
        if card is not None:
            break
    else:
        raise ValueError("comment boundary fixture lost its template")
    envelope = event.get("envelope", {}).get("bytes", 0)
    # The bound under test is a freshly authored compact card, not a re-encoded
    # received keyed payload that preserves original field order.
    card.received_payload = None
    card.received_fields = ()
    for text, expected in zip((comment, comment + "."), expected_sizes):
        card.slots["greeting"] = text
        doc[index] = tplref.chunk(card)
        size = len(framing.encode(doc))
        require(size == expected and size + envelope in (112, 113), "comment burst boundary")


def main():
    totals = [0, 0, 0]
    ordered_streams = []
    for directory, prefix, count, turns, views in CORPORA:
        files = sorted((RESEARCH / directory).glob("*.json"))
        require(len(files) == count, f"{directory}: expected {count} JSONs, found {len(files)}")
        actual_turns = actual_views = 0
        for index, path in enumerate(files, 1):
            try:
                source = path.read_text()
                sheet = path.with_suffix(".md").read_text()
                require(not any(s in (source + sheet).lower() for s in BANNED), "prohibited callsign")
                data = json.loads(source)
                require(data["id"] == f"{prefix}-{index:02d}" and path.stem.startswith(data["id"].lower() + "-"), "scenario ID")
                peers = set(data["station_roles"])
                require(peers and peers <= STATIONS, "station allowlist")
                # The one busted call is quoted in X1-16 and X1-45 and cannot be a participant.
                allowed = peers | ({"WA4XAC"} if data["id"] in {"X1-16", "X1-45"} else set())
                inspect_calls(data, allowed)
                # URLs and the X1b document ID are not station identifiers.
                inspect_calls(re.sub(r"\]\([^)]+\)", "]", sheet).replace(data["id"], ""), allowed)
                require(all(set(row["stations"]) <= peers for row in data["log"]), "log owners")
                require(all(note["owner"] in peers for note in data["private_notes"]), "note owner")
                actual_views += check_events(data, peers, allowed)
                actual_turns += len(data["events"])
                if data["id"] == "X1-50":
                    check_comment_boundary(data["events"][8],
                                           "Clear on the ridge with the small vertical at sunset and steady again on the loop",
                                           (78, 79))
                if data["id"] == "X1b-02":
                    check_comment_boundary(data["events"][0],
                                           "Please keep the creek team on this net until base has copied the field report "
                                           "and the board marker at the north footbridge before the next roll call",
                                           (112, 113))
                if directory == "exchanges-x1b":
                    check_channel(data)
                    for event in data["events"]:
                        raw = base64.b64decode(event["stream_b64"], validate=True)
                        ordered_streams.append(f"{hashlib.sha256(raw).hexdigest()}  {path.name}#{event['step']}")
            except (ValueError, TypeError, KeyError, IndexError) as exc:
                raise ValueError(f"{path.name}: {exc}") from exc
        require((actual_turns, actual_views) == (turns, views), f"{directory}: got {actual_turns} turns and {actual_views} observations")
        for i, n in enumerate((count, actual_turns, actual_views)):
            totals[i] += n
    manifest = RESEARCH / "exchanges-x1b" / "stream-order.sha256"
    require(ordered_streams == manifest.read_text().splitlines(), "X1b stream bytes or step order differ from reviewed manifest")
    require(totals == [62, 631, 2612], f"corpus totals {totals}")
    print("62 scenarios / 631 turns / 2,612 station observations passed.")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
