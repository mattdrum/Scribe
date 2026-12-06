import unittest
from unittest.mock import Mock, patch

import numpy as np

from crc_drift import K, checksum, decode_checked


class TestFrameIntegrity(unittest.TestCase):
    def test_crc32_check_vector(self):
        self.assertEqual(checksum(b"123456789").hex(), "cbf43926")

    def test_acceptance_requires_crc_and_convergence(self):
        body = bytes(K // 8 - 4)
        block = body + checksum(body)
        corrupted = b"\x01" + block[1:]
        mode = Mock()
        mode.rx.return_value = np.ones(1)
        for data, converged, expected in ((block, True, body), (block, False, None),
                                          (corrupted, True, None)):
            bits = np.unpackbits(np.frombuffer(data, dtype=np.uint8))
            with patch("crc_drift.decode", return_value=(bits, 1, converged)):
                self.assertEqual(decode_checked(mode, [], 0, 0), expected)
