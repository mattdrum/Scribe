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
