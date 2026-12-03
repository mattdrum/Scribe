"""SCRIBE-FM v0 prototype modem (clean-room, Rattlegram-like COFDM for FM voice channels).

Waveform (8000 Hz internal rate):
  * OFDM, N=1280 FFT (6.25 Hz carrier spacing), 160-sample (20 ms) cyclic prefix -> 180 ms symbols
  * 256 carriers centred on 1500 Hz -> 700 .. 2293.75 Hz occupied
  * burst  = lead-in noise symbols (VOX / squelch / AGC settle) + frames back-to-back + short tail
  * frame  = Schmidl-Cox sync symbol (even carriers, PN BPSK) + header symbol (DBPSK across
             frequency, carries callsign) + nsym payload symbols (DQPSK across time per carrier)
  * FEC    = K=7 (171,133) convolutional code, soft Viterbi; r=1/2 or punctured 2/3; optional
             repetition; random bit interleaver; CRC-32 per frame, CRC-16 on header
  * multi-frame: messages split into frames; optional Reed-Solomon erasure parity frames across
             frames (FEC-only broadcast); every header carries callsign, msg id, index, k, m.
Production would port aicodix's polar code (CA-SCL) instead of the convolutional code.
"""
import binascii, zlib, wave
import numpy as np
from scipy import signal as sps

FS = 8000
N = 1280
CP = 160
L = N + CP
NC = 256
F0 = 1500.0
BIN0 = int(F0 * N / FS) - NC // 2          # 112 -> 700 Hz
BINS = np.arange(BIN0, BIN0 + NC)
BITS_PER_SYM = 2 * NC
SCRAMBLE_SEED = 0x5C1BE
MODES = {  # mode id: (name, code rate num/den, repetition)
    0: ("robust", (1, 2), 2),
    1: ("normal", (1, 2), 1),
    2: ("fast",   (2, 3), 1),
}
DEFAULT_NSYM = {0: 8, 1: 8, 2: 8}
CLIP = 2.8
BACKOFF = 40   # samples (5 ms) into the cyclic prefix   # peak/rms clip ratio (~8.9 dB PAPR) before band-limiting

# ---------------------------------------------------------------- helpers
def _rng(seed):
    return np.random.default_rng(seed)

