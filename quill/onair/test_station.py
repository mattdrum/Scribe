"""Only generated samples, fake actuators and anonymous pipes. Never open a radio or ALSA."""

from argparse import Namespace
import csv
import io
import multiprocessing

import numpy as np
import pytest

from . import audio, console, guard, logbook
from no_net import Message
from transport import Inbox


@pytest.fixture
def station(tmp_path):
    c = console.Console(
        dict(
            rig={},
            call="WA4XAB",
            grid="FN31",
            burst_limit_s=35,
            session_limit_s=80,
            wall_limit_s=600,
            quiet_band_rms=0.001,
        ),
        Namespace(
            log=tmp_path / "bursts.csv",
            exchange="pair-1",
            dial_hz=7100000,
            watts=1,
            segment_low=7100000,
            segment_high=7110000,
            net=1,
            source=1,
        ),
    )
    return c


def test_disarmed_and_local_only(station, monkeypatch):
    monkeypatch.setattr(console, "local_console", lambda: False)
    for armed in (False, True):
        station.armed = armed
        with pytest.raises(ValueError, match="active local"):
            station.send("id", 4, "identity")
    monkeypatch.setenv("CI", "1")
    assert not console.local_console()


def test_two_kib_directed_plain_text():
    text = "A" * 2048
    packets = audio.data_frames("WA4XAB", "W1QTH", 3, (2, 9), text)
    rx = Inbox()
    bodies = []
    for obj, index, raw in packets:
        _, body = rx.accept(raw, binding=(2, 9))
        if body:
            m = Message.unpack(body)
            assert (m.source, m.destination, m.number) == ("WA4XAB", "W1QTH", obj)
            bodies.append(m.body)
    assert len(bodies) == 2 and b"".join(bodies) == text.encode()
    with pytest.raises(ValueError):
        audio.data_frames("WA4XAB", "W1QTH", 3, (2, 9), "\x00")


def test_audio_usb_loopback():
    from quill.modem.lanes import scan
    from quill.modem.hf250 import PeerCarrier

    raw = audio.data_frames("WA4XAB", "W1QTH", 1, (1, 1), "Readable")[0][2]
    pcm = audio.pcm("data", 8, "WA4XAB", raw)
    rng = np.random.default_rng(7361)
    window = rng.normal(0, 3, 26 * audio.RATE)
    window[audio.RATE : audio.RATE + len(pcm)] += pcm
    rec = scan(
        audio.to_iq(window), 0, (1, 1), scheduled_lanes={8: 124}, peer=PeerCarrier()
    )
    assert any(r.raw == raw.ljust(124, b"\0") and r.lane == 8 for r in rec)


def test_busy_lbt_and_calibration():
    rng = np.random.default_rng(345)
    quiet = rng.normal(0, 70, 2 * audio.RATE)
    assert not audio.busy(quiet, 0.001, 4)[0]
    assert audio.busy(quiet + 1000 * audio.tone(1500, 2), 0.001, 4)[0]
    for bad in (np.zeros(audio.RATE), np.full(audio.RATE, 32767)):
        with pytest.raises(ValueError):
            audio.busy(bad, 0.001, 4)


@pytest.mark.parametrize(
    "reason,sent", [("", False), ("OVERRIDE coordinated calibration", True)]
)
def test_override_and_limits(station, monkeypatch, reason, sent):
    station.armed = True
    monkeypatch.setattr(console, "local_console", lambda: True)
    monkeypatch.setattr(console, "record", lambda *a: 1000 * audio.tone(1500, 2))
    monkeypatch.setattr(console.profiles, "confirm", lambda *a: None)
    keyed = []
    monkeypatch.setattr(
        console, "key_one", lambda *a: (keyed.append(a[2]) or ("sent", 6.6))
    )
    replies = iter(["SEND", reason])
    monkeypatch.setattr("builtins.input", lambda prompt: next(replies))
    station.send("cal-1", 4, "tone")
    assert bool(keyed) == sent
    assert ("busy-override" if sent else "busy-block") in station.args.log.read_text()
    station.cfg["session_limit_s"] = 0.1
    monkeypatch.setattr(
        "builtins.input", lambda prompt: "SEND" if "Type SEND" in prompt else reason
    )
    if sent:
        with pytest.raises(ValueError, match="budget"):
            station.send("cal-2", 4, "tone")
    assert len(keyed) == int(sent)


class FakeKey:
    def __init__(self, cfg):
        self.file = cfg["trace"]

    def set(self, v):
        with open(self.file, "a") as f:
            print(int(v), file=f)

    def close(self):
        self.set(False)


class FakePlayer:
    def __init__(self, *args):
        pass

    def poll(self):
        return None

    def kill(self):
        pass

    def wait(self, timeout):
        return 0


