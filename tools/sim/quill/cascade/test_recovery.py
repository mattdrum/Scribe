"""Fixed-bank witnesses from the aa23744 receiver review."""

import pytest
from persistent import FS, channel, np, one, packet_for, synthesize
from quill.modem.hf250 import PeerCarrier, receive


def first_burst(draw, mhz, direction, db):
    payload, rig, link = np.random.SeedSequence([735129, draw]).spawn(3)
    rng = np.random.default_rng(payload)
    modes = ("HF250", "ack15")
    packets = [packet_for(mode, rng) for mode in modes]
    wave = synthesize(modes[direction], packets[direction])
    seed = link.spawn(1)[0].spawn(2)[direction]
    sig, noise = channel(wave, "digital_path", rig, seed, bool(direction), 19.116*direction,
                         mhz*1e6, reverse_total=True)
    return sig + noise*np.sqrt(FS/(2500*10**(db/10))), packets[direction]


@pytest.mark.parametrize("draw,mhz,k,db,attempts", [(245,10,0,6,1), (147,10,1,6,1),
                                                    (147,28,1,6,1), (30,21,0,-6,2)])
def test_reviewed_acquisition(draw, mhz, k, db, attempts):
    iq, packet = first_burst(draw, mhz, k, db)
    output = receive(iq, len(packet), peer=PeerCarrier())
    assert output.raw == packet and output.attempts == attempts


@pytest.mark.parametrize("profile,mhz,draw", [("cold718_blind_path",10,94),
                                             ("cold718_blind_path",10,174),
                                             ("digital_path",28,214)])
def test_reviewed_object(profile, mhz, draw):
    rows = one((profile, draw, mhz*1e6, None, True))
    result, = (row for row in rows if row[3:6] == (-6, "peer", 2048))
    assert result[6] == 1
