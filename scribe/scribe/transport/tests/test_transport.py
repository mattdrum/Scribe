import random
import zlib
from pathlib import Path

import pytest

from scribe.transport import Receiver, Sender, auto_repair, lora_toa, parse_repair, rs, wire
from scribe.transport.endtoend import session
from scribe.transport.loss import Channel
from scribe.transport import mc
from scribe.transport.presets import LORA, LoRaPreset, PRESETS, resolve_mtu
from scribe.transport.progressive import salvage, salvage_slot

DATA = Path(__file__).parent.parent / "data"
SAMPLES = {p.stem: p.read_bytes() for p in sorted(DATA.glob("*.bin"))}


def feed_all(rc, pkts, t0=0.0, dt=1.0):
    out = None
    for i, p in enumerate(pkts):
        for e in rc.feed(p, t0 + i * dt):
            if e.kind == "complete":
                out = e
    return out


# ------------------------------------------------------------------------------------------ Reed-Solomon
@pytest.mark.parametrize("k,m,s", [(1, 3, 8), (2, 2, 16), (5, 5, 33), (11, 8, 100), (30, 30, 20), (100, 100, 7)])
def test_rs_any_k_of_n(k, m, s):
    rnd = random.Random(k * 100 + m)
    data = [bytes(rnd.randrange(256) for _ in range(s)) for _ in range(k)]
    allsh = {i: data[i] for i in range(k)}
    for j in range(m):
        allsh[k + j] = rs.parity_shard(data, k + j)
    for _ in range(30):
        pick = rnd.sample(range(k + m), k)
        assert rs.solve(k, {i: allsh[i] for i in pick}) == data
    assert rs.solve(k, {i: allsh[i] for i in list(allsh)[:k - 1]}) is None if k > 1 else True


def test_rs_parity_indices_are_independent_of_order():
    data = [bytes([i] * 10) for i in range(4)]
    assert rs.parity_shard(data, 200) == rs.parity_shard(list(data), 200)       # lazily generated, any index


# ------------------------------------------------------------------------------------------ wire format
def test_wire_roundtrip():
    for p in (wire.Part(0xABCD, 3, 9, b"hello", src=7, crc=True, ptr=5),
              wire.Part(1, 0, 2, b"x" * 100),
              wire.Part(1, 5, 2, b"y" * 40, pad=3),
              wire.Part(1, 5, 2, b"y" * 40, pad=300)):
        q = wire.parse(wire.encode_part(p))
        assert (q.msgid, q.idx, q.k, q.payload, q.src, q.ptr, q.pad) == (p.msgid, p.idx, p.k, p.payload, p.src, p.ptr, p.pad)
    s = wire.parse(wire.encode_single(wire.Single(b"abc", 9, True)))
    assert s.data == b"abc" and s.src == 9
    n = wire.parse(wire.encode_nack(wire.Nack(5, 7, 3, frozenset({0, 2, 9}), src=1)))
    assert (n.msgid, n.k, n.need, set(n.have), n.src) == (5, 7, 3, {0, 2, 9}, 1)
    assert wire.parse(wire.encode_done(wire.Done(77))).msgid == 77


def test_wire_crc8_detects_and_unknown_version():
    pk = bytearray(wire.encode_part(wire.Part(1, 0, 2, b"payload", crc=True)))
    pk[-3] ^= 0x10
    with pytest.raises(wire.WireError):
        wire.parse(bytes(pk))
    u = wire.parse(bytes([0x10 | 0x00]) + b"zz")       # transport version 1
    assert isinstance(u, wire.Unknown) and "Upgrade" in u.reason
    assert isinstance(wire.parse(bytes([0x80, 1, 2])), wire.Unknown)   # reserved kind


def test_single_packet_fast_path_is_one_byte():
    d = SAMPLES["qsl_fields"]
    s = Sender(d, "meshtastic")
    pk = s.initial_packets()
    assert len(pk) == 1 and len(pk[0]) == len(d) + 1
    r = Receiver()
    e = feed_all(r, pk)
    assert e.data == d and e.info["via"] == "single"
    # a duplicate (retransmit, mesh rebroadcast) is not delivered twice
    assert [x for x in r.feed(pk[0], 5.0) if x.kind == "complete"] == []


