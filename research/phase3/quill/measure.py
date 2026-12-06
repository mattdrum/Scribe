#!/usr/bin/env python3
"""Offline-only research; no GPIO/audio device/radio I/O. Requires pinned QUILL #4."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import struct
import sys
import wave
import zlib

REF = "9275dab03f7a77641455fc59c16d013a03c649e3"
KEY = (3, 4, 5)


def gate_control(profile, frame_kind, candidate, *, mask=0x92, lane=1, generation=128,
                 current_generation=128, cycle=0, current_cycle=0, synchronized=True,
                 committed=True, ack_count=1, lease_live=True):
    """Policy oracle with symbolic profile/kind, NOT an assignment or operational parser."""
    if profile != "HF_RESERVATION_KNOWN" or frame_kind != "BEACON":
        return "no_grant:scope"
    if not synchronized or not committed or not lease_live:
        return "no_grant:authority"
    if (generation, cycle) != (current_generation, current_cycle):
        return "no_grant:stale_or_unbound"
    if len(candidate) != 8:
        return "no_grant:length"
    lanes = [i for i in range(9) if mask & (1 << i)]
    if len(lanes) not in (2, 3) or lane not in lanes:
        return "no_grant:map"
    station, ack, control, start, duration = struct.unpack("!HBBHH", candidate)
    index = control & 3
    if index >= len(lanes):
        return "no_grant:index"
    # This fixture models unavailable references, not final ACK-index semantics.
    if ack != 255 and ack >= ack_count:
        return "no_grant:ack_index"
    if duration == 0 or start + duration > 900:
        return "no_grant:time_for_90s_research_fixture"
    return dict(lane=lanes[index], station=station, priority=(control >> 5) & 3,
                phy=(control >> 3) & 3, direction=control >> 7,
                action="structure_only_no_TX")


def control_vectors():
    sample = struct.pack("!HBBHH", 0x314, 0, 0xBA, 300, 200)
    def run(name, expect, *, profile="HF_RESERVATION_KNOWN", kind="BEACON", raw=sample, **ctx):
        got = gate_control(profile, kind, raw, **ctx)
        assert got == expect, (name, got, expect)
        return dict(name=name, input_hex=raw.hex(), profile=profile, kind=kind, context=ctx,
                    expected=expect)
    accepted = dict(lane=7, station=0x314, priority=1, phy=3, direction=1,
                    action="structure_only_no_TX")
    covered = [
        run("map_index", accepted),
        run("ignore_grant_and_map_padding", accepted, raw=sample[:3]+bytes([0xBE])+sample[4:],
            mask=0xFE92),
        run("vhf_schedule_nonactionable", "no_grant:scope", profile="VHF_RESERVED", kind="SCHEDULE"),
        run("legacy_shape_not_negotiation", "no_grant:scope", profile="LEGACY_ABSOLUTE"),
        run("unknown_bootstrap", "no_grant:scope", profile="UNKNOWN_DISCRIMINATOR"),
        run("absent_bootstrap", "no_grant:scope", profile="ABSENT"),
        run("reserved_unreserved_grant_discriminator_no_parse", "no_grant:scope",
            profile="RESERVED_FUTURE"),
        run("truncated_or_wrong_width", "no_grant:length", raw=sample[:-1]),
        run("two_lane_index_two", "no_grant:index", mask=0x82),
        run("index_three", "no_grant:index", raw=sample[:3]+bytes([0xBB])+sample[4:]),
        run("map_omits_origin", "no_grant:map", lane=8),
        run("unavailable_ack_index", "no_grant:ack_index", ack_count=0),
        run("beacon_not_committed", "no_grant:authority", committed=False),
        run("clock_reference_lost", "no_grant:authority", synchronized=False),
        run("holdover_is_not_grant", "no_grant:authority", lease_live=False),
        run("ambiguous_authority_wrap", "no_grant:stale_or_unbound",
            generation=0xffffffff, current_generation=0),
        run("fresh_generation_aliases_echo_low_octet", "no_grant:stale_or_unbound",
            generation=0x000000ff, current_generation=0x1ff),
        run("reboot_lost_known_clock", "no_grant:authority", synchronized=False, generation=0,
            current_generation=0),
        run("takeover_invalidates_old_grant", "no_grant:stale_or_unbound", current_generation=129),
        run("wrong_cycle", "no_grant:stale_or_unbound", cycle=65535, current_cycle=0),
        run("grant_overrun", "no_grant:time_for_90s_research_fixture",
            raw=struct.pack("!HBBHH", 0x314,0,0xBA,850,200)),
    ]
    return covered


def research_boot_vectors():
    """Historical common prefix/admission counting only; explicit bounded ceiling before building tails."""
    metric_prefix = struct.Struct("!BBBBHIHIHHHBIBBB")
    assert metric_prefix.size == 30
    out = []
    for name, backup, admission, grant, status, resize, expect in (
        ("minimum",0,0,0,0,0,"well_framed_research_only"),
        ("bounds_at_candidate",2,12,6,3,0,"well_framed_research_only"),
        ("bounds_past_candidate",2,13,6,3,0,"count_limit"),
        ("admission_status_unknown",2,1,0,4,0,"unknown_admission_status"),
        ("truncated_tail",2,1,1,0,-1,"tail_length"),
    ):
        # Each content byte is synthetic. This does NOT instantiate the V1 reservation-tail layout.
        raw = metric_prefix.pack(0,0,0,0,1,128,0,0,900,300,200,0,0x314,
                                 backup,admission,grant)
        raw += bytes(4*backup) + (bytes(5)+bytes([status]))*admission + bytes(8*grant)
        if resize:
            raw = raw[:resize]
        frame = raw + struct.pack("!I",zlib.crc32(raw))
        B,A,G = raw[27:30]
        got = ("count_limit" if B>3 or A>12 or G>6 else
               "tail_length" if len(frame) != 34+4*B+6*A+8*G else
               "unknown_admission_status" if any(raw[30+4*B+6*j+5]>3 for j in range(A)) else
               "well_framed_research_only")
        assert got == expect,(name,got,expect)
        out.append(dict(name=name,input_hex=frame.hex(),expected=expect))
    return out


def opaque_vectors(t):
    ledger, vectors = [], []
    for N in [0, 1, 112, 113, 1000, 1792]:
        body = bytes(i % 251 for i in range(N))
        row = dict(bytes=N)
        for compact in (False, True):
            fmt = "compact" if compact else "explicit"
            binding = KEY[:2] if compact else None
            tx = t.Transfer(body, KEY, 4, compact=compact)
            frames = tx.frames
            inbox = t.Inbox()
            deliveries, masks = [], []
            for i in reversed(range(len(frames))):
                ack, data = inbox.accept(frames[i], binding=binding)
                tx.apply_ack(ack)
                masks.append(t.read_ack(ack)[1])
                if data is not None:
                    deliveries.append(data)
            assert deliveries == [body] and tx.confirmed
            assert inbox.accept(frames[0], binding=binding)[1] is None
            if compact:
                try:
                    t.Inbox().accept(frames[0], binding=(KEY[0], KEY[1]+1))
                    raise AssertionError("wrong binding accepted")
                except ValueError:
                    pass
            row[fmt] = dict(wire=sum(map(len,frames)), ack_each=len(ack),
                            fragments=len(frames), phy_padded_bytes=(124 if compact else 134)*len(frames))
            if N in (0,113):
                vectors.append(dict(name=f"{fmt}_reverse_{N}",body_sha256=sha256(body).hexdigest(),
                                    frames_hex=[f.hex() for f in frames], expected_ack_masks=masks,
                                    binding=binding))
        ledger.append(row)
    # Input provenance is generated, not a historical failure capture.
    for compact in (False,True):
        for mode in ("whole_crc", "declared_length"):
            body=b"01234567"*15
            tx=t.Transfer(body,KEY,4,compact=compact)
            binding=KEY[:2] if compact else None
            batch=[]
            for frame in tx.frames:
                raw=bytearray(frame[:-4])
                if mode=="whole_crc":
                    raw[(t.COMPACT.size if compact else t.DATA.size)-1]^=1
                elif compact:
                    raw[3]+=1
                else:
                    raw[13]+=1
                context=t.BINDING.pack(*binding) if binding else b""
                batch.append(t.protect(context+raw)[len(context):])
                t.checked(context+batch[-1])
            errors=[];acks=[]
            inbox=t.Inbox()
            for f in reversed(batch):
                try:
                    ack, delivery=inbox.accept(f,binding=binding)
                except ValueError as err:
                    errors.append(str(err))
                else:
                    assert delivery is None
                    tx.apply_ack(ack)
                    acks.append(t.read_ack(ack)[1])
            assert errors and not tx.confirmed and all(b!=3 for b in acks)
            vectors.append(dict(name=f"fragments_pass_object_fails_{'compact' if compact else 'explicit'}_{mode}",
                                binding=binding,frames_hex=[f.hex() for f in batch],
                                errors=errors, expected_ack_masks=acks,no_delivery=True,
                                no_sender_success=True))
    for rel, mask in (((3,5,5),3),(KEY,4)):
        tx=t.Transfer(b"01234567"*15,KEY,4)
        try:
            tx.apply_ack(t.protect(t.ACK.pack(0x11,*rel,mask)))
            raise AssertionError("foreign ACK accepted")
        except ValueError:
            assert not tx.confirmed
    # Retry test: index 1 first reaches receiver, ACK is dropped, index 0 then completes
    # at receiver, and its lost ACK is recovered by an idempotent retransmission.
    tx=t.Transfer(b"01234567"*15,KEY,4)
    inbox=t.Inbox()
    _, first=inbox.accept(tx.frames[1]); assert first is None
    _, body=inbox.accept(tx.frames[0]); assert body is not None and not tx.confirmed
    ack, duplicate=inbox.accept(tx.frames[1]);tx.apply_ack(ack)
    assert duplicate is None and tx.confirmed
    # This is the SCRIBE-ID1 draft known-answer stream, carried unchanged by
    # both adapters. Its canonical slices omit caps and chunk CRCs.
    card=bytes.fromhex("0100014803201802b5cb440a00100111003402040a0817e4")
    known_id="1e47b3b2b95ee1beaa565456fbe6ffc1f616e84ccc91e27efaf157d6b072017f"
    for compact in (False,True):
        packet,=t.fragments(card,KEY,compact=compact)
        _,got=t.Inbox().accept(packet,binding=KEY[:2] if compact else None)
        assert got==card
        actual_id=sha256(b"SCRIBE-ID1"+got[:1]+got[2:8]+got[10:-2]).hexdigest()
        assert actual_id==known_id
        vectors.append(dict(name="scribe_id_after_"+("compact" if compact else "explicit"),
                            expected_scribe_id=known_id, packet_hex=packet.hex(),
                            expected_delivered_stream_hex=card.hex()))
    return ledger,vectors


def fit_vectors(net, flutter):
    rows=[]
    for G,A,S in [(0,0,0),(6,0,2),(6,12,2),(6,12,6),(6,12,12)]:
        size=48+8*G+6*A+15*S
        # 250 baud reference signal of this information length; generic waveform
        # overhead evidence only. No defined dispatch/control corresponding to this sample.
        packet=bytes(size)
        signal=flutter.normal_burst(flutter.encode(packet,size),size)
        duration=round(len(signal)/flutter.FS,6)
        rows.append(dict(grants=G,admissions=A,selective_acks=S,logical_bytes=size,
                         generic_250baud_samples=len(signal),generic_waveform_seconds=duration,
                         wave_only_fits_22s=duration<=22,
                         legacy_vhf_rate_model_ms=net.VHF.air(size, net.VHF.control_Bps)))
    return rows


def echo_vectors(echo, flutter):
    mask=int(0x92).to_bytes(2,"big")
    data=echo.ECHO.pack(echo.TAG,echo.NET_ID,255,42,mask)
    pkt=data+struct.pack("!I",zlib.crc32(data))
    assert len(pkt)==12
    generated=flutter.normal_burst(flutter.encode(pkt,12),12)
    duration_ms=len(generated)*1000/flutter.FS
    assert duration_ms==5816
    planned=[]
    for name,cost,raw in [("guard_below",1183,pkt),("guard_equal",1184,pkt),
                           ("guard_past",1185,pkt),("missing_transition_bound",None,pkt),
                           ("bad_crc",1000,pkt[:-1]+bytes([pkt[-1]^1])),
                           ("wrong_tag",1000,bytes([0])+pkt[1:]),
                           ("low_generation_alias_no_authority",1000,pkt)]:
        planned.append(dict(name=name, aggregate_transition_budget_ms=cost, input_hex=raw.hex(),
                            waveform_ms=duration_ms,
                            modeled_guard_fit=(cost>=0 and duration_ms+cost<=7000 if cost is not None else False),
                            v1_state="disabled_no_state_change"))
    return planned


def wave_vectors(phy, output):
    import numpy as np
    body=bytes(range(24))
    x=phy.render(body)
    # Preserve analytic reference as I/Q in memory; synthesize real low-pass audio
    # at an offline image-separated IF, then DDC back to the existing decoder rate.
    from scipy.signal import resample_poly
    IQ = np.r_[np.zeros(phy.RATE,complex),x,np.zeros(phy.RATE,complex)]
    wide = resample_poly(IQ,4,1)
    rate=phy.RATE*4
    carrier=np.exp(2j*np.pi*2250*np.arange(len(wide))/rate)
    mod=0.4*np.real(wide*carrier)
    rng=np.random.default_rng(894229)
    p=np.mean(mod[phy.RATE*4:-phy.RATE*4]**2)
    rows=[]
    for label, snr in [("near_clean_dither",None),("mild_awgn_25db_snr2500",25),("noise_only",None)]:
        if label=="noise_only":
            samples=rng.normal(0,0.15,len(mod))
        elif snr is not None:
            samples=mod+rng.normal(0, math.sqrt(p*rate/(2*2500*10**(snr/10))),len(mod))
        else:
            samples=mod+rng.normal(0,0.001,len(mod))
        pcm=np.rint(np.clip(samples,-1,1)*32767).astype("<i2")
        stream=BytesIO()
        with wave.open(stream,"wb") as f:
            f.setparams((1,2,rate,len(pcm),"NONE","not compressed"))
            f.writeframes(pcm.tobytes())
        raw=stream.getvalue()
        if output:
            output.mkdir(parents=True,exist_ok=True)
            (output/f"{label}.wav").write_bytes(raw)
        with wave.open(BytesIO(raw),"rb") as f:
            pcm_read=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(float)/32767
        demod=resample_poly(2*pcm_read*np.conj(carrier)/0.4,1,4)
        decoded=phy.decode_frame(demod,0)
        expect=label!="noise_only"
        assert (decoded.payload==body) == expect, (label,decoded)
        rows.append(dict(name=label, status=decoded.status, wav_sha256=sha256(raw).hexdigest(),
                         seed=894229, sample_rate=rate, channels=1, pcm_bits=16, gain=0.4,
                         if_hz=2250, noise_snr_db_2500=snr, onset_ticks_2ksps=decoded.onset,
                         frames=len(pcm), expected_payload_hex=body.hex() if expect else None))
    return rows


def archived_echo_fer(path):
    """Recount archived simulation statuses, not new isolated-burst trials."""
    rows=defaultdict(lambda:[0,0,0])
    with path.open(newline="") as f:
        for record in csv.DictReader(f):
            k=(record["channel"],int(record["snr_db"]))
            counts=rows[k]
            counts[0]+=1
            counts[1]+=record["compact11"]!="exact"
            counts[2]+=record["legacy12"]!="exact"
    out=[]
    for (channel,snr),(n,e11,e12) in sorted(rows.items()):
        z=1.959963984540054
        p=e12/n
        upper=(p+z*z/(2*n)+z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
        out.append(dict(channel=channel,snr_db=snr,frames=n,errors_11B=e11,
                        errors_12B=e12,wilson_95_upper_12B=round(upper,6)))
    assert sum(row["frames"] for row in out)==1152
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quill",required=True,type=Path,help="path to quill/ extracted from "+REF)
    ap.add_argument("--wav-dir",type=Path,help="optional output folder for reproducible fictional WAV fixtures")
    args=ap.parse_args()
    sys.path[:0]=[str(args.quill.parent.resolve()),str((args.quill/"research/net").resolve())]
    import net_sim, transport, reservation, echo_trials, numpy, scipy, numba
    from quill.modem import phy
    import flutter
    import platform
    opaque, byte_vectors=opaque_vectors(transport)
    simulations=[]
    for profile in (net_sim.HF, net_sim.VHF):
        for hidden in ("none","partial","full"):
            for seed in (20261204,20261205):
                wide = 25 if profile is net_sim.HF else 3
                period = 90 if profile is net_sim.HF else 18
                stats=net_sim.run(profile=profile,n=12,cycle_s=period,window_s=wide,
                                  every=3,hidden=hidden,seed=seed,cycles=24)
                simulations.append({**stats,"profile":profile.name,"hidden":hidden,"seed":seed})
    legacy_padding_reject=False
    try:
        reservation.decode_map(bytes.fromhex("fe92"))
    except ValueError:
        legacy_padding_reject=True
    assert legacy_padding_reject
    print(json.dumps(dict(reference=REF, python=platform.python_version(), numpy=numpy.__version__,
                          scipy=scipy.__version__, numba=numba.__version__, control_cases=control_vectors(),
                          counted_research_control_cases=research_boot_vectors(), wire=opaque,
                          wire_vectors=byte_vectors, fit=fit_vectors(net_sim,flutter),
                          echo_cases=echo_vectors(echo_trials,flutter), wav=wave_vectors(phy,args.wav_dir),
                          archived_echo_fer=archived_echo_fer(args.quill/"research/channel/echo_fer.csv"),
                          legacy_reservation_map_rejects_ignored_bits=legacy_padding_reject,
                          net_model=simulations),sort_keys=True,indent=2))


if __name__=="__main__":
    main()
