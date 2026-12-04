"""Delay-aware path-constrained coherent/banded equalization experiment.

The 'oracle' arm uses the known per-sample channel and clock; it is not a
deployable equalizer. The 'pilot' arm uses known differential delay and symbol
clock but estimates fading solely from the packet's existing pilots.
"""
import numpy as np
from numba import njit
from scipy.linalg import solve
from quill_phy import FS, rrc

M = np.arange(-2, 6)

def pulse(gm, delays, m=M):
    # Fit effective discrete Laurent pulse to known random GMSK training.
    # No payload bits are used; fixed CPE is absorbed into complex path gains.
    sps = gm.sps
    r = np.random.default_rng(512)
    n = 25000
    d = r.choice([-1., 1.], n)
    x = gm.modulate(d)
    h = rrc(.5, sps, 6)
    z = np.convolve(x, h, 'same')
    idx = np.arange(16, n-16)
    D = d[idx[:, None] - m]
    return np.array([np.linalg.lstsq(D, z[idx*sps+1-delay]*(1j)**(-(idx%4)),rcond=None)[0] for delay in delays])

@njit
def bcjr(o, g, noise, la):
    n, memory = g.shape
    states = 1 << (memory-1)
    mask = states - 1
    alpha = np.full((n+1,states), -1e20); alpha[0,:] = 0.
    gam = np.empty((n, states, 2))
    signs = np.zeros((states, memory-1))
    for s in range(states):
        for j in range(memory-1): signs[s,j] = 1. - 2.*((s >> j)&1)
    for k in range(n):
        for s in range(states):
            prev = 0j
            for j in range(1,memory): prev += g[k,j] * signs[s,j-1]
            for u in range(2):
                du = 1.0-2.*u
                ns = ((s << 1)|u)&mask
                e = o[k]-g[k,0]*du-prev
                v = -((e.real**2+e.imag**2)/noise)+.5*du*la[k]
                gam[k,s,u] = v
                alpha[k+1,ns] = np.logaddexp(alpha[k+1,ns], alpha[k,s]+v)
        alpha[k+1,:] -= np.max(alpha[k+1,:])
    beta = np.zeros(states)
    llr = np.empty(n)
    for k in range(n-1,-1,-1):
        step = np.full(states, -1e20)
        logits = np.full(2,-1e20)
        for s in range(states):
            for u in range(2):
                ns = ((s << 1)|u)&mask
                v = gam[k,s,u]+beta[ns]
                step[s] = np.logaddexp(step[s],v)
                logits[u] = np.logaddexp(logits[u],alpha[k,s]+v)
        beta = step-np.max(step)
        llr[k] = logits[0]-logits[1]
    return llr

def decode_llr(y, mode, n0, f0, clean_n, ref, preset, basis, oracle=None):
    soft = symbol_llr(y, mode.gm, n0, f0, clean_n, ref, preset, basis,
                      mode.lay, mode.nhdr, mode.gm.blk, oracle)
    Li = np.empty(mode.nbits)
    Li[mode.perm] = soft
    return Li[:mode.code.n]


def symbol_llr(y, gm, n0, f0, clean_n, ref, preset, basis, layout, nhdr, block, oracle=None):
    """Pilot equalization for either a protected header or the bulk symbol layout."""
    N, pil, dat, nb = layout
    t = np.arange(len(y)) / FS
    h = rrc(.5, gm.sps, 6)
    yy = y * np.exp(-2j*np.pi*f0*t)
    z = np.convolve(yy, h, 'same')
    noise = np.mean(np.abs(z[100:clean_n-100])**2)
    k = np.arange(nhdr+N)
    pos = n0+ref+1+k*gm.sps
    r = z[pos]*(1j)**(-(k%4))
    pilot_symbols = np.tile(gm.pilot, nb)
    q = np.arange(gm.npil)[:,None]-M
    known = (q>=0)&(q<gm.npil)
    d = np.where(known,gm.pilot[np.clip(q,0,gm.npil-1)],0.)
    if oracle is not None:
        G = oracle[:,pos].T @ basis
        # Modulator starts with a clipped transmit pulse. Its initial-symbol-
        # dependent constant phase is not in the simulator's fading taps.
        ip = nhdr+pil
        pred = np.sum(G[ip] * np.tile(d,(nb,1)),axis=1)
        cpe = np.vdot(pred,r[ip])
        G *= np.exp(1j*np.angle(cpe))
    else:
        # For each 8-symbol run, regress known-symbol contributions on the two
        # calibrated path templates; marginalize unknown edge symbols as noise
        # (diagonal approximation), smooth complex gains at calibrated Doppler.
        X = d @ basis.T
        edge = np.sum((~known) * (np.sum(abs(basis)**2,axis=0)/len(basis)), axis=1)
        W = 1/(noise+edge)
        A = X.conj().T @ (W[:,None]*X)
        cov = np.linalg.inv(A+1e-10*np.eye(len(basis)))
        ls = (r[nhdr+pil].reshape(nb,-1)*W) @ X.conj() @ cov.T
        tp = (nhdr+np.arange(nb)*block+(.5*(gm.npil-1)))/gm.rb
        gamma = -2*np.pi**2*(preset.spread/2)**2
        C = np.exp(gamma*(tp[:,None]-tp[None,:])**2)/len(basis)
        G = np.empty((len(k),len(basis)),complex)
        for i in range(len(basis)):
            coeff = solve(C+max(cov[i,i].real,1e-8)*np.eye(nb),ls[:,i],assume_a='pos')
            # Linear interpolation is wrong for unresolved fast fading: interpolate
            # the conditional mean itself from its exact covariance kernel.
            for start in range(0,len(k),1024):
                sl = slice(start,start+1024)
                out = np.exp(gamma*(k[sl,None]/gm.rb-tp[None,:])**2)/len(basis)
                G[sl,i] = out @ coeff
        G = G @ basis
    pad = -M[0]
    o = np.r_[np.zeros(pad,dtype=complex),r[:-pad]]
    gg = np.r_[np.zeros((pad,len(M)),dtype=complex),G[:-pad]]
    la = np.zeros(len(k)); la[nhdr+pil] = 30*pilot_symbols
    app = bcjr(o,gg, max(noise,1e-8),la)
    return app[nhdr+dat]