def test_ascii85_armor_is_legal_for_aprs_text():
    rnd = random.Random(2)
    for n in range(0, 54):
        b = bytes(rnd.randrange(256) for _ in range(n))
        t = wire.armor85(b)
        assert wire.dearmor85(t) == b
        assert not set(t) & set("|~{ ")
    assert len(wire.armor85(bytes(53))) == 67


# ------------------------------------------------------------------------------------------ presets and sizing
def test_presets():
    assert resolve_mtu("meshtastic")[0] == 225 and 225 + 8 == 233       # DATA_PAYLOAD_LEN
    assert resolve_mtu("meshcore")[0] == 165 == 184 - 16 - 3             # MAX_GROUP_DATA_LENGTH
    assert resolve_mtu("ax25-256")[0] == 256 and resolve_mtu("qr-v40")[0] == 2953
    assert resolve_mtu("aprs") == (53, "ascii85")
    assert resolve_mtu(100) == (100, "binary")


@pytest.mark.parametrize("mtu", ["meshtastic", "meshcore", "aprs", "ax25-256", "qr-v40", 60, 100, 400])
@pytest.mark.parametrize("repair", [0, "25%", "50%", "auto", "2n"])
@pytest.mark.parametrize("crc,src", [(False, None), (True, 3)])
def test_every_packet_fits_mtu_and_roundtrips_under_loss(mtu, repair, crc, src):
    for name, d in SAMPLES.items():
        s = Sender(d, mtu, repair=repair, crc=crc, src=src, msgid=0x1234)
        pk = s.initial_packets()
        assert max(map(len, pk)) <= s.mtu, (name, mtu)
        if s.single:
            assert feed_all(Receiver(), pk).data == d
            continue
        rnd = random.Random(zlib.crc32(f"{name}{mtu}{repair}".encode()))
        order = list(range(len(pk)))
        rnd.shuffle(order)
        keep = order[:s.k]                                   # exactly k arrive, out of order: always enough
        r = Receiver(nack="off")
        out = feed_all(r, [pk[i] for i in keep])
        assert out is not None and out.data == d, (name, mtu, repair)


def test_overhead_numbers():
    s = Sender(SAMPLES["sar_map"], "meshtastic", msgid=1)
    pk = s.initial_packets()
    assert s.k == 11 and sum(map(len, pk)) - len(SAMPLES["sar_map"]) <= 6 * 11
    assert len(Sender(SAMPLES["sar_map"], "meshtastic", repair="25%", msgid=1).initial_packets()) == 14


def test_too_large_message_is_refused_clearly():
    with pytest.raises(ValueError, match="maximum is 254"):
        Sender(bytes(60000), 200)


def test_auto_repair_meets_target():
    from scribe.transport.sender import binom_tail_ge
    for k in (2, 5, 11, 40):
        for p in (0.05, 0.2, 0.4):
            m = auto_repair(k, p, 0.99)
            assert binom_tail_ge(k + m, 1 - p, k) >= 0.99
            if m:
                assert binom_tail_ge(k + m - 1, 1 - p, k) < 0.99
    assert parse_repair("25%", 11) == 3 and parse_repair(0.5, 11) == 6 and parse_repair("3n", 11) == 3 and parse_repair(0, 11) == 0


# ------------------------------------------------------------------------------------------ reassembly robustness
def test_duplicates_out_of_order_and_interleaved_messages():
    a = Sender(SAMPLES["sar_map"], "meshcore", repair="25%", msgid=1, src=1)
    b = Sender(SAMPLES["tree_anim"], "meshcore", repair="25%", msgid=1, src=2)       # same msgid, different sender
    pa, pb = a.initial_packets(), b.initial_packets()
    mix = pa + pb + pa[:5] + pb[:3]                  # duplicates
    random.Random(4).shuffle(mix)
    r = Receiver(nack="off")
    got = {}
    for i, p in enumerate(mix):
        for e in r.feed(p, float(i)):
            if e.kind == "complete":
                got[e.key[0]] = e.data
    assert got == {1: SAMPLES["sar_map"], 2: SAMPLES["tree_anim"]}
    assert r.stats["dup"] > 0


