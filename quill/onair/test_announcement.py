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


def test_due_trailer_over_budget_uses_ordinary_id(station, monkeypatch):
    keyed = simulate(station, monkeypatch)
    station.command(["testing", "on"])
    station.command(["announce", "on"])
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
    assert (
        "announcement did not fit" in station.args.log.read_text() and len(keyed) == 2
    )
    assert not station.open_exchange


def test_standalone_id_decodes_logs_and_links_without_a_second_key(
    station, monkeypatch, capsys
):
    keyed = simulate(station, monkeypatch)
    station.command(["testing", "on"])
    station.command(["announce", "on"])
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
