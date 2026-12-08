"""Build the TUNE/TUNEX test vectors for the 0.2 starter library (0x95 TUNE, 0x96 TUNEX)."""
import json, os, sys, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tune_ref as T
import libfile
from tune_resolve import load_library, resolve
from libenc import ops_bytes
from libupdate import check_update
import editor_hybrid as E

lib = load_library()
OUT = os.path.join(HERE, "..", "vectors", "tune-vectors.json")


def _j(x):
    if isinstance(x, (list, tuple)):
        return [_j(y) for y in x]
    if isinstance(x, bytes):
        return x.hex()
    return x


def fallback_ops():
    # short original fallback: C5 E5 G5
    return ops_bytes([("NOTES", 0, [(0, 72, 100, 4), (4, 76, 100, 4), (4, 79, 100, 8)])])


def play_case(name, desc, wire, library=lib):
    ref, nxt = T.decode_ref(wire)
    assert nxt == len(wire)
    ops, status = resolve(ref, library)
    blob = ops_bytes(ops) if ops else b""
    return dict(name=name, kind="play", description=desc, wire_hex=wire.hex(), wire_bytes=len(wire),
                decoded={k: _j(v) for k, v in ref.items()}, resolved_ops=_j(ops),
                resolved_ops_hex=blob.hex(), resolved_ops_bytes=len(blob),
                result=status["played"], reason=status.get("reason"), title=status.get("title"))


vec = []
vec.append(play_case("tune_silent_night", "bare reference, id 1", T.encode_tune(1)))
vec.append(play_case("tune_morse_cq", "CW signature entry", T.encode_tune(12)))
vec.append(play_case("tune_two_tone_alert", "alert chime entry (TONE)", T.encode_tune(14)))
vec.append(play_case("tunex_tempo_transpose", "tempo 90 and transpose -3", T.encode_tunex(1, tempo=90, transpose=-3)))
vec.append(play_case("tunex_bars_1_to_2", "bars 1-2 only (inclusive)", T.encode_tunex(1, bars=(1, 2))))
vec.append(play_case("tunex_taps_pickup_bar0", "pickup is bar 0", T.encode_tunex(7, bars=(0, 0))))
vec.append(play_case("tunex_program_volume", "instrument and volume overrides", T.encode_tunex(5, program=19, volume=180)))
vec.append(play_case("tunex_unknown_id_inline_fallback", "unknown id 200 with inline notes: plays the fallback",
                     T.encode_tunex(200, fallback_ops=fallback_ops())))
vec.append(play_case("tunex_unknown_id_title_only", "unknown id with a title only: silent",
                     T.encode_tunex(300, title="Carol of the Bells")))
vec.append(play_case("tune_unknown_id", "unknown id 200, no fallback: silent, card valid", T.encode_tune(200)))

# new starter tunes (ids 17+): Christmas, patriotic, bluegrass (NMD source), classical, original ham jingle
vec.append(play_case("tune_joy_to_the_world", "new tune, id 17, bare reference", T.encode_tune(17)))
vec.append(play_case("tune_star_spangled_banner_pickup", "new tune with pickup, id 30; pickup is bar 0",
                     T.encode_tunex(30, bars=(0, 2))))
vec.append(play_case("tune_cripple_creek", "new bluegrass fiddle tune from the Nottingham Music Database, id 72",
                     T.encode_tune(72)))
vec.append(play_case("tune_row_row_tpq12", "new tune with triplets, stored with tpq 12, id 51", T.encode_tune(51)))
vec.append(play_case("tune_pomp_and_circumstance", "new graduation tune, id 66", T.encode_tune(66)))
vec.append(play_case("tune_net_open_jingle", "new original ham jingle, id 92", T.encode_tune(92)))

# retired id: same library with id 16 marked retired
lib_ret = copy.deepcopy(lib)
lib_ret["entries"][16]["retired"] = True
vec.append(dict(play_case("tune_retired_id", "retired id 16, no fallback: silent", T.encode_tune(16), lib_ret),
                library_change="id 16 marked retired"))
vec.append(dict(play_case("tunex_retired_id_inline_fallback", "retired id 16 with inline notes: plays the fallback",
                          T.encode_tunex(16, fallback_ops=fallback_ops()), lib_ret),
                library_change="id 16 marked retired"))

# unknown flag bit skipped by len: TUNEX id 1, flags = bit7 + an unknown 3-byte field, then a TUNE after it
inner = T.uleb(1) + bytes([0x80]) + bytes([0x02, 0xAA, 0xBB])
tunex_unknown = bytes([T.TUNEX]) + T.uleb(len(inner)) + inner
stream = tunex_unknown + T.encode_tune(12)
r1, p1 = T.decode_ref(stream, 0)
r2, p2 = T.decode_ref(stream, p1)
assert p2 == len(stream) and r2["id"] == 12
ops1, st1 = resolve(r1, lib)
vec.append(dict(name="tunex_unknown_flag_bit_skipped", kind="parse",
                description="TUNEX with reserved flag bit 7 and 3 unknown bytes; len skips them; the next op is read",
                wire_hex=stream.hex(), wire_bytes=len(stream),
                decoded=[{k: _j(v) for k, v in r1.items()}, {k: _j(v) for k, v in r2.items()}],
                next_offsets=[p1, p2], result=st1["played"]))

# id 0 rejected
for nm, w in (("tune_id0_rejected", bytes([T.TUNE, 0])), ("tunex_id0_rejected", bytes([T.TUNEX, 2, 0, 0]))):
    try:
        T.decode_ref(w)
        raise SystemExit("id 0 accepted")
    except ValueError as e:
        vec.append(dict(name=nm, kind="reject", description="id 0 is reserved", wire_hex=w.hex(), error=str(e)))

# library update that reuses an id rejected
old = lib
bad = copy.deepcopy(lib)
bad["entries"][9] = dict(bad["entries"][10])  # id 9 now names another tune
ok_bad, prob = check_update(old, bad)
assert not ok_bad
good = copy.deepcopy(lib)
NEXT = max(lib["entries"]) + 1
good["entries"][NEXT] = dict(lib["entries"][9]); good["entries"][NEXT]["title"] = "CQ Fanfare (alt)"
ok_good, _ = check_update(old, good)
assert ok_good
vec.append(dict(name="library_update_reuses_id_rejected", kind="library_update",
                description="an update that gives id 9 a different tune is rejected; appending the next free id (max id + 1) is accepted",
                reuse_case=dict(changed_id=9, accepted=ok_bad, problems=prob),
                append_case=dict(new_id=NEXT, accepted=ok_good)))

# hybrid editor: unchanged -> id, edited -> notes
p = E.TunePlacement.from_library(4)
w_stock = p.to_wire()
p.change_pitch(0, p.resolved_events(lib)[-1][2][0][1] + 2, lib)
w_edit = p.to_wire()
vec.append(dict(name="editor_hybrid_amazing_grace", kind="editor",
                description="stock Amazing Grace is written as an id; after one note edit it is written as plain ops",
                stock_wire_hex=w_stock.hex(), stock_bytes=len(w_stock),
                edited_wire_hex=w_edit.hex(), edited_bytes=len(w_edit)))

json.dump(dict(note="0.2 codes: 0x95 TUNE, 0x96 TUNEX. Library 14, starter version 1 (ids 1-" + str(max(lib["entries"])) + "). "
                    "Resolved ops use the existing audio op names.", vectors=vec),
          open(OUT, "w"), indent=1, ensure_ascii=False)
for v in vec:
    print(v["name"], v.get("wire_hex", ""), v.get("result", v.get("error", "")))
print(len(vec), "vectors")