def test_corrupted_packet_with_crc_is_dropped_not_decoded():
    s = Sender(SAMPLES["sar_map"], "meshtastic", crc=True, msgid=2, repair="25%")
    pk = s.initial_packets()
    bad = bytearray(pk[3]); bad[10] ^= 0xFF
    pk[3] = bytes(bad)
    r = Receiver(nack="off")
    out = feed_all(r, pk)
    assert out is not None and out.data == SAMPLES["sar_map"]       # parity covered the dropped fragment
    assert r.stats["bad"] == 1


def test_conflicting_geometry_is_ignored():
    s = Sender(SAMPLES["sar_map"], "meshtastic", msgid=3)
    pk = s.initial_packets()
    r = Receiver(nack="off")
    r.feed(pk[0], 0)
    evil = wire.encode_part(wire.Part(3, 1, s.k, b"short"))         # same key, different shard length
    ev = r.feed(evil, 1)
    assert any(e.kind == "notice" for e in ev) and r.stats["conflicts"] == 1
    assert feed_all(r, pk[1:], 2).data == SAMPLES["sar_map"]


def test_memory_caps_and_ttl():
    r = Receiver(nack="off", max_msgs=2, ttl=100)
    evs = []
    for mid in range(5):
        s = Sender(SAMPLES["sar_map"], "meshtastic", msgid=mid)
        evs += r.feed(s.initial_packets()[0], float(mid))
    assert len(r.slots) <= 2 and r.stats["evicted"] == 3
    assert [e for e in evs if e.kind == "dropped"]
    ev = r.poll(1000.0)
    assert len([e for e in ev if e.kind == "expired"]) == 2 and not r.slots
    r2 = Receiver(nack="off", max_bytes=500)
    for mid in range(4):
        r2.feed(Sender(SAMPLES["sar_map"], "meshtastic", msgid=mid).initial_packets()[0], float(mid))
        r2.feed(Sender(SAMPLES["sar_map"], "meshtastic", msgid=mid).initial_packets()[1], float(mid))
    assert sum(s.nbytes() for s in r2.slots.values()) <= 500


def test_late_repair_after_completion_is_ignored():
    s = Sender(SAMPLES["sar_map"], "meshtastic", repair="25%", msgid=5)
    pk = s.initial_packets()
    r = Receiver(nack="off")
    assert feed_all(r, pk[:s.k]).data == SAMPLES["sar_map"]
    ev = r.feed(pk[-1], 99.0)
    assert not [e for e in ev if e.kind == "complete"]


# ------------------------------------------------------------------------------------------ NACK repair
def drive(s, r, drop_first, now0=0.0):
    """Send packets (dropping the listed indices), then run receiver timers and answer NACKs until done."""
    pk = s.initial_packets()
    t = now0
    complete = None
    for i, p in enumerate(pk):
        t += 1.0
        if i in drop_first:
            continue
        for e in r.feed(p, t):
            complete = complete or (e if e.kind == "complete" else None)
    log = []
    for _ in range(50):
        if complete:
            break
        w = r.next_wakeup()
        if w is None:
            break
        t = max(t, w)
        for e in r.poll(t):
            if e.kind == "send":
                log.append(e)
                for rp in s.on_control(e.data, t):
                    t += 1.0
                    for e2 in r.feed(rp, t):
                        if e2.kind == "complete":
                            complete = e2
    return complete, log


def test_nack_on_demand_parity_repairs_losses():
    s = Sender(SAMPLES["sar_map"], "meshtastic", msgid=7)
    r = Receiver(seed=1)
    done, log = drive(s, r, {2, 5, 6})
    assert done and done.data == SAMPLES["sar_map"]
    assert len(log) == 1 and log[0].info["need"] >= 3                 # one NACK asked for N more, not a bitmap of names
    assert done.info["via"] == "fec"


