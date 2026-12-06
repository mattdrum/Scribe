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
    # The first grant spent in empty spectrum cannot silently trigger another wide scan.
    missed = hf250.PeerCarrier()
    assert hf250.receive(np.zeros_like(iq), 15, peer=missed).attempts == 0
    assert missed.first_scan_used and missed.time_s is None
    assert hf250.receive(iq, 15, peer=missed, time_s=25).raw is None


def test_forecast_uses_received_times():
    peer = hf250.PeerCarrier()
    peer.observe(1, -180, 0.4)
    assert peer.predict(31) == -168
    assert peer.predict(180) == -165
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