@pytest.mark.parametrize("fault", ["abort", "crash", "stall", "cap"])
def test_independent_deadman(tmp_path, fault):
    trace = tmp_path / "key"
    # Spawn a genuine independent supervisor. The peer has no duplicate parent descriptor.
    ctx = multiprocessing.get_context("spawn")
    parent, child = ctx.Pipe()
    cap = 0.28 if fault == "cap" else 2.0
    p = ctx.Process(
        target=guard.supervise,
        args=(child, {"trace": trace, "burst_limit_s": 2}, None, cap),
        kwargs={"key_factory": FakeKey, "player": FakePlayer},
    )
    p.start()
    child.close()
    parent.send("go")
    assert parent.poll(15) and parent.recv()[0] == "keyed"
    if fault == "crash":
        parent.close()
    elif fault == "abort":
        parent.send("stop")
    elif fault == "cap":
        while not parent.poll(0.04):
            parent.send("alive")
    p.join(3)
    assert p.exitcode == 0 and trace.read_text().splitlines() == ["0", "1", "0"]
    if not parent.closed:
        parent.close()


def test_csv_unknowns_and_far_results(station):
    path = station.args.log
    station.log(
        "end", mode="data", burst="a1", state="sent", duration_s=20, id_sent="WA4XAB"
    )

    def exported():
        out = io.StringIO()
        logbook.export([path], out)
        return list(csv.DictReader(io.StringIO(out.getvalue())))[0]

    row = exported()
    assert row["data_sent"] == "1" and row["data_ok"] == row["delivered"] == ""
    station.command(["far", "a1", "ok", "1.2"])
    station.command(["object", "ok", "200", "22.4", "-6"])
    assert exported()["delivered"] == exported()["first_data"] == "1"


def test_id_uses_communication_clock_and_end():
    assert console.id_placement(0, None, False, 45) == "none"
    assert console.id_placement(20, 0, False, 45) == "none"
    assert console.id_placement(20, 0, True, 45) == "end"
    assert console.id_placement(511, 0, False, 45) == "start"
    assert console.id_placement(595, 0, True, 45) == "both"
    baseline = audio.pcm("tone", 4, "W1AW", id_at="none")
    assert len(baseline) == 2 * audio.RATE
    assert len(audio.pcm("tone", 4, "W1AW", id_at="end")) > len(baseline)


def test_7300_readback_and_profile_qualification():
    from . import profiles
    import json

    lib = json.loads(profiles.LIBRARY.read_text())
    assert len(lib["profiles"]) == 23
    assert all(r["status"] == "defaults, unqualified" for r in lib["profiles"].values())
    cfg = dict(
        profile="ic-7300",
        profile_version=1,
        ptt="cat",
        rigctld_port=4532,
        profile_override={"firmware": "bench revision"},
        confirmed_timeout_s=180,
    )
    rig = profiles.resolve(cfg)
    replies = {
        r"\dump_state": ["1", "3073"],
        "m": ["PKTUSB", "2400"],
        "f": ["7100000"],
        "t": ["0"],
        profiles.TIMER_QUERY: ["0xfe 0xfe 0xe0 0x94 0x1a 0x05 0x00 0x29 0x01 0xfd"],
    }

    def query(port, cmd, count):
        return replies[cmd]

    profiles.confirm(rig, cfg, 7100000, query)
    for cmd, wrong in (
        (r"\dump_state", ["1", "1"]),
        ("m", ["USB", "2400"]),
        ("m", ["PKTUSB", "3000"]),
        ("f", ["7099000"]),
        ("t", ["1"]),
        (profiles.TIMER_QUERY, ["0xfd"]),
    ):
        old = replies[cmd]
        replies[cmd] = wrong
        with pytest.raises(ValueError):
            profiles.confirm(rig, cfg, 7100000, query)
        replies[cmd] = old
    # An alias and a nondefault station address still require a matching live timer.
    cfg["profile"] = "private-rig"
    rig["cat_defaults"] = {"address": "0x96"}
    replies["ic7300-timer:96"] = ["0xfe 0xfe 0xe0 0x96 0x1a 0x05 0x00 0x29 0x01 0xfd"]
    profiles.confirm(rig, cfg, 7100000, query)
    replies["ic7300-timer:96"] = ["0xfd"]
    with pytest.raises(ValueError, match="timeout"):
        profiles.confirm(rig, cfg, 7100000, query)
    cfg["ptt"] = "rts"
    with pytest.raises(ValueError, match="independent"):
        profiles.verify_fields(rig, cfg)


def test_net_turns_preserve_each_peer_history(station):
    station.rx.carrier.observe(10, 20, 0.25)
    station.ack = b"previous peer"
    station.command(["peer", "1", "2"])
    assert station.rx.carrier.time_s is None and station.ack is None
    station.command(["peer", "1", "1"])
    assert station.rx.carrier.frequency_hz == 20
    station.open_exchange = True
    with pytest.raises(ValueError, match="close"):
        station.command(["peer", "1", "2"])
    with station.args.log.open() as f:
        assert [r["source"] for r in csv.DictReader(f)] == ["2", "1"]