def test_nack_selective_repeat_resends_exact_fragments():
    s = Sender(SAMPLES["sar_map"], "meshtastic", msgid=8, on_demand=False)
    r = Receiver(seed=1, margin=False)
    done, log = drive(s, r, {1, 4})
    assert done and done.data == SAMPLES["sar_map"] and done.info["via"] == "data"
    n = wire.parse(log[0].data)
    assert n.need == 2 and 1 not in n.have and 0 in n.have


def test_nack_backoff_and_attempt_limit():
    s = Sender(SAMPLES["sar_map"], "meshtastic", msgid=9)
    r = Receiver(seed=2, max_nacks=3, idle_min=5, nack_min_interval=1)
    pk = s.initial_packets()
    for i, p in enumerate(pk[:4]):
        r.feed(p, float(i))
    times = []
    t = 3.0
    for _ in range(200):
        w = r.next_wakeup()
        if w is None:
            break
        t = w
        times += [t for e in r.poll(t) if e.kind == "send"]
    assert len(times) == 3                                  # gives up after max_nacks
    gaps = [b - a for a, b in zip(times, times[1:])]
    assert gaps[1] > gaps[0]                                # exponential backoff


def test_nack_global_rate_limit_across_messages():
    r = Receiver(seed=3, nack_min_interval=30, idle_min=1)
    for mid in range(3):
        for p in Sender(SAMPLES["sar_map"], "meshtastic", msgid=mid).initial_packets()[:3]:
            r.feed(p, 0.0)
    sent = []
    for t in range(0, 80, 1):
        sent += [t for e in r.poll(float(t)) if e.kind == "send"]
    assert all(b - a >= 30 for a, b in zip(sent, sent[1:]))


def test_broadcast_mode_sends_at_most_one_nack_and_is_suppressed_by_overheard_nack():
    pk = Sender(SAMPLES["sar_map"], "meshtastic", msgid=11).initial_packets()
    a = Receiver(nack="broadcast", seed=1, bcast_jitter=30)
    for i, p in enumerate(pk[:6]):
        a.feed(p, float(i))
    sent = []
    for t in range(0, 2000, 5):
        sent += a.poll(float(t))
    assert len([e for e in sent if e.kind == "send"]) == 1
    b = Receiver(nack="broadcast", seed=2)
    for i, p in enumerate(pk[:6]):
        b.feed(p, float(i))
    heard = wire.encode_nack(wire.Nack(11, 11, 8, frozenset(range(6))))        # someone asked for 8 >= our 5
    b.feed(heard, 10.0)
    assert not [e for e in b.poll(1000.0) if e.kind == "send"]


def test_nack_off_never_transmits():
    pk = Sender(SAMPLES["sar_map"], "meshtastic", msgid=12).initial_packets()
    r = Receiver(nack="off")
    for i, p in enumerate(pk[:4]):
        r.feed(p, float(i))
    assert r.next_wakeup() is None and not [e for e in r.poll(60.0) if e.kind == "send"]


def test_done_stops_sender_and_repair_budget_is_capped():
    s = Sender(SAMPLES["sar_map"], "meshtastic", msgid=13, max_repair_frac=0.5)
    n = wire.encode_nack(wire.Nack(13, s.k, 8, frozenset()))
    first = s.on_control(n)
    assert len(first) == 6                                  # capped at ceil(0.5 * 11), floor of 4 packets for tiny messages
    assert s.on_control(n) == []                            # budget exhausted
    s2 = Sender(SAMPLES["sar_map"], "meshtastic", msgid=14)
    s2.on_control(wire.encode_done(wire.Done(14)))
    assert s2.on_control(wire.encode_nack(wire.Nack(14, s2.k, 2, frozenset()))) == []
    s3 = Sender(SAMPLES["sar_map"], "meshtastic", msgid=15, min_repair_interval=20)
    assert s3.on_control(wire.encode_nack(wire.Nack(15, s3.k, 2, frozenset())), now=0.0)
    assert s3.on_control(wire.encode_nack(wire.Nack(15, s3.k, 2, frozenset())), now=5.0) == []      # coalesced
    assert s3.on_control(wire.encode_nack(wire.Nack(99, s3.k, 2, frozenset())), now=50.0) == []     # not our message