SYNC_PN = _rng(1)
SYNC_PN = 1 - 2 * SYNC_PN.integers(0, 2, NC // 2)

def base37(call):
    acc = 0
    for c in call.upper()[:9]:
        if c.isdigit(): v = ord(c) - 48 + 1
        elif "A" <= c <= "Z": v = ord(c) - 65 + 11
        else: v = 0
        acc = acc * 37 + v
    return acc

def unbase37(v):
    s = ""
    while v:
        v, r = divmod(v, 37)
        s = (" 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[r]) + s
    return s.strip()

def bytes_to_bits(b):
    return np.unpackbits(np.frombuffer(bytes(b), np.uint8))

def bits_to_bytes(bits):
    return np.packbits(bits.astype(np.uint8)).tobytes()

def int_bits(v, n):
    return np.array([(v >> (n - 1 - i)) & 1 for i in range(n)], np.uint8)

def bits_int(b):
    v = 0
    for x in b: v = (v << 1) | int(x)
    return v

# ---------------------------------------------------------------- conv code K=7
G = (0o171, 0o133)
K = 7
NS = 1 << (K - 1)
_par = lambda x: bin(x).count("1") & 1
OUT = np.zeros((NS, 2, 2), np.uint8)       # OUT[state, u] -> (o0, o1)
for s in range(NS):
    for u in range(2):
        reg = (u << (K - 1)) | s
        OUT[s, u] = (_par(reg & G[0]), _par(reg & G[1]))
_ns = np.arange(NS)
P0 = (_ns << 1) & (NS - 1)
P1 = P0 | 1
UIN = _ns >> (K - 2)
O_P0 = OUT[P0, UIN].astype(np.float64)     # (NS,2)
O_P1 = OUT[P1, UIN].astype(np.float64)
S_P0 = 1 - 2 * O_P0
S_P1 = 1 - 2 * O_P1

def conv_encode(bits):
    s = 0
    out = np.empty(2 * len(bits), np.uint8)
    for i, u in enumerate(bits):
        out[2 * i:2 * i + 2] = OUT[s, u]
        s = ((int(u) << (K - 1)) | s) >> 1
    return out

def viterbi(llr):
    """llr: (2T,) positive => bit 0. Returns T decoded bits (tail-terminated)."""
    T = len(llr) // 2
    L2 = llr.reshape(T, 2)
    pm = np.full(NS, -1e9); pm[0] = 0.0
    dec = np.empty((T, NS), np.uint8)
    for t in range(T):
        l = L2[t]
        c0 = pm[P0] + S_P0 @ l
        c1 = pm[P1] + S_P1 @ l
        d = c1 > c0
        dec[t] = d
        pm = np.where(d, c1, c0)
    s = 0
    out = np.empty(T, np.uint8)
    for t in range(T - 1, -1, -1):
        out[t] = s >> (K - 2)
        s = P1[s] if dec[t, s] else P0[s]
    return out

PUNCT = {(1, 2): np.array([1, 1], bool), (2, 3): np.array([1, 1, 1, 0], bool)}

def fec_encode(bits, rate):
    c = conv_encode(np.concatenate([bits, np.zeros(K - 1, np.uint8)]))
    p = PUNCT[rate]
    mask = np.resize(p, len(c))
    return c[mask]

def fec_decode(llr, ninfo, rate):
    p = PUNCT[rate]
    nc = 2 * (ninfo + K - 1)
    mask = np.resize(p, nc)
    full = np.zeros(nc)
    full[mask] = llr[:mask.sum()]
    return viterbi(full)[:ninfo]

def coded_len(ninfo, rate):
    return int(np.resize(PUNCT[rate], 2 * (ninfo + K - 1)).sum())

def payload_capacity(mode, nsym):
    _, rate, rep = MODES[mode]
    total = nsym * BITS_PER_SYM // rep
    ninfo = 0
    # largest byte count whose coded length fits
    b = 0
    while coded_len(8 * (b + 1) + 32, rate) <= total:
        b += 1
    return b

def interleaver(n, seed):
    return _rng(seed).permutation(n)

# ---------------------------------------------------------------- header
HDR_BITS = 96 + 16
HDR_CODED = coded_len(HDR_BITS, (1, 2))     # 236
HDR_PERM = interleaver(NC - 1, 77)

def pack_header(call, mode, nsym, idx, k, m, plen, msgid):
    b = np.concatenate([int_bits(base37(call), 48), int_bits(mode, 2), int_bits(nsym, 6),
                        int_bits(idx, 8), int_bits(k, 8), int_bits(m, 4), int_bits(plen, 9),
                        int_bits(msgid, 11)])
    crc = binascii.crc_hqx(bits_to_bytes(b), 0xFFFF)
    return np.concatenate([b, int_bits(crc, 16)])

def unpack_header(b):
    body, crc = b[:96], bits_int(b[96:112])
    if binascii.crc_hqx(bits_to_bytes(body), 0xFFFF) != crc:
        return None
    f = [48, 2, 6, 8, 8, 4, 9, 11]; o = 0; v = []
    for n in f:
        v.append(bits_int(body[o:o + n])); o += n
    return dict(call=unbase37(v[0]), mode=v[1], nsym=v[2], idx=v[3], k=v[4], m=v[5], plen=v[6], msgid=v[7])

# ---------------------------------------------------------------- symbols
def _ofdm(freq):
    """freq: complex values on BINS -> real time symbol with CP (unit-ish power)."""
    X = np.zeros(N // 2 + 1, complex)
    X[BINS] = freq
    x = np.fft.irfft(X, N) * N / np.sqrt(2 * NC)
    return np.concatenate([x[-CP:], x])

def sync_symbol():
    f = np.zeros(NC, complex)
    f[0::2] = SYNC_PN * np.sqrt(2)
    return _ofdm(f)

def noise_symbol(rng):
    return _ofdm((1 - 2 * rng.integers(0, 2, NC) + 1j * (1 - 2 * rng.integers(0, 2, NC))) / np.sqrt(2))

def scramble(data, n):
    ks = _rng(SCRAMBLE_SEED).integers(0, 256, n, dtype=np.uint8)
    return bytes(np.frombuffer(bytes(data), np.uint8) ^ ks)

def build_frame(call, mode, nsym, idx, k, m, payload, plen, msgid):
    """payload: bytes (padded to capacity); plen = meaningful length."""
    _, rate, rep = MODES[mode]
    cap = payload_capacity(mode, nsym)
    payload = bytes(payload).ljust(cap, b"\0")
    syms = [sync_symbol()]
    hb = fec_encode(pack_header(call, mode, nsym, idx, k, m, plen, msgid), (1, 2))
    hb = np.concatenate([hb, np.zeros(NC - 1 - len(hb), np.uint8)])[HDR_PERM]
    # header: coherent BPSK on all carriers, equalised with the sync symbol's channel estimate
    ref = np.concatenate([[1.0], 1 - 2 * hb.astype(float)]).astype(complex)
    syms.append(_ofdm(ref))
    # payload
    data = scramble(payload, cap)
    info = np.concatenate([bytes_to_bits(data), int_bits(zlib.crc32(data), 32)])
    c = fec_encode(info, rate)
    total = nsym * BITS_PER_SYM
    filled = np.resize(c, total)                       # cyclic repetition fill
    filled = filled[interleaver(total, 1000 + nsym)]
    prev = ref.copy()
    for n in range(nsym):
        b = filled[n * BITS_PER_SYM:(n + 1) * BITS_PER_SYM].reshape(NC, 2).astype(int)
        s = ((1 - 2 * b[:, 0]) + 1j * (1 - 2 * b[:, 1])) / np.sqrt(2)
        prev = prev * s
        syms.append(_ofdm(prev))
    return syms

BP_SOS = sps.butter(6, [600, 2400], "bandpass", fs=FS, output="sos")

def modulate(data, call="N0CALL", mode=1, nsym=None, parity=0, msgid=None, lead=2, tail=0.1, fs_out=FS):
    """bytes -> float waveform at fs_out (peak <= ~1)."""
    data = bytes(data)
    nsym = nsym or DEFAULT_NSYM[mode]
    cap = payload_capacity(mode, nsym)
    k = max(1, -(-len(data) // cap))
    if msgid is None:
        msgid = zlib.crc32(data) & 0x7FF
    chunks = [data[i * cap:(i + 1) * cap] for i in range(k)]
    frames = []
    for i, ch in enumerate(chunks):
        ns = nsym
        if parity == 0 and i == k - 1:      # shrink last frame when no parity
            ns = 1
            while payload_capacity(mode, ns) < len(ch): ns += 1
        frames.append((i, ns, ch, len(ch)))
    if parity:
        import reedsolo
        rs = reedsolo.RSCodec(parity)
        cols = np.zeros((k, cap), np.uint8)
        for i, ch in enumerate(chunks):
            cols[i, :len(ch)] = np.frombuffer(ch, np.uint8)
        par = np.zeros((parity, cap), np.uint8)
        for j in range(cap):
            cw = rs.encode(bytes(cols[:, j]))
            par[:, j] = np.frombuffer(bytes(cw[k:]), np.uint8)
        for p in range(parity):   # parity headers carry the LAST data frame's length in plen
            frames.append((k + p, nsym, par[p].tobytes(), len(chunks[-1])))
    rng = _rng(42)
    syms = [noise_symbol(rng) for _ in range(lead)]
    for idx, ns, ch, plen in frames:
        syms += build_frame(call, mode, ns, idx, k, parity, ch, plen, msgid)
    x = np.concatenate(syms + [np.zeros(int(tail * FS))])
    x /= np.sqrt(np.mean(x ** 2))
    x = np.clip(x, -CLIP, CLIP)
    x = sps.sosfiltfilt(BP_SOS, x)
    x *= 0.9 / np.max(np.abs(x))
    if fs_out != FS:
        from math import gcd
        g = gcd(fs_out, FS)
        x = sps.resample_poly(x, fs_out // g, FS // g)
    return x

# ---------------------------------------------------------------- demod
SYNC_T = None

def _sync_ref():
    global SYNC_T
    if SYNC_T is None:
        s = sync_symbol()[CP:]
        SYNC_T = sps.hilbert(s)
    return SYNC_T

def _fft_sym(z, start):
    seg = z[start:start + N]
    if len(seg) < N: return None
    return np.fft.fft(seg)[BINS]

def _chan_est(S):
    """channel estimate on all carriers from the sync symbol (even carriers known)."""
    he = S[0::2] / (SYNC_PN * np.sqrt(2))
    k = np.arange(NC)
    re = np.interp(k, k[0::2], he.real); im = np.interp(k, k[0::2], he.imag)
    h = re + 1j * im
    # smooth a little (3-tap) to reduce noise
    hs = np.convolve(h, np.ones(3) / 3, "same"); hs[0], hs[-1] = h[0], h[-1]
    return hs

def _decode_header(H, S):
    h = _chan_est(S)
    u = H * np.conj(h) / (np.abs(h) ** 2 + 1e-12)
    # residual common phase (CFO over one symbol) via BPSK squaring
    u *= np.exp(-1j * np.angle(np.sum(u ** 2 * np.abs(h) ** 2)) / 2)
    if np.real(u[0]) < 0: u = -u                       # carrier 0 is a known +1 pilot
    w = np.abs(h) ** 2
    e = np.imag(u)
    var = np.sum(w * e ** 2) / np.sum(w) * 2 + 1e-6
    llr = np.clip(2 * np.real(u) * w / np.mean(w) / (var / 2), -20, 20)[1:]
    inv = np.argsort(HDR_PERM)
    coded = llr[inv][:HDR_CODED]
    bits = fec_decode(coded, HDR_BITS, (1, 2))
    return unpack_header(bits)

_SLOPE_G = np.linspace(-0.06, 0.06, 121)
_SLOPE_E = np.exp(-1j * np.outer(_SLOPE_G, np.arange(NC)))

def _payload_llr(Y, ref):
    """Y: (nsym, NC) received payload symbols, ref: header symbol. Returns LLRs in tx order."""
    prev = np.vstack([ref[None, :], Y[:-1]])
    d = Y * np.conj(prev)
    k = np.arange(NC)
    for n in range(len(d)):                 # per-symbol common phase + slope (CFO/SFO) tracking
        q = -(d[n] ** 4)
        sc = np.abs(_SLOPE_E @ q)               # small-slope grid search (SFO => tiny slope)
        g = _SLOPE_G[int(np.argmax(sc))]
        beta = g / 4
        alpha = np.angle(np.sum(q * np.exp(-1j * g * k))) / 4
        d[n] *= np.exp(-1j * (alpha + beta * k))
    A = np.mean(np.abs(d), axis=0) + 1e-12   # per-carrier gain
    u = d / A
    shat = (np.sign(u.real) + 1j * np.sign(u.imag)) / np.sqrt(2)
    e2 = np.abs(u - shat) ** 2
    var_k = np.mean(e2, axis=0) + 1e-3                    # per-carrier noise (speaker notches etc.)
    r_n = np.mean(e2 / var_k, axis=1, keepdims=True)       # per-symbol factor (bursts, clipping, crashes)
    var = var_k * np.maximum(r_n, 0.25)
    l0 = 2 * np.sqrt(2) * u.real / var
    l1 = 2 * np.sqrt(2) * u.imag / var
    llr = np.stack([l0, l1], axis=-1).reshape(len(d), -1).ravel()
    return np.clip(llr, -12, 12)

def _decode_payload(z, start, hdr, ref):
    mode, nsym = hdr["mode"], hdr["nsym"]
    if mode not in MODES or nsym == 0: return None
    _, rate, rep = MODES[mode]
    Y = []
    for n in range(nsym):
        y = _fft_sym(z, start + (n + 2) * L)
        if y is None: return None
        Y.append(y)
    llr = _payload_llr(np.array(Y), ref)
    total = nsym * BITS_PER_SYM
    inv = np.argsort(interleaver(total, 1000 + nsym))
    llr = llr[inv]
    cap = payload_capacity(mode, nsym)
    ninfo = 8 * cap + 32
    nc = coded_len(ninfo, rate)
    acc = np.zeros(nc)
    for i in range(0, total, nc):            # combine cyclic repetitions
        seg = llr[i:i + nc]; acc[:len(seg)] += seg
    bits = fec_decode(acc, ninfo, rate)
    data = bits_to_bytes(bits[:8 * cap])
    if zlib.crc32(data) != bits_int(bits[8 * cap:]):
        return None
    return scramble(data, cap)

def find_syncs(z, thresh=0.55):
    H = N // 2
    p = np.conj(z[:-H]) * z[H:]
    e = np.abs(z[H:]) ** 2
    cp = np.concatenate([[0], np.cumsum(p)]); ce = np.concatenate([[0], np.cumsum(e)])
    M = len(z) - N
    if M <= 0: return []
    P = cp[H:H + M] - cp[:M]
    R = ce[H:H + M] - ce[:M]
    met = np.abs(P) ** 2 / (R ** 2 + 1e-12)
    cands = []
    i = 0
    above = met > thresh
    while i < M:
        if above[i]:
            j = i
            while j < M and above[j]: j += 1
            seg = met[i:j]
            pk = i + int(np.argmax(seg))
            cands.append((pk, P[pk]))
            i = j + L  # skip ahead
        else:
            i += 1
    return cands

def demodulate_signal(x, fs=FS):
    """float waveform -> list of decoded messages (dicts with call, msgid, data, frames)."""
    if fs != FS:
        from math import gcd
        g = gcd(fs, FS)
        x = sps.resample_poly(x, FS // g, fs // g)
    x = sps.sosfiltfilt(BP_SOS, x)
    z = sps.hilbert(x)
    ref_t = _sync_ref()
    frames = []
    for pk, P in find_syncs(z):
        cfo = np.angle(P) * FS / (np.pi * N)
        t = np.arange(len(z))
        lo, hi = max(0, pk - 2 * CP), min(len(z) - N, pk + 4 * CP)
        if hi <= lo: continue
        seg = z[lo:hi + N] * np.exp(-2j * np.pi * cfo * np.arange(hi + N - lo) / FS)
        c = np.abs(sps.fftconvolve(seg, np.conj(ref_t[::-1]), "valid"))
        pk_i = int(np.argmax(c))                              # earliest strong path within 10 ms of the
        w0 = max(0, pk_i - 80)                                # peak (not the half-symbol ghost at -N/2)
        first = w0 + int(np.flatnonzero(c[w0:pk_i + 1] >= 0.6 * c[pk_i])[0])
        start = lo + first - BACKOFF                          # back off into the CP
        zz = z[start:start + (2 + 64) * L + N] * np.exp(-2j * np.pi * cfo * np.arange(min(len(z) - start, (2 + 64) * L + N)) / FS)
        Hs = _fft_sym(zz, L)
        Ss = _fft_sym(zz, 0)
        if Hs is None or Ss is None: continue
        hdr = _decode_header(Hs, Ss)
        if hdr is None: continue
        data = _decode_payload(zz, 0, hdr, Hs)
        frames.append(dict(hdr=hdr, data=data, pos=start, cfo=cfo))
    return assemble(frames), frames

def assemble(frames):
    msgs = {}
    for f in frames:
        h = f["hdr"]
        key = (h["call"], h["msgid"], h["k"], h["m"])
        msgs.setdefault(key, {})
        if f["data"] is not None:
            msgs[key][h["idx"]] = (f["data"], h["plen"])   # for parity frames plen = last data frame length
    out = []
    for (call, msgid, k, m), got in msgs.items():
        data = None
        if all(i in got for i in range(k)):
            data = b"".join(got[i][0][:got[i][1]] for i in range(k))
        elif m and len(got) >= k:
            import reedsolo
            cap = len(next(iter(got.values()))[0])
            rs = reedsolo.RSCodec(m)
            er = [i for i in range(k + m) if i not in got]
            rows = np.zeros((k + m, cap), np.uint8)
            for i, (d, _) in got.items(): rows[i] = np.frombuffer(d[:cap].ljust(cap, b"\0"), np.uint8)
            dec = np.zeros((k, cap), np.uint8)
            for j in range(cap):
                msg = rs.decode(bytearray(rows[:, j]), erase_pos=er)[0]
                dec[:, j] = np.frombuffer(bytes(msg), np.uint8)
            # last data frame length is in its header; if lost, assume caller trims via SCRIBE framing
            last_len = got[k - 1][1] if (k - 1) in got else next(v[1] for i, v in got.items() if i >= k)
            data = b"".join(dec[i].tobytes() for i in range(k - 1)) + dec[k - 1].tobytes()[:last_len]
        out.append(dict(call=call, msgid=msgid, k=k, m=m, frames_ok=sorted(got), data=data))
    return out

# ---------------------------------------------------------------- WAV I/O
def write_wav(path, x, fs=FS):
    y = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(fs); w.writeframes(y.tobytes())

def read_wav(path):
    with wave.open(path, "rb") as w:
        fs, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
        y = np.frombuffer(w.readframes(n), "<i2").astype(float) / 32768
    if ch > 1: y = y.reshape(-1, ch)[:, 0]
    return y, fs

def modulate_to_wav(data, path, fs_out=48000, **kw):
    x = modulate(data, fs_out=fs_out, **kw)
    write_wav(path, x, fs_out)
    return len(x) / fs_out

def demodulate_wav(path):
    x, fs = read_wav(path)
    msgs, _ = demodulate_signal(x, fs)
    return msgs
