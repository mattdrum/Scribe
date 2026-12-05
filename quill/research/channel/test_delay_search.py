import unittest

import numpy as np

from delay_search import PreambleDelaySearch
from run import FS, R


class TestPreambleDelaySearch(unittest.TestCase):
    def test_arrivals_after_coarse_lock_on_either_path(self):
        search = PreambleDelaySearch(R.PRE, FS)
        first = 975
        carrier = -21.5
        for delay in (1, 4, 9, 14, 18):
            y = np.zeros(first + len(R.PRE) + 50, complex)
            for offset, gain in ((0, .4+.1j), (delay, .3-.7j)):
                start = first + offset
                y[start:start + len(R.PRE)] += gain * R.PRE
            y *= np.exp(2j*np.pi * carrier * np.arange(len(y)) / FS)
            for coarse_error in (-2, delay):
                with self.subTest(delay=delay, coarse_error=coarse_error):
                    self.assertEqual(search.estimate(y, first + coarse_error, carrier),
                                     (first, delay))


if __name__ == "__main__":
    unittest.main()