def test_receiver_sends_done_after_a_repair():
    s = Sender(SAMPLES["sar_map"], "meshtastic", msgid=16)
    r = Receiver(seed=1)
    pk = s.initial_packets()
    t = 0.0
    for i, p in enumerate(pk):
        t += 1
        if i != 3:
            r.feed(p, t)
    t = r.next_wakeup()
    nack = [e for e in r.poll(t) if e.kind == "send"][0]
    evs = []
    for rp in s.on_control(nack.data, t):
        evs += r.feed(rp, t + 1)
    assert [e for e in evs if e.kind == "complete"] and [e for e in evs if e.kind == "send" and e.text == "DONE"]


# ------------------------------------------------------------------------------------------ progressive render
def chunked_stream():
    from scribe.format import encode
    from scribe.svgio import compile_svg
    svg = Path(__file__).parents[3] / "samples" / "map.svg"
    if not svg.exists():
        pytest.skip("samples/map.svg not available")
    return encode(compile_svg(svg.read_text(), max_chunk=100))


def test_progressive_salvage_keeps_whole_chunks_and_states_what_is_missing(tmp_path):
    b = chunked_stream()
    s = Sender(b, "meshcore", msgid=21)
    pk = s.initial_packets()
    assert all(p is not None for p in s.ptrs[:1]) and s.ptrs[0] == 3       # header ends at byte 3
    r = Receiver(nack="off")
    for i, p in enumerate(pk):
        if i not in (3, 7):
            r.feed(p, float(i))
    sv = salvage_slot(next(iter(r.slots.values())))
    assert sv.missing == [3, 7] and not sv.complete
    assert "PARTIAL" in sv.notice and "2 missing" in sv.notice and "Rendering available data" in sv.notice
    assert sum(1 for c in sv.chunks if c[3] == "ok") >= 5                  # re-synchronised after each gap
    from scribe.format import decode
    d = sv.doc()
    assert any("PARTIAL" in w for w in d.warnings)
    assert len(d) >= 5                                                       # decoded chunks
    from scribe.render import render_png
    info = {}
    render_png(d, str(tmp_path / "p.png"), info=info)
    assert (tmp_path / "p.png").stat().st_size > 1000 and any("PARTIAL" in n for n in info["notices"])


def test_progressive_complete_message_has_no_notice():
    b = chunked_stream()
    s = Sender(b, "meshcore", msgid=22)
    r = Receiver(nack="off")
    sh = {i: s.shards[i] for i in range(s.k)}
    sv = salvage(sh, s.k, s.s, s.tail, {i: p for i, p in enumerate(s.ptrs) if p is not None})
    assert sv.complete and sv.notice == "" and sv.stream == b


def test_progressive_partial_alpha_header_keeps_the_drawing_pass():
    from scribe import format as F
    draw = F.Chunk("D", pass_=3, ops=[("FILL", 1), ("RECT", (4, 5), 20, 10)])
    doc = F.Doc([draw])
    doc.libset = 0
    doc.libs = ((1, 1, b"ab"),)
    stream = F.encode(doc)
    # The explicit alpha library list ends at byte 8. Lose its four-byte entry.
    shards = [stream[i:i + 4] for i in range(0, len(stream), 4)]
    saved = salvage({i: s for i, s in enumerate(shards) if i != 1},
                    len(shards), 4, len(shards[-1]), {2: 0})
    assert not saved.header_known and "PARTIAL" in saved.notice
    assert saved.stream == bytes([F.CORE_VERSION, 0, F.DEFAULT_LIBSET]) + stream[8:]
    assert list(saved.doc()) == [draw]


