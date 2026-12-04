import unittest
import numpy as np
from scipy.signal import resample_poly

from measure import BAND, DF, FREQ, FS, spectral_sections, widths


class BandwidthTests(unittest.TestCase):
    def test_flat_band_and_disconnected_above_threshold_lobe(self):
        flat = abs(FREQ) < 100
        p = np.full(len(FREQ), 1.e-12)
        p[flat] = 1
        obw, peak, lo, hi, mean, exterior = widths(p)
        self.assertAlmostEqual(obw, .99*sum(flat)*DF, places=6)
        self.assertEqual(peak, mean)
        self.assertEqual(mean, hi-lo)
        self.assertLess(exterior, -100)
        p[np.argmin(abs(FREQ-320))] = .01
        self.assertGreater(widths(p)[3], 319)
        self.assertGreater(widths(p)[5], -26)

    def test_paired_tones_move_with_the_clock(self):
        t = np.arange(8192)/FS
        x = np.exp(2j*np.pi*320*t) + np.exp(-2j*np.pi*320*t)
        for up, offset in ((1, 320), (2, 160)):
            y = resample_poly(x, up, 1) if up == 2 else x
            sections = spectral_sections(y, np.array([1000, 3000, len(y)-1000]), 256)
            power = next(psd for name, psd, _ in sections if name == "full")
            self.assertLess(abs(abs(FREQ[power.argmax()])-offset), DF)
            self.assertAlmostEqual(power.sum()*DF, 2, delta=.04)
            self.assertEqual(power[~BAND].max() > power[BAND].max(), up==1)


if __name__ == "__main__":
    unittest.main()
