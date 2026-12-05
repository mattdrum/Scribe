"""Reprice the #65 twenty-reply fixture; no protocol or RF implementation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scribe"))
from scribe import format as F, refs  # noqa: E402

SOURCE = "https://github.com/mattdrum/Scribe/blob/7495f1f2dd48bbf1a28dd6a25d58e3c677f721f7/research/phase3/forms/results.json"
SOURCE_SHA256 = "b30ee0b42e079e78fd7f6d168afecec4a18d44f1f13bf918e7676102235e3df7"
LAB_EXT = 4096  # Existing private experiment wrapper, never a new assignment.


def opaque(data):
    return F.Chunk("x", ext_id=LAB_EXT, data=data)


def emit(chunks):
    return F.encode(F.Doc(chunks), file=False)


def receipt(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def measure(fixture):
    data = fixture.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError("expected the exact #65 fixture at 7495f1f")
    src = json.loads(data)
    reply = src["reply_vectors"]
    source_form = bytes.fromhex(src["form_vectors"]["spotter"]["flat_SCRIBE"])
    parent_id = refs.full_digest(source_form)
    binding = bytes.fromhex(reply["cold_lab_handle_pin_hex"])
    assert len(binding) == 34 and binding[:2] == b"\x00\x07" and binding[2:] == parent_id
    spotter = F.decode(source_form)
    assert [c.type for c in spotter] == ["T", "F"]
    assert F.encode(spotter, file=False) == source_form
    binding_wire = emit([opaque(binding)])
    assert F.decode(binding_wire)[0].data == binding
    # Frame the two objects in the same outer stream. The separate source_form
    # remains the byte range hashed for the pin, not the whole combined stream.
    combined = emit([*spotter, opaque(binding)])
    unpacked = list(F.decode(combined))
    assert [c.type for c in unpacked] == ["T", "F", "x"]
    assert emit(unpacked[:2]) == source_form
    assert unpacked[2].data == binding
    assert refs.full_digest(emit(unpacked[:2])) == parent_id
    assert refs.full_digest(combined) != parent_id

    originals = sorted(reply["sequence_vectors"].values(), key=lambda x: x["lab_revision"])
    assert len(originals) == 20
    bodies = [bytes.fromhex(x["lab_hex"]) for x in originals]
    replies = [emit([opaque(body)]) for body in bodies]
    for wire, body, old in zip(replies, bodies, originals):
        assert F.decode(wire)[0].data == body
        assert len(body) == 9 and body[1:3] == binding[:2]
        values = F.decode(bytes.fromhex(old["real_F_hex"]))[0].values
        hail, wind, basis = body[-3:]
        assert values == [str(hail), str(wind), "estimated" if basis else "measured"]
    warm = sum(map(len, replies))
    assert warm == reply["lab_priced_in_existing_experimental_x_framing_20"]
    legacy_t = len(bytes.fromhex(reply["legacy_T_hex"]))
    legacy_f = sum(len(bytes.fromhex(x["real_F_hex"])) for x in originals)
    assert legacy_t + legacy_f == reply["actual_legacy_T_plus_20_independent_F_streams_bytes"]

    sizes = {
        "session_combined_broadcast": [len(combined), *map(len, replies)],
        "session_separate_broadcasts": [len(source_form), len(binding_wire), *map(len, replies)],
        "per_replier_independent_cold": [len(source_form), *([len(binding_wire)] * 20), *map(len, replies)],
        "stock_parent_form_plus_reply_template_and_fields": [
            len(source_form), legacy_t, *(len(bytes.fromhex(x["real_F_hex"])) for x in originals)],
    }
    no_loss = {n: {"stream_bytes": sum(s), "logical_streams": len(s)} for n, s in sizes.items()}
    assert no_loss["session_combined_broadcast"]["stream_bytes"] == 718
    assert no_loss["session_separate_broadcasts"]["stream_bytes"] == 721
    assert no_loss["per_replier_independent_cold"]["stream_bytes"] == 1538
    assert no_loss["stock_parent_form_plus_reply_template_and_fields"]["stream_bytes"] == 836
    # Sensitivity only; no assertion about radio rate, turnaround or delivery.
    rate = 20
    guard = 0.25
    for row in no_loss.values():
        row["illustrative_seconds_common_rate_and_guard"] = round(
            row["stream_bytes"] / rate + (row["logical_streams"] - 1) * guard, 3)
    # Fixed 20-reply fixture, synthetic late arrivals with the exact form
    # already cached. Price binding packets only, not a recovery protocol.
    shared = no_loss["session_combined_broadcast"]["stream_bytes"]
    all_cold = no_loss["per_replier_independent_cold"]["stream_bytes"]
    late = {str(n): shared + n * len(binding_wire) for n in (0, 1, 5, 10, 19, 20)}
    assert late == {"0": 718, "1": 761, "5": 933, "10": 1148, "19": 1535, "20": 1578}
    assert late["19"] < all_cold < late["20"]
    return {
        "source": SOURCE, "fixture_sha256": receipt(data)["sha256"], "reply_count": 20,
        "fixture_is_same_station_revisions": True, "measurement_scope": "SCRIBE stream bytes; opaque lab bodies, no RF",
        "reference_streams": {"parent_spotter_form": receipt(source_form), "standalone_binding": receipt(binding_wire),
                              "combined_form_binding": receipt(combined),
                              "reply_sizes_B": [len(x) for x in replies]},
        "ledger_B": {"stock_F_replies_only": legacy_f, "stock_reply_template": legacy_t,
                     "stock_T_plus_F": legacy_t + legacy_f, "common_parent_form": len(source_form),
                     "compact_warm_target_B": 9, "archived_lab_body_each": len(bodies[0]),
                     "lab_framed_replies_only": warm, "bare_binding_each": len(binding),
                     "standalone_framed_binding_each": len(binding_wire),
                     "framed_binding_increment_when_combined": len(combined) - len(source_form),
                     "shared_binding_body_only_setup_floor_including_form_and_framed_replies":
                         len(source_form) + len(binding) + warm,
                     "per_replier_body_only_setup_floor_including_form_and_framed_replies":
                         len(source_form) + 20*len(binding) + warm},
        "no_loss": no_loss, "time_model": {"external_model_only": True, "common_rate_Bps": rate,
                                         "same_gap_seconds": guard, "gaps": "one between logical streams"},
        "late_repliers_with_form_cached_B": late,
        "recovery_sensitivity_B": {
            "shared_plus_one_extra_full_form_and_binding": sum(sizes["session_combined_broadcast"]) + len(combined),
            "shared_plus_one_extra_binding_only_if_form_known": sum(sizes["session_combined_broadcast"]) + len(binding_wire)},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fixture", type=Path, required=True, help="Pinned #65 forms/results.json (7495f1f)")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    out = json.dumps(measure(a.fixture), indent=2, sort_keys=True) + "\n"
    if a.check:
        assert (HERE / "results.json").read_text() == out
        print("Phase 4 reply-binding ledger matches exact staged answers.")
    else:
        print(out, end="")


if __name__ == "__main__":
    main()