def test_progressive_without_first_fragment_has_no_recoverable_chunks():
    b = chunked_stream()
    s = Sender(b, "meshcore", msgid=23)
    sh = {i: s.shards[i] for i in range(1, s.k)}
    sv = salvage(sh, s.k, s.s, s.tail, {i: p for i, p in enumerate(s.ptrs) if p is not None})
    assert not sv.header_known and "header not received" in sv.notice
    assert not sv.complete and "PARTIAL" in sv.notice
    assert not sv.chunks and not sv.doc()


# ------------------------------------------------------------------------------------------ airtime
def test_lora_airtime_known_values():
    # Semtech AN1200.13 worked example (SF7, 125 kHz, CR4/5, 20 B, 8-symbol preamble): 56.6 ms
    assert abs(lora_toa(20, LoRaPreset("x", 7, 125, 5, preamble=8)) - 0.0566) < 0.0006
    # Meshtastic LongFast / MediumFast, 16-symbol preamble, same formula as RadioInterface::getPacketTime
    assert abs(lora_toa(16, LORA["LongFast"]) - 0.354) < 0.002
    assert abs(lora_toa(237, LORA["LongFast"]) - 2.034) < 0.003
    assert abs(lora_toa(237, LORA["MediumFast"]) - 0.601) < 0.002


# ------------------------------------------------------------------------------------------ simulation agrees with the real objects
def test_loss_channels_hit_their_average_rate():
    for kind in ("random", "burst"):
        ch = Channel(kind, 0.2, random.Random(1))
        n = sum(ch.lost() for _ in range(200000)) / 200000
        assert abs(n - 0.2) < 0.01, (kind, n)
    ch = Channel("burst", 0.2, random.Random(1), burst=4.0)
    seq = [ch.lost() for _ in range(200000)]
    runs, cur = [], 0
    for x in seq:
        if x:
            cur += 1
        elif cur:
            runs.append(cur); cur = 0
    assert abs(sum(runs) / len(runs) - 4.0) < 0.3


def test_time_channel_rates_and_decorrelation():
    from scribe.transport.loss import TimeChannel
    ch = TimeChannel("burst", 0.2, random.Random(5), 10.0)
    close = [ch.lost_at(i * 1.0) for i in range(100000)]
    assert abs(sum(close) / len(close) - 0.2) < 0.02
    ch = TimeChannel("burst", 0.2, random.Random(5), 10.0)
    far = [ch.lost_at(i * 500.0) for i in range(20000)]
    pairs = sum(1 for a, b in zip(far, far[1:]) if a and b) / (sum(far) or 1)
    assert pairs < 0.3                                  # 500 s apart: nearly independent (0.2 expected)


def test_fast_model_matches_real_objects():
    d = SAMPLES["sar_map"]
    n = 150
    real = [session(d, repair=0, kind="random", p=0.2, seed=i) for i in range(n)]
    ok_real = sum(r["ok"] for r in real) / n
    pk_real = sum(r["data_pkts"] for r in real) / n
    fast = mc.run_cell(11, 0, "random", 0.2, "nack-fec", 4000, 3)
    assert abs(ok_real - fast["delivered"]) < 0.05
    assert abs(pk_real - fast["mean_data_pkts"]) < 1.0


def test_fec_beats_no_repair_and_plain_repetition():
    k = 11
    base = mc.run_cell(k, 0, "random", 0.1, "none", 4000, 1)["delivered"]
    fec = mc.run_cell(k, 3, "random", 0.1, "fec", 4000, 1)["delivered"]
    rep = mc.run_cell(k, 0, "random", 0.1, "rep2", 4000, 1)["delivered"]
    assert fec > base + 0.3
    # 3 parity packets (+27% airtime) already match sending everything twice (+100%)
    assert fec > rep - 0.03


def test_end_to_end_duty_cycle_pacing_slows_delivery():
    d = SAMPLES["tree_anim"]
    fast = session(d, p=0.0, duty=1.0)
    slow = session(d, p=0.0, duty=0.01, horizon=1e6)
    assert fast["ok"] and slow["ok"] and slow["time"] > 20 * fast["time"]
