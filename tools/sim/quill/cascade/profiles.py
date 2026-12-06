"""Two independent oscillator histories and an optional common Doppler path, in Hz."""

from pathlib import Path
import csv
import numpy as np

PROFILES = ("digital", "digital_path", "cold718", "cold718_path", "cold718_blind", "cold718_blind_path")
RF_HZ = 10_000_000


def curve(t, rig, params):
    amplitude, static, tau = params
    if rig == "digital":
        # Sum of fixed and thermal errors remains within ±0.5 ppm at 10 MHz.
        return 2.5 * (static + amplitude * np.exp(-t / tau))
    # Age zero corresponds to the first specified point, one minute after power-on.
    return 200 * amplitude * np.exp(-t / tau)


def errors(t, profile, rng, reverse, slot, rf_hz=RF_HZ, *, reverse_total=False):
    # Recreate the same station pair on the reverse link; continue their clocks.
    rig = "digital" if profile.startswith("digital") else "cold718"
    params = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(180, 900)) for _ in range(2)]
    age = t + slot
    thermal_age = age * 2 if profile == "cold718_fast_path" else age
    differential = curve(thermal_age, rig, params[0]) - curve(thermal_age, rig, params[1])
    if rig == "digital":
        differential *= rf_hz / RF_HZ
    if rig == "cold718" and "blind" not in profile:
        # Once-only manual centering at the DATA slot start, retained for its ACK.
        differential -= curve(0, rig, params[0]) - curve(0, rig, params[1])
        differential += rng.uniform(-3, 3)
    if profile == "digital_step_path":
        differential += np.where(age >= 80, 160.0, 0.0)
    if profile == "cold718_retune_path":
        # At 90 s the operator re-centers the pair once; both oscillators keep warming.
        retune = curve(90.0, rig, params[0]) - curve(90.0, rig, params[1])
        origin = curve(0.0, rig, params[0]) - curve(0.0, rig, params[1])
        differential -= np.where(age >= 90, retune - origin, 0.0)
    if reverse and not reverse_total:
        differential = -differential
    if profile.endswith("_path"):
        phase = rng.uniform(-np.pi, np.pi)
        period = rng.uniform(600, 3600)
        differential += 1.5 * (rf_hz / RF_HZ) * np.sin(phase + (t + slot) * 2 * np.pi / period)
    return -differential if reverse and reverse_total else differential


def load_curve(path):
    with Path(path).open() as f:
        rows = list(csv.DictReader(f))
    if len(rows) < 2:
        raise ValueError("at least two measured seconds required")
    times = np.array([float(r["time_s"]) for r in rows])
    offsets = np.array([float(r["offset_hz"]) if int(r["valid"]) else np.nan for r in rows])
    if not np.isfinite(times).all() or (np.diff(times) <= 0).any():
        raise ValueError("nonmonotonic measurement times")
    return times, offsets


def interpolate_curve(trace, times):
    t, f = trace
    if times.min() < t[0] or times.max() > t[-1]:
        raise ValueError("requested replay exceeds measured time interval")
    start = max(0, np.searchsorted(t, times.min(), side="right") - 1)
    stop = min(len(t), np.searchsorted(t, times.max(), side="left") + 1)
    if not np.isfinite(f[start:stop]).all() or (np.diff(t[start:stop]) > 2.01).any():
        raise ValueError("measurement dropout in requested replay interval")
    return np.interp(times, t, f)
