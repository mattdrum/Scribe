import unittest

import numpy as np

from header_trials import FS, burst
from multipath import delayed, realizations


class MultipathTests(unittest.TestCase):
    def test_integer_delay_does_not_wrap(self):
        samples = np.array([1., 2., 3., 4.])
        np.testing.assert_array_equal(delayed(samples, 2), [0., 0., 1., 2.])

    def test_fractional_delay_in_modem_band(self):
        t = np.arange(4096)
        for hz in (-250, -125, 0, 125, 250):
            omega = 2 * np.pi * hz / FS
            actual = delayed(np.exp(1j * omega * t), 14.5)
            expected = np.exp(1j * omega * (t - 14.5))
            np.testing.assert_allclose(actual[64:-64], expected[64:-64], atol=2e-5)

    def test_equal_paths_match_existing_simulator(self):
        for profile, snr, samples, start, carrier, word, body in realizations(1853, 0):
            if profile != "equal":
                break
            original, *params = burst(1853, 0, snr)
            self.assertEqual(params, [start, carrier, word, body])
            np.testing.assert_allclose(samples, original, atol=2e-14, rtol=0)


if __name__ == "__main__":
    unittest.main()
