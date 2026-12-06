"""End-to-end generated PCM and fake keyer. No radio or sound devices are opened."""

import csv
import json
import io
from pathlib import Path

import numpy as np
import pytest

from . import announcement, audio, console, guard
from .test_station import station
from quill.modem import announce
from transport import Inbox


def simulate(station, monkeypatch):
    station.cfg["burst_limit_s"] = 45
    station.armed = True
    monkeypatch.setattr(console, "local_console", lambda: True)
    monkeypatch.setattr(console.profiles, "confirm", lambda *a: None)
    monkeypatch.setattr(
        "builtins.input", lambda p: "TESTING" if "Type TESTING" in p else "SEND"
    )
    monkeypatch.setattr(
        console,
        "record",
        lambda cfg, n: np.random.default_rng(99).integers(-30, 31, n * audio.RATE),
    )
    keyed = []

    def fake_key(cfg, samples, allowance):
        assert len(samples) / audio.RATE <= allowance <= 45
        keyed.append(samples)
        return "sent", len(samples) / audio.RATE

    monkeypatch.setattr(console, "key_one", fake_key)
    return keyed


def test_normal_mode_cannot_announce(station, monkeypatch, capsys):
    keyed = simulate(station, monkeypatch)
    station.cfg.update(
        testing=True, announce=True, id_preferences={"text": "DEMO", "wpm": 30}
    )
    station.command(["settings"])
    station.command(["announce", "on"])
    assert "Announce with station ID" not in capsys.readouterr().out
    plain = audio.pcm("id", 4, station.cfg["call"])
    station.send("ordinary", 4, "id")
    np.testing.assert_array_equal(keyed[-1], plain)
    station.command(["testing", "on"])
    assert not station.id_options.enabled
    station.command(["announce", "on"])
    assert "adds " in capsys.readouterr().out
    station.command(["testing", "off"])
    station.send("ordinary2", 4, "id")
    np.testing.assert_array_equal(keyed[-1], plain)
    assert (
        console.Console(station.cfg, station.args).id_options == announcement.Settings()
    )


def test_data_and_automatic_ack_never_attempt_or_log_an_announcement(
    station, monkeypatch
):
    """Embedded DATA and ACK fixtures use legacy length-only PHY headers (007C and 000F)."""
    keyed = simulate(station, monkeypatch)
    station.command(["testing", "on"])
    station.command(["announce", "on"])
    monkeypatch.setattr(
        station.id_options,
        "trailer",
        lambda *args: pytest.fail(
            "a traffic burst attempted to render an announcement"
        ),
    )
    station.frames = audio.data_frames(
        station.cfg["call"], "W1QTH", 7, station.binding, "A"
    )
    packet = station.frames[0][2]
    station.send("normal-data", 4, "data", 0)
    np.testing.assert_array_equal(
        keyed[-1], audio.pcm("data", 4, station.cfg["call"], packet, id_at="none")
    )
    station.send("closing-data", 4, "data", 0, True)
    np.testing.assert_array_equal(
        keyed[-1], audio.pcm("data", 4, station.cfg["call"], packet, id_at="end")
    )
    station.ack, _ = Inbox().accept(packet, binding=station.binding)
    station.auto_peer = ("W1QTH", 4)
    station.send("closing-ack", 4, "ack", final=True, reply=station.ack)
    np.testing.assert_array_equal(
        keyed[-1], audio.pcm("ack", 4, station.cfg["call"], station.ack, id_at="end")
    )
    assert len(keyed) == 3 and "announcement" not in station.args.log.read_text()
    assert not station.open_exchange


def test_long_standalone_id_falls_back_once(station, monkeypatch, capsys):
    keyed = simulate(station, monkeypatch)
    station.cfg["call"] = "WA4XAB/P"
    station.command(["testing", "on"])
    station.command(["announce", "on"])
    assert "WA4XAB/P standalone total 48.116 s" in capsys.readouterr().out
    station.command(["send", "close", "4", "id"])
    assert len(keyed) == 1
    np.testing.assert_array_equal(keyed[0], audio.pcm("id", 4, "WA4XAB/P"))
    rows = list(csv.DictReader(station.args.log.open()))
    assert [
        (r["burst"], r["state"]) for r in rows if r["event"] == "announcement-skipped"
    ] == [("close", "announcement did not fit")]


