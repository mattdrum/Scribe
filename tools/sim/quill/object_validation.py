"""Independent waveform-to-bytes checks, spectra and acquisition diagnostics."""

import csv
from concurrent.futures import ProcessPoolExecutor
import sys

import numpy as np

from object_phy import (
    COMPACT_WIRE,
    DATA_MODES,
    FS,
    MODES,
    ROOT,
    medium,
    packet_for,
    propagate,
    receive,
    report_db,
    synthesize,
)
from object_experiment import next_profile
from transport import CRC, Inbox, Transfer, checked, protect

sys.path.insert(0, str(ROOT / "quill/research/bandwidth"))
from measure import spectral_sections, widths


def spectra(writer):
    for mode in MODES:
        for distorted in (False, True):
            powers, outside, avg = [], [], []
            for i in range(12):
                rng = np.random.default_rng(52000 + i)
                wave = synthesize(mode, packet_for(mode, rng))
                if distorted:
                    wave = wave / (1 + abs(wave) ** 4) ** 0.25
                avg.append(np.mean(abs(wave) ** 2))
                for label, psd, worst in spectral_sections(wave, len(wave) * np.arange(1, 4) // 4, 512):
                    if label == "full":
                        powers.append(psd)
                        outside.append(worst)
            bandwidth, _, lo, hi, _, _ = widths(np.mean(powers, axis=0))
            writer.writerow(
                [
                    mode,
                    int(distorted),
                    round(bandwidth, 2),
                    round(lo, 2),
                    round(hi, 2),
                    round(max(outside), 2),
                    round(10 * np.log10(np.mean(avg)), 2),
                    len(wave) / FS,
                ]
            )


def exact_object(size, profile, channel, snr, seed, *, stress=False, receiver=receive):
    rng = np.random.default_rng([seed, size])
    original = rng.bytes(size)
    assembled = []
    mode = "4FSK" if profile == "adaptive" else profile
    inbox = Inbox()
    attempts = switches = 0
    elapsed = 0.0
    for part, off in enumerate(range(0, size, 1792)):
        tx = Transfer(original[off : off + 1792], (1, 1, part), 4, compact=True)
        while (index := tx.next_index()) is not None:
            attempt = tx.tries[index]
            tx.tries[index] += 1
            attempts += 1
            frame = tx.frames[index]
            wave = synthesize(mode, frame)
            # Same stochastic timeline for all modes and all three sizes.
            # The 24 s buffer exceeds every burst, including lead and tail.
            seeds = np.random.SeedSequence([seed, part, index, attempt]).spawn(2)

            def link(w, s):
                c = medium(channel, 24 * FS, np.random.default_rng(s), stress)
                y, noise = propagate(w, c, stress)
                return y + noise * np.sqrt(FS / (2500 * 10 ** (snr / 10)))

            y = link(wave, seeds[0])
            elapsed += len(wave) / FS
            receivers = ("4FSK", "OFDM") if profile == "adaptive" else (mode,)
            valid = []
            for demod in receivers:
                raw, at = receiver(demod, y, COMPACT_WIRE)
                if raw is None:
                    continue
                # Decode the compact header to find the padded packet's end.
                seq, last = raw[2:4]
                count = last if seq >> 4 == seq & 15 else 112
                end = 8 + count + CRC.size
                try:
                    if any(raw[end:]):
                        continue
                    checked(b"\x00\x01\x00\x01" + raw[:end])
                except ValueError:
                    continue
                valid.append((raw[:end], at, demod))
            ack = None
            if len(valid) == 1:
                raw, at, detected = valid[0]
                ack, payload = inbox.accept(raw, binding=(1, 1))
                if payload is not None:
                    assembled.append(payload)
                    if off + 1792 >= size:
                        return b"".join(assembled) == original, attempts, switches, elapsed
                if profile == "adaptive":
                    recommended = next_profile(detected, report_db(y, at, len(wave)))
                    ack = protect(checked(ack) + bytes([recommended == "OFDM"]))
            feedback = "ack16" if profile == "adaptive" else "ack15"
            # A missing DATA reserves the same timed-out feedback window.
            placeholder = bytes(16 if profile == "adaptive" else 15)
            reverse = synthesize(feedback, ack if ack is not None else placeholder)
            elapsed += len(reverse) / FS + 1
            chosen = "4FSK"
            if ack is not None:
                decoded, _ = receiver(feedback, link(reverse, seeds[1]), len(ack))
                if decoded is not None:
                    try:
                        body = checked(decoded)
                        if profile == "adaptive":
                            if body[-1] not in (0, 1):
                                raise ValueError("invalid mode")
                            tx.apply_ack(protect(body[:-1]))
                            chosen = ("4FSK", "OFDM")[body[-1]]
                        else:
                            tx.apply_ack(decoded)
                    except ValueError:
                        pass
            if profile == "adaptive":
                switches += chosen != mode
                mode = chosen
        if not tx.confirmed:
            break
    return False, attempts, switches, elapsed


def direct_trial(args):
    seed, ch, snr, size, mode = args
    exact, tries, switches, duration = exact_object(size, mode, ch, snr, seed)
    return seed, ch, snr, size, mode, int(exact), tries, switches, round(duration, 3)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if sys.argv[1:] == ["spectrum"]:
        writer.writerow(
            [
                "mode",
                "rapp",
                "obw99_hz",
                "mean26_lo",
                "mean26_hi",
                "max_short_window_outside_500_db",
                "mean_power_db",
                "seconds",
            ]
        )
        spectra(writer)
    elif sys.argv[1:] == ["noise"]:
        writer.writerow(["mode", "windows", "triggered_or_header", "fec_blocks", "valid_compact_crc"])
        counts = {m: [0, 0, 0] for m in DATA_MODES}
        for i in range(400):
            rng = np.random.default_rng([7312, i])
            noise = (rng.normal(size=FS * 24) + 1j * rng.normal(size=FS * 24)) / np.sqrt(2)
            for mode in DATA_MODES:
                raw, onset = receive(mode, noise, COMPACT_WIRE)
                counts[mode][0] += onset is not None
                counts[mode][1] += raw is not None
                if raw is not None:
                    try:
                        seq, last = raw[2:4]
                        end = 12 + (last if seq >> 4 == (seq & 15) else 112)
                        if not any(raw[end:]):
                            Inbox().accept(raw[:end], binding=(1, 1))
                            counts[mode][2] += 1
                    except ValueError:
                        pass
        writer.writerows((mode, 400, *v) for mode, v in counts.items())
    elif sys.argv[1:] == ["direct"]:
        writer.writerow(
            [
                "seed",
                "channel",
                "peak_snr_db",
                "bytes",
                "mode",
                "exact",
                "attempts",
                "switches",
                "seconds",
            ]
        )
        tasks = (
            (seed, ch, snr, size, mode)
            for seed in range(7001, 7009)
            for ch, snr in [("awgn", 12), ("mid_moderate", -6), ("mid_moderate", 0), ("vhf_rician", 6)]
            for size in (200, 500, 2048)
            for mode in (*DATA_MODES, "adaptive")
        )
        with ProcessPoolExecutor(3) as pool:
            for row in pool.map(direct_trial, tasks):
                writer.writerow(row)
                sys.stdout.flush()
    else:
        raise SystemExit("choose spectrum, noise or direct")