def test_binary_scribe_uses_public_stream(station, tmp_path):
    from scribe import format as fmt

    doc = fmt.encode(fmt.Doc([]), file=True)
    file = tmp_path / "bench.sbrd"
    file.write_bytes(doc)
    station.command(["load-scribe", "W1QTH", "4", str(file)])
    rx = Inbox()
    for _, _, frame in station.frames:
        _, result = rx.accept(frame, binding=station.binding)
    assert Message.unpack(result).body == fmt.as_stream(doc)
    # Receive under the opposite station's private call, using the agreed binding.
    receiver = console.Console({**station.cfg, "call": "W1QTH"}, station.args)
    receiver.rx.inbox = rx
    saved = tmp_path / "recovered.sbrd"
    with pytest.raises(ValueError):
        receiver.command(["save-scribe", "W1AW", "4", "1", str(saved)])
    assert not saved.exists()
    receiver.command(["save-scribe", "WA4XAB", "4", "1", str(saved)])
    assert saved.read_bytes() == doc
    with pytest.raises(FileExistsError):
        receiver.command(["save-scribe", "WA4XAB", "4", "1", str(saved)])
    file.write_bytes(b"invalid document")
    with pytest.raises((ValueError, IndexError, EOFError)):
        station.command(["load-scribe", "W1QTH", "4", str(file)])
    assert not station.frames


def test_auto_ack_only_for_fresh_bound_addressed_data(station, monkeypatch):
    from types import SimpleNamespace
    from transport import ACK, protect

    monkeypatch.setattr(console, "local_console", lambda: True)
    monkeypatch.setattr(console.profiles, "confirm", lambda *args: None)
    monkeypatch.setattr(
        console,
        "record",
        lambda cfg, n: np.random.default_rng(12).integers(-9, 10, n * audio.RATE),
    )
    keyed = []
    monkeypatch.setattr(
        console,
        "key_one",
        lambda cfg, pcm, limit: (keyed.append(len(pcm)) or ("sent", 6.2)),
    )
    monkeypatch.setattr(
        "builtins.input",
        lambda p: "LOCAL CONTROL" if "LOCAL CONTROL" in p else pytest.fail(p),
    )
    air = []
    monkeypatch.setattr(console, "scan", lambda *args, **kwargs: air)

    def grant(src, dst, number, lane=4):
        raw = audio.data_frames(src, dst, number, station.binding, "hello")[0][2]
        air[:] = [
            SimpleNamespace(
                lane=lane, tick=0, end_tick=100, snr_db=4, raw=raw.ljust(124, b"\0")
            )
        ]
        station.listen(lane, "data")

    with pytest.raises(ValueError):
        station.command(["auto-ack", "W1QTH", "4"])
    station.armed = True
    grant("W1QTH", "WA4XAB", 0)
    station.command(["auto-ack", "W1QTH", "4"])
    grant("W1QTH", "W1AW", 1)
    grant("W1AW", "WA4XAB", 2)
    grant("W1QTH", "WA4XAB", 3, lane=5)
    assert not keyed
    grant("W1QTH", "WA4XAB", 4)
    assert len(keyed) == 1
    air.clear()
    station.listen(4, "data")
    ack = protect(ACK.pack(0x11, *station.binding, 4, 1))
    air.append(SimpleNamespace(lane=4, tick=0, end_tick=100, snr_db=4, raw=ack))
    station.listen(4, "ack")
    assert len(keyed) == 1
    station.command(["disarm"])
    assert station.auto_peer is None


def test_auto_ack_spectrum_segment_busy_and_caps(station, monkeypatch):
    from transport import ACK, protect

    ack = protect(ACK.pack(0x11, *station.binding, 2, 1))
    station.armed, station.auto_peer, station.ack = True, ("W1QTH", 4), ack
    monkeypatch.setattr(console, "local_console", lambda: True)
    monkeypatch.setattr(console.profiles, "confirm", lambda *args: None)
    monkeypatch.setattr(console, "record", lambda *args: audio.tone(1500, 2) * 1000)
    monkeypatch.setattr(
        console, "key_one", lambda *args: pytest.fail("unexpected key request")
    )
    monkeypatch.setattr(
        "builtins.input", lambda *args: pytest.fail("unexpected override")
    )
    for mode in ("data", "tone", "identity"):
        with pytest.raises(ValueError, match="only locally authorized ACK"):
            station.send("x", 4, mode, reply=ack)
    station.send("busy", 4, "ack", reply=ack)
    assert "busy-block" in station.args.log.read_text()
    monkeypatch.setattr(audio, "spectrum", lambda x: audio.Spectrum(300, 900, 1400.01))
    with pytest.raises(ValueError, match="500 Hz"):
        station.send("wide", 4, "ack", reply=ack)
    monkeypatch.setattr(audio, "spectrum", lambda x: audio.Spectrum(300, 900, 1400))
    station.args.segment_high = 8_000_000
    with pytest.raises(ValueError, match="US data segment"):
        station.send("outside", 4, "ack", reply=ack)
    station.args.segment_high = 7_110_000
    monkeypatch.setattr(audio, "busy", lambda *a: (False, 0))
    station.cfg["session_limit_s"] = 0.2
    with pytest.raises(ValueError, match="budget"):
        station.send("over", 4, "ack", reply=ack)
