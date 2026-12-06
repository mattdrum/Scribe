"""Physical-Hz limits and independently learned peer histories on file inputs."""

import numpy as np
import pytest

from . import hf250
from .capture import WIDE_RATE
from .lanes import CENTERS, mix, modulate, scan
from transport import ACK, protect


def ack():
    return protect(ACK.pack(0x11, 1, 1, 3, 1))


@pytest.mark.parametrize("hz", [-400, 400])
def test_first_contact_edges_and_peer_binding(hz):
    from .phy import encode, normal_burst
    frame = ack()
    base = np.pad(normal_burst(encode(frame, 15), 15), (hf250.FS, hf250.FS // 2))
    iq = base * np.exp(2j * np.pi * hz * np.arange(len(base)) / hf250.FS)
    other = hf250.PeerCarrier()
    assert hf250.receive(iq, 15, (2, 2), peer=other).raw is None
    assert other.time_s is None
    with pytest.raises(ValueError, match="another peer"):
        hf250.receive(iq, 15, peer=other)
    peer = hf250.PeerCarrier()
    out = hf250.receive(iq, 15, peer=peer)
    assert out.raw == frame and abs(peer.frequency_hz - hz) < 1
    assert hf250.receive(iq, 15, peer=peer, time_s=25).raw == frame
    # Empty grants never bind the peer or spend its first-contact range.
    missed = hf250.PeerCarrier()
    assert hf250.receive(np.zeros_like(iq), 15, peer=missed).attempts == 0
    assert missed.misses == 1 and missed.time_s is None
    assert hf250.receive(iq, 15, peer=missed, time_s=25).raw == frame


def test_forecast_uses_received_times():
    peer = hf250.PeerCarrier()
    peer.observe(1, -180, 0.4)
    assert peer.predict(31) == -168
    assert peer.predict(180) == pytest.approx(-108.4)
    peer.misses = 1
    assert peer.search(31) == (-180, 60)
    peer.observe(31, -174, 0)
    assert peer.predict(61) == -168
    assert peer.predict(180) == pytest.approx(-144.2)
    peer.observe(21, 99, 0)
    assert peer.predict(61) == -168


def test_wide_grant_on_outer_lane():
    frame, lane = ack(), len(CENTERS) - 1
    wave = modulate(frame, 15)
    wave *= np.exp(2j * np.pi * 390 * np.arange(len(wave)) / WIDE_RATE)
    iq = mix([(WIDE_RATE, lane, wave)], 2 * WIDE_RATE + len(wave), np.random.default_rng(71355))
    peer = hf250.PeerCarrier()
    events = scan(iq, 0, scheduled_lanes={lane: 15}, peer=peer)
    assert [(r.lane, r.raw) for r in events] == [(lane, frame)]
    assert abs(peer.frequency_hz - 390) < 1


@pytest.mark.parametrize("wire", [15, 124])
@pytest.mark.parametrize("neighbour_db", [-6, 6])
@pytest.mark.parametrize("neighbour_lane", [3, 5])
def test_shared_preamble_on_adjacent_lane(wire, neighbour_db, neighbour_lane):
    from transport import fragments

    def frame(peer):
        if wire == 15:
            return protect(ACK.pack(0x11, 1, peer, peer, 1))
        return fragments(bytes([peer]) * 112, (1, peer, peer), compact=True)[0]

    wanted, adjacent = frame(1), frame(2)
    a, b = modulate(wanted, wire), modulate(adjacent, wire)
    foreign = (WIDE_RATE, neighbour_lane, b * 10**(neighbour_db / 20))
    peer = hf250.PeerCarrier()
    rng = np.random.default_rng(358)
    for t, bursts, expected in [(0, [foreign], []), (30, [foreign, (WIDE_RATE, 4, a)], [wanted])]:
        iq = mix(bursts, 2 * WIDE_RATE + len(a), rng)
        events = scan(iq, t * WIDE_RATE, (1, 1), scheduled_lanes={4: wire}, peer=peer)
        assert [(r.lane, r.raw) for r in events] == [(4, packet) for packet in expected]
        if not expected:
            assert peer.time_s is None
    assert abs(peer.frequency_hz) < 1


def test_recovery_ladder_uses_elapsed_time_and_misses():
    peer = hf250.PeerCarrier()
    for misses in range(5):
        peer.misses = misses
        assert peer.search(80) == (0, 400)
    peer.observe(10, 220, 1.1)
    assert peer.search(30) == (242, 30)
    assert peer.search(50) == (264, 60)
    assert peer.search(90) == (308, 120)
    assert peer.search(115) == (0, 400)
    for misses, expected in enumerate(((231, 30), (220, 60), (231, 120), (0, 400))):
        peer.misses = misses
        assert peer.search(20) == expected
    peer.observe(35, 247.5, -1)
    assert peer.confirmed_rate and peer.misses == 0
    assert peer.rate_uncertainty == pytest.approx(.15)
    assert peer.search(60) == (275, 30)