def test_periodic_standalone_id_requires_due_exchange_and_keeps_it_open(
    station, monkeypatch, capsys
):
    keyed = simulate(station, monkeypatch)
    station.cfg["call"] = "W1AW"
    station.command(["testing", "on"])
    station.command(["announce", "on"])
    assert "W1AW standalone total 42.290 s" in capsys.readouterr().out
    send = ["send", "interval", "4", "id", "periodic"]
    with pytest.raises(ValueError, match="ongoing"):
        station.command(send)
    station.open_exchange = True
    station.id_epoch = console.time.monotonic()
    with pytest.raises(ValueError, match="not yet due"):
        station.command(send)
    assert not keyed
    station.id_epoch -= 570
    station.auto_peer = ("W1QTH", 4)
    station.command(send)
    assert len(keyed) == 1 and round(len(keyed[0]) / audio.RATE, 3) == 42.290
    assert station.open_exchange and station.id_epoch >= station.start
    assert station.auto_peer == ("W1QTH", 4)


def test_standalone_id_decodes_logs_and_links_without_a_second_key(
    station, monkeypatch, capsys
):
    keyed = simulate(station, monkeypatch)
    station.command(["testing", "on"])
    station.command(["announce", "on"])
    assert "WA4XAB standalone total 44.316 s" in capsys.readouterr().out
    station.send("close", 4, "id")
    assert len(keyed) == 1 and len(keyed[0]) <= 45 * audio.RATE
    plain = audio.pcm("id", 4, station.cfg["call"])
    np.testing.assert_array_equal(plain, keyed[0][: len(plain)])
    window = np.random.default_rng(123).normal(0, 3, 48 * audio.RATE)
    window[audio.RATE : audio.RATE + len(keyed[0])] += keyed[0]
    monkeypatch.setattr(console, "record", lambda cfg, n: window)
    station.command(["testing", "off"])
    station.listen(4, "id")
    line = announce.line(station.cfg["call"])
    assert line in capsys.readouterr().out
    rows = list(csv.DictReader(station.args.log.open()))
    assert [r["state"] for r in rows if r["event"] == "rx-announcement"] == [line]
    assert "https://github.com/mattdrum/Scribe" in announcement.display(line)
    out = io.StringIO()
    announcement.read_log(station.args.log, out)
    assert (
        '<a href="https://github.com/mattdrum/Scribe">GITHUB.COM/MATTDRUM/SCRIBE</a>'
        in out.getvalue()
    )
    assert "<script>" not in announcement.display("<script>", html=True)
    assert len(keyed) == 1


def test_announce_vectors_and_ci_guard(station, monkeypatch):
    for text in ("X" * 49, "BAD\nTEXT", "lower", "ASCII~", "é"):
        with pytest.raises(ValueError):
            announce.pack("W1QTH", text)
    v = json.loads(
        (
            Path(__file__).resolve().parents[2]
            / "conformance/proposals/quill-id-info.json"
        ).read_text()
    )
    for row in v["records"]:
        packet = bytes.fromhex(row["hex"])
        if not row["valid"]:
            with pytest.raises(ValueError):
                announce.unpack(packet)
        else:
            assert announce.unpack(packet) == (row["call"], row["line"])
            assert announce.pack(row["call"], row["text"]) == packet
    monkeypatch.setenv("CI", "1")
    with pytest.raises(OSError, match="disabled"):
        guard.Key({"ptt": "vox"}).set(True)
    with pytest.raises(OSError, match="disabled"):
        guard.play({}, None)
    with pytest.raises(ValueError):
        station.send("stopped", 4, "id")
