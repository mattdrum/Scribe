"""QUILL complex HF channel presets, F.1487 Annexes 2–3."""
from dataclasses import dataclass
import numpy as np
from scipy.signal import resample_poly

@dataclass(frozen=True)
class Preset:
    delay_ms: float
    spread: float  # full 2 sigma Doppler POWER width, Hz

PRESETS = {
    "mid_quiet": Preset(.5, .1),
    "mid_moderate": Preset(1, .5),
    "mid_disturbed": Preset(2, 1),
    "mid_nvis": Preset(7, 1),
    "high_quiet": Preset(1, .5),
    "high_moderate": Preset(3, 10),
    "high_disturbed": Preset(7, 30),
}

def fading(n, fs, spread, rng):
    """Independent circular complex Gaussian FIR-shaped realization, E|g|²=1.
    H is amplitude, so exp(-f²/4σ²) gives PSD exp(-f²/2σ²).
    Generate at 200 Hz and bandlimited-interpolate to the modem clock.
    """
    fs_lo = 200
    if int(fs) != fs or int(fs) % fs_lo:
        raise ValueError('sample rate must be an integer multiple of 200 Hz')
    if not 0 < spread <= 30:
        raise ValueError('validated for 0 < spread <= 30 Hz')
    up = int(fs) // fs_lo
    sigma = spread / 2
    pad = 32
    length = (n + up - 1) // up + 2 * pad
    nfft = 1 << max(length * 2, int(12 * fs_lo / sigma)).bit_length()
    f = np.fft.fftfreq(nfft, 1 / fs_lo)
    H = np.exp(-.25 * (f / sigma)**2)
    # Complex standard normal IID Fourier coefficients. IFFT divides by nfft.
    w = (rng.normal(size=nfft) + 1j * rng.normal(size=nfft)) / np.sqrt(2)
    low = np.fft.ifft(w * H * (nfft / np.linalg.norm(H)))[:length]
    return resample_poly(low, up, 1, window=('kaiser', 8.6))[pad*up:pad*up+n]

def transmit(x, fs, snr, preset, rng, f0=0, lead=1.5, tail=.5):
    """Simulate single occupied subchannel. Unit mean total received power,
    white complex noise variance FS/(2500*10**(SNR/10)). Returns noise-free taps
    to support explicitly genie-only comparison; not supplied to baseline RX.
    """
    n0 = round(lead * fs)
    y = np.pad(x, (n0, round(tail * fs)))
    n = len(y)
    if preset is None:
        g = np.ones((1, n), dtype=complex)
        ds = (0,)
    else:
        delay_samples = preset.delay_ms * fs / 1000
        if abs(delay_samples - round(delay_samples)) > 1e-9:
            raise ValueError('fractional delays not supported')
        ds = (0, round(delay_samples))
        g = np.stack([fading(n, fs, preset.spread, rng) for _ in ds]) / np.sqrt(2)
    phase = np.exp(2j * np.pi * f0 * np.arange(n) / fs)
    result = np.zeros_like(y)
    for h, d in zip(g, ds):
        result[d:] += h[d:] * y[:n-d]
    result *= phase
    noise_sigma = np.sqrt(fs / (2 * 2500 * 10 ** (snr/10)))
    return result + noise_sigma * (rng.normal(size=n) + 1j*rng.normal(size=n)), n0, g, ds

def calibrate():
    """Empirical power, lagged ACF, pseudoautocovariance and cross correlation."""
    rng = np.random.default_rng(242)
    for spread in (.1, .5, 1., 10., 30.):
        fs = 200
        n = round(1800 / spread * fs)
        a, b = (fading(n, fs, spread, rng) for _ in range(2))
        # One lag with appreciable decorrelation, independent of condition.
        lag = round(.45 * fs / spread)
        theory = np.exp(-2 * np.pi**2 * (spread/2 * lag/fs)**2)
        power = np.mean(abs(a)**2)
        rho = np.mean(a[lag:] * a[:-lag].conj()).real / power
        cross = abs(np.mean(a * b.conj()))
        pseudo = abs(np.mean(a*a))
        # Power-weighted RMS Doppler from the sampled first difference,
        # correcting finite-difference attenuation using the exact Gaussian ACF.
        delta_rho = np.mean(abs(np.diff(a))**2) / (2*power)
        sigma_est = fs * np.sqrt(-np.log1p(-delta_rho)/(2*np.pi**2))
        spread_est = 2*sigma_est
        print(f'{spread:.1f} Hz power={power:.3f}, rho={rho:.3f}/{theory:.3f}, cross={cross:.3f}, pseudo={pseudo:.3f}, measured spread={spread_est:.3f} Hz')
        assert .90 < power < 1.10
        assert abs(rho - theory) < .06
        assert cross < .10 and pseudo < .10
        assert abs(spread_est / spread - 1) < .05

if __name__ == '__main__':
    calibrate()
