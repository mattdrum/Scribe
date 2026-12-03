"""Small deterministic checks; run from quill/research/drift with unittest."""
import unittest
import numpy as np
from framing import (RMAP, GM, PRE_LEN, channel, connect, conv_decode,
                     conv_encode, header, hdr_decode, post, pre)
from postamble import detect

class TestFraming(unittest.TestCase):
    def test_trellis_roundtrip(self):
        rng=np.random.default_rng(8128)
        for _ in range(10):
            b=rng.integers(0,2,32,dtype=np.uint8)
            got=conv_decode(1-2.*conv_encode(b)[RMAP])
            np.testing.assert_equal(got,b)

    def test_header_duration_and_crc(self):
        for coded in (False,True):
            h=header(0x323a,coded)
            self.assertEqual(len(h),440*GM.sps)
            y,n0=channel(connect(pre(True),h),10,np.random.default_rng(4))
            self.assertEqual(hdr_decode(y,n0,0,coded),(0x323a,True))

    def test_scheduled_marker(self):
        for soft in (False,True):
            self.assertEqual(len(pre(soft)),PRE_LEN)
            x=post(soft)
            y=np.r_[np.zeros(101),x,np.zeros(120)]
            score,at=detect(y,106,0,soft)
            self.assertGreater(score,.85)
            self.assertLessEqual(abs(at-101),2)
if __name__=="__main__":
    unittest.main()
