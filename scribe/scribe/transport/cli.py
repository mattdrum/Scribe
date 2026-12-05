"""python -m scribe.transport  split | join | sim | airtime | presets"""
from __future__ import annotations
import argparse
import json
import random
import sys
from pathlib import Path

from .. import reassembly as guard
from ..format import as_file, as_stream
from ..receive_io import InputLimit, read_file
from . import wire
from .presets import LORA, PRESETS, lora_toa, phy_bytes
from .progressive import salvage_slot
from .receiver import Receiver
from .sender import Sender


def _read_stream(path: str) -> bytes:
    b = read_file(path)
    return as_stream(b) if b[:1] == b"\x89" else b


def cmd_presets(a):
    for p in PRESETS.values():
        print(f"{p.name:12s} MTU {p.mtu:5d} B  armor={p.armor}\n    {p.note}\n    source: {p.source}\n")


def cmd_split(a):
    data = _read_stream(a.input)
    s = Sender(data, a.mtu, repair=a.repair, src=a.src, crc=a.crc, pointer=not a.no_pointer, repeat=a.repeat,
               msgid=a.msgid, assumed_loss=a.assumed_loss, target=a.target)
    pk = s.initial_packets()
    out = Path(a.out or (Path(a.input).stem + "_parts"))
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("pkt_*"):
        f.unlink()
    for i, x in enumerate(pk):
        if s.armor == "ascii85" or a.armor:
            (out / f"pkt_{i:03d}.txt").write_text(wire.armor85(x) + "\n")
        else:
            (out / f"pkt_{i:03d}.bin").write_bytes(x)
    sm = s.summary()
    sm.update(mtu=s.mtu, parity_planned=s.m0 if not s.single else max(s.repeat, s.m0), data_shard=s.s,
              sizes=[len(x) for x in pk], header_overhead_B=sm["bytes_on_link"] - len(data) - 0)
    (out / "manifest.json").write_text(json.dumps(sm, indent=1))
    kind = "single packet (1 B overhead)" if s.single else f"{s.k} data + {s.m0} parity"
    print(f"{len(data)} B -> {len(pk)} packets ({kind}), {sm['bytes_on_link']} B on the link "
          f"({100.0 * (sm['bytes_on_link'] / len(data) - 1):.1f}% overhead), msgid {s.msgid:04x} -> {out}/")
    for lp in ("LongFast", "MediumFast"):
        if a.mtu in ("meshtastic", "meshcore"):
            t = sum(lora_toa(phy_bytes(a.mtu if a.mtu in ("meshtastic", "meshcore") else "meshtastic", len(x)), LORA[lp]) for x in pk)
            print(f"  airtime {lp}: {t:.1f} s")


def _load_packets(items):
    files = []
    for it in items:
        p = Path(it)
        for file in (p.glob("pkt_*") if p.is_dir() else (p,)):
            guard.check_count(len(files) + 1)
            files.append(file)
    files.sort()
    pk = []
    used = 0
    for f in files:
        max_packet = min(wire.MAX_PACKET_BYTES, guard.MAX_INPUT_BYTES - used)
        if f.suffix == ".txt":
            limit = (max_packet * 5 + 3) // 4 + 2
            packet = wire.dearmor85(read_file(f, limit).decode("ascii").strip(), limit=max_packet)
        else:
            packet = read_file(f, max_packet)
        used = guard.add_bytes(used, len(packet))
        pk.append(packet)
    return pk


