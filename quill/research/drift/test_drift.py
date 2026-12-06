"""Deterministic sign, alias and correction tests without LDPC graph construction."""
import unittest
from types import SimpleNamespace
import numpy as np
from drift_sweep import apply_drift, pilot_estimate
from quill_phy import FS, GMSK, channel, gen_preamble

class TestDrift(unittest.TestCase):
    def test_dechirp_unit_signal(self):
        tau=2500
        t=(np.arange(10000)-tau)/FS
        f,a=2.1,-.5
        y=np.exp(2j*np.pi*(f*t+.5*a*t*t))
        np.testing.assert_allclose(apply_drift(y,tau,f,a),1,atol=1e-12)

    def test_pilot_alias_and_slope(self):
        g=GMSK(BT=.25)
        rng=np.random.default_rng(8893)
        nhead=440
        lay=g.layout(100*56)
        n,ip,_,nb=lay
        s=1-2.*rng.integers(0,2,nhead+n)
        s[nhead+ip]=np.tile(g.pilot,nb)
        tx=np.r_[gen_preamble(),g.modulate(s)]
        for rate in (-.5,.5):
            y,tau=channel(tx,10,rng,f0=10,drift=rate)
            fhat=10+rate*(tau/FS+.56)
            f,a,q=pilot_estimate(y,SimpleNamespace(gm=g,nhdr=nhead,lay=lay),tau,fhat)
            self.assertAlmostEqual(a,rate,delta=.02)
            self.assertAlmostEqual(f,-rate*.56,delta=.20)
            self.assertGreater(q,.80)

if __name__=="__main__": unittest.main()
