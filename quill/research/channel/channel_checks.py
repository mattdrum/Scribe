"""Quick arithmetic/sample convention checks for the QUILL channel model."""
import numpy as np
from watterson import calibrate, transmit, Preset

def main():
    calibrate()
    fs = 2000.
    x = np.ones(100000,complex)
    y, lead, _g, delays = transmit(x,fs,-8,None,np.random.default_rng(9),lead=0,tail=0)
    got = np.mean(abs(y-x)**2)
    target = fs/(2500*10**(-.8))
    assert lead == 0 and delays == (0,) and abs(got/target-1)<.02
    print(f'AWGN power: empirical {got:.5f}; target {target:.5f}')
    x = np.zeros(600,complex); x[0] = 1
    y, lead, g, delays = transmit(x,fs,400,Preset(7.,1.),np.random.default_rng(23))
    assert delays == (0,14)
    ref = np.zeros_like(y)
    for p,d in enumerate(delays): ref[lead+d] = g[p,lead+d]
    assert np.max(abs(y-ref))<1e-12

if __name__ == '__main__': main()