def cmd_join(a):
    try:
        pk = _load_packets(a.packets)
    except (InputLimit, wire.WireError, guard.ReassemblyError) as exc:
        print(f"packet input rejected: {exc}")
        return 3
    rng = random.Random(a.seed)
    drop = set(int(x) for x in a.drop.split(",")) if a.drop else set()
    order = list(range(len(pk)))
    if a.shuffle:
        rng.shuffle(order)
    rc = Receiver(nack="off", ttl=1e9)
    done = None
    t = 0.0
    for n, i in enumerate(order):
        if i in drop or (a.drop_rate and rng.random() < a.drop_rate):
            print(f"  packet {i}: dropped")
            continue
        t += 1.0
        for e in rc.feed(pk[i], t):
            if e.kind == "complete":
                done = e
            elif e.kind == "notice":
                print("  notice:", e.text)
    if done:
        info = done.info
        print(f"complete: {len(done.data)} B ({info.get('via')}, {info.get('received', 1)} of {info.get('fragments', 1)} fragments used)")
        if a.out:
            Path(a.out).write_bytes(as_file(done.data) if a.out.endswith(".sbrd") else done.data)
        if a.render:
            from ..format import decode
            from ..render import render_png
            render_png(decode(done.data, policy="best-effort"), a.render)
        return 0
    slots = list(rc.slots.values())
    if not slots:
        print("nothing usable received")
        return 3
    try:
        sv = salvage_slot(slots[0])
    except guard.ReassemblyError as exc:
        print(f"partial message rejected: {exc}")
        return 3
    print(sv.notice)
    if a.render:
        from ..render import render_png
        render_png(sv.doc(), a.render)
        print("rendered partial ->", a.render)
    if a.out:
        Path(a.out).write_bytes(as_file(sv.stream) if a.out.endswith(".sbrd") else sv.stream)
    return 2


def cmd_sim(a):
    from . import sim
    sim.main(trials=a.trials, e2e_trials=a.e2e, out=a.out or sim.RESULTS)


def cmd_airtime(a):
    data = _read_stream(a.input)
    s = Sender(data, a.mtu, repair=a.repair, msgid=1)
    pk = s.initial_packets()
    link = a.mtu if a.mtu in ("meshtastic", "meshcore") else "meshtastic"
    print(f"{len(data)} B, {len(pk)} packets (k={s.k}), link framing: {link}")
    for name in a.preset or ["LongFast", "MediumFast"]:
        t = sum(lora_toa(phy_bytes(link, len(x)), LORA[name]) for x in pk)
        print(f"  {name:14s} {t:7.1f} s   wall @10% duty {t / 0.10 / 60:6.1f} min   @1% {t / 0.01 / 60:7.1f} min")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="scribe.transport", description="SCRIBE PARTS: split / join / simulate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("split", help="split a SCRIBE message into link packets")
    s.add_argument("input")
    s.add_argument("-o", "--out")
    s.add_argument("--mtu", default="meshtastic", help="preset (meshtastic, meshcore, aprs, ax25-256, qr-v40) or bytes")
    s.add_argument("--repair", default="0", help="0, 25%%, 50%%, auto, or 3n (three parity packets)")
    s.add_argument("--assumed-loss", type=float, default=0.10, help="for --repair auto")
    s.add_argument("--target", type=float, default=0.99, help="for --repair auto")
    s.add_argument("--src", type=int)
    s.add_argument("--crc", action="store_true", help="CRC-8 on every packet (links without their own check)")
    s.add_argument("--no-pointer", action="store_true")
    s.add_argument("--repeat", type=int, default=0, help="extra copies of a single-packet message")
    s.add_argument("--msgid", type=int)
    s.add_argument("--armor", action="store_true", help="write ASCII85 text packets")
    s.set_defaults(fn=cmd_split)
    j = sub.add_parser("join", help="reassemble packets (files or a directory); partial -> best-effort render")
    j.add_argument("packets", nargs="+")
    j.add_argument("-o", "--out")
    j.add_argument("--render")
    j.add_argument("--drop", help="comma list of packet numbers to drop (demo)")
    j.add_argument("--drop-rate", type=float, default=0.0)
    j.add_argument("--shuffle", action="store_true")
    j.add_argument("--seed", type=int, default=1)
    j.set_defaults(fn=cmd_join)
    m = sub.add_parser("sim", help="loss simulation, tables, plot")
    m.add_argument("--trials", type=int, default=3000)
    m.add_argument("--e2e", type=int, default=60, help="end-to-end runs per scenario with real objects (0 = skip)")
    m.add_argument("--out")
    m.set_defaults(fn=cmd_sim)
    t = sub.add_parser("airtime", help="LoRa airtime for a message")
    t.add_argument("input")
    t.add_argument("--mtu", default="meshtastic")
    t.add_argument("--repair", default="0")
    t.add_argument("--preset", nargs="*", choices=list(LORA))
    t.set_defaults(fn=cmd_airtime)
    pr = sub.add_parser("presets", help="list MTU presets with sources")
    pr.set_defaults(fn=cmd_presets)
    a = ap.parse_args(argv)
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
