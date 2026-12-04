"""Decode one isolated 250-baud heartbeat in a buffered offline search."""
import csv
import numpy as np
from scipy.signal import resample_poly

from flutter import FS, PRE_LEN, decode, encode, modem, normal_burst, pre
from joint_frame import read_header
from framing import rx
from no_net import COMPACT_HEART_BYTES, HEART, Heartbeat
from transport import CRC
from watterson import PRESETS, transmit


def decode_information(samples, lengths):
    """Recover an information block from a bounded one-burst IQ capture.

    The returned onset is in input samples, before the receiver's 2x decimation.
    The caller owns transport CRC and frame-type validation.
    """
    if not len(samples):
        return None, None, "short_capture"
    y = resample_poly(samples, 1, 2, window=("kaiser", 9))
    search_s = min(3., (len(y)-PRE_LEN-100)/FS)
    if search_s < .25:
        return None, None, "short_capture"
    start, carrier, wire, reason = read_header(y, pre(True), True, search_s=search_s)
    if wire is None:
        return None, None, reason
    if wire not in lengths:
        return None, 2*start, "unsupported_length"
    m = modem(wire)
    if start+PRE_LEN+(m.nhdr+m.lay[0])*m.gm.sps > len(y):
        return None, 2*start, "truncated_frame"
    soft, _ = rx.rx_gmsk(y, m.gm, m.lay, start, carrier, 600, PRE_LEN, m.nhdr, track=False)
    llr = np.empty_like(soft)
    llr[m.perm] = soft
    bits, _, ok = decode(m.code.H, np.clip(llr, -30, 30), 60)
    if not ok:
        return None, 2*start, "fec_rejected"
    return np.packbits(bits[:m.code.k]).tobytes(), 2*start, "decoded"


def receive(samples, known_calls=()):
    raw, _, _ = decode_information(samples, (COMPACT_HEART_BYTES, HEART.size + CRC.size))
    if raw is not None:
        try:
            return Heartbeat.unpack(raw, known_calls)
        except ValueError:
            pass
    return None


if __name__ == "__main__":
    with open("heartbeat_rx.csv", "w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(("seed", "frame", "channel", "snr_db", "accepted", "correct"))
        for i in range(24):
            hb = Heartbeat(f"N{i}SIM", "FN31", i, True, report=(123, -7))
            packet = hb.pack()
            wave = normal_burst(encode(packet, len(packet)), len(packet))
            for name in ("noise", "awgn", "mid_disturbed"):
                rng = np.random.default_rng([7302, i])
                y, _, _, _ = transmit(wave if name != "noise" else np.zeros_like(wave),
                                      FS, -8, PRESETS.get(name), rng, f0=rng.uniform(-10, 10),
                                      lead=rng.uniform(.8, 1.2))
                got = receive(y)
                w.writerow((7302, i, name, "" if name=="noise" else -8, int(got is not None), int(got==hb)))
