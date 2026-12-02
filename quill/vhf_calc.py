"""SCRIBE VHF/UHF modem variants: rates, sensitivity, airtime. Design targets, not simulations.
Run: python3 vhf_calc.py  -> prints markdown tables (vhf_tables.md)."""
import math
PAY = [48, 200, 500, 1000]
KT = -174.0  # dBm/Hz

def fmt(t):
    if t < 0.1: return "<0.1 s"
    if t < 10: return f"{t:.2f} s" if t < 1 else f"{t:.1f} s"
    if t < 120: return f"{t:.0f} s"
    if t < 7200: return f"{t/60:.1f} min"
    return f"{t/3600:.1f} h"

# Block-coded burst designs ------------------------------------------------
# keyup: radio/repeater key-up before useful signal; pre: preamble+sync; cw_n/cw_k: LDPC
# codeword size (coded bits/info bits); bps: coded bits per second on air incl. pilots;
# over: per-codeword extra seconds (re-sync words); msg_over: header 8 B + CRC-32 4 B.
D = []
def burst(name, bw, per100, keyup, pre, bps_coded, cw_n, cw_k, over=0.0, tail=0.02,
          sens="", msg_over=12, note=""):
    tcw = cw_n / bps_coded + over
    net = cw_k / 8 / tcw
    air = []
    for L in PAY:
        ncw = math.ceil((L + msg_over) * 8 / cw_k)
        air.append(keyup + pre + ncw * tcw + tail)
    D.append(dict(name=name, bw=bw, per100=per100, net=net, sens=sens, air=air, note=note))

def fountain(name, bw, per100, frame_s, payload_B, extra, sens, note=""):
    net = payload_B / frame_s
    air = [(math.ceil((L + 4) / payload_B) + extra) * frame_s for L in PAY]
    D.append(dict(name=name, bw=bw, per100=per100, net=net, sens=sens, air=air, note=note))

def dbm(ebn0, rb, nf): return KT + nf + ebn0 + 10 * math.log10(rb)
def snr2500(ebn0, rb): return ebn0 + 10 * math.log10(rb / 2500)

# ---- A1: audio through stock FM radio/repeater. Single carrier, 1800 Bd RRC a=0.25, centre
# 1700 Hz (575-2825 Hz), 1 pilot per 16 data symbols, 802.11n LDPC n=1944.
RS = 1800 * 16 / 17  # data symbols/s after pilots
for tag, bits, k, sens in [("QPSK r1/2", 2, 972, "audio SNR >= 8 dB; ~ -119 dBm (~12 dB SINAD)"),
                           ("8PSK r2/3", 3, 1296, "audio SNR >= 15 dB; ~ -116 dBm (~20 dB SINAD)"),
                           ("16QAM r3/4", 4, 1458, "audio SNR >= 22 dB; ~ -110 dBm (near full quieting)")]:
    burst(f"A1 FM audio, {tag} (via repeater)", "2.25 kHz audio in 12.5/25 kHz FM ch.", "1 per FM channel (8 or 4 per 100 kHz)",
          keyup=0.5, pre=0.10, bps_coded=RS * bits, cw_n=1944, cw_k=k, sens=sens)
# ---- A2: 9600-baud data port (flat), binary scrambled FSK (G3RUH-compatible waveform), LDPC r2/3
burst("A2 FM 9600-port, 2-FSK 9600 Bd r2/3 (simplex)", "~16 kHz (needs 25 kHz ch.)", "4 per 100 kHz",
      keyup=0.05, pre=0.02, bps_coded=9600, cw_n=1944, cw_k=1296,
      sens=f"{dbm(8 + 3, 6400, 6):.0f} dBm (Eb/N0 8 dB + 3 dB radio loss, NF 6 dB)")
# ---- B1: SSB fast/meteor-scatter, OQPSK 2000 Bd, 288-bit frames (16 sync + LDPC(272,200)),
# 20 B payload/frame + 24-bit header + CRC-16, fountain (RaptorQ-style) across frames.
fountain("B1 SSB scatter/tropo, OQPSK 2000 Bd fountain", "2.4 kHz", "1 per 2.5 kHz SSB; 40 per 100 kHz",
         frame_s=0.144, payload_B=20, extra=2,
         sens=f"{snr2500(5.5, 160 / 0.144):+.0f} dB in 2500 Hz per frame (Eb/N0 5.5 dB)",
         note="time = open-path time; meteor scatter wall time is set by ping rate")
# ---- B2: noncoherent 64-FSK, GF(64) LDPC (200,100) symbols = 75 B/cw, 1 pilot per 8.
for tag, rs, spacing_mult, bwtxt, per in [("tropo 31.25 Bd", 31.25, 1, "2.0 kHz", "1 per 2.5 kHz; 40 per 100 kHz"),
                                          ("EME-A 3.33 Bd (6 m/2 m)", 10 / 3, 1, "213 Hz", "~10 per 2.5 kHz"),
                                          ("EME-C 3.33 Bd x4 spacing (23 cm)", 10 / 3, 4, "853 Hz", "~2 per 2.5 kHz")]:
    rb = rs * 6 * 0.5 * 8 / 9
    pen = {1: 0.0, 4: 1.0}[spacing_mult]  # spread-matched spacing still costs ~1 dB (cf. WSJT-X Table 8)
    burst(f"B2 SSB weak-signal 64-FSK, {tag}", bwtxt, per, keyup=0.05, pre=16 / rs,
          bps_coded=rs * 6 * 8 / 9, cw_n=1200, cw_k=600, tail=0.0,
          sens=f"{snr2500(4.5 + pen, rb):+.1f} dB in 2500 Hz (Eb/N0 {4.5 + pen:.1f} dB)")
# ---- C: native digital 4FSK/4GFSK, 802.11n LDPC n=1944, 16-symbol sync word per codeword
burst("C1 4FSK 4800 Bd r2/3 (M17 PHY, 12.5 kHz)", "~9 kHz", "8 per 100 kHz", keyup=0.02, pre=0.04,
      bps_coded=9600, cw_n=1944, cw_k=1296, over=16 / 4800,
      sens=f"{dbm(8, 6400, 5):.0f} dBm (Eb/N0 8 dB, NF 5 dB)")
burst("C2 4FSK 9600 Bd r3/4 (25 kHz)", "~14-16 kHz (Carson 18.7)", "4 per 100 kHz", keyup=0.02, pre=0.02,
      bps_coded=19200, cw_n=1944, cw_k=1458, over=16 / 9600,
      sens=f"{dbm(10, 14400, 5):.0f} dBm (Eb/N0 10 dB, NF 5 dB)")
burst("C3 4GFSK 38.4 kBd r3/4 (100 kHz; 1.25 m/70 cm only)", "~75 kHz", "1 per 100 kHz", keyup=0.02, pre=0.01,
      bps_coded=76800, cw_n=1944, cw_k=1458, over=16 / 38400,
      sens=f"{dbm(9, 57600, 5):.0f} dBm (Eb/N0 9 dB, NF 5 dB)")

# ---- reference modes (published figures; airtime = hypothetical carriage of binary data)
REF = []
def ref(name, bw, net_Bps, sens, per_msg_B=None, msg_s=None, fixed=0.0, src=""):
    if per_msg_B:
        air = [math.ceil(L / per_msg_B) * msg_s for L in PAY]; net = per_msg_B / msg_s
    else:
        air = [fixed + L / net_Bps for L in PAY]; net = net_Bps
    REF.append(dict(name=name, bw=bw, net=net, sens=sens, air=air, src=src))
ref("FT8 (77-bit msg; ~9 B binary per msg)", "50 Hz", None, "-21 dB", 9, 12.64, src="WSJT-X Table 7; TX time only, x2 wall time with T/R")
ref("Q65-30A", "217 Hz", None, "-24.8 dB", 9, 25.5, src="WSJT-X Table 7")
ref("Q65-60A (2 m EME)", "108 Hz", None, "-27.6 dB", 9, 51.0, src="WSJT-X Table 7")
ref("MSK144 (per 72 ms frame)", "2.4 kHz", None, "n/a (ping-limited)", 9, 0.072, src="WSJT-X Fast modes table; open-path time, each msg must be caught")
ref("AX.25 1200 AFSK (connected, typical)", "FM ch.", 57, "~12 dB SINAD", fixed=3, src="results.md 5")
ref("AX.25 9600 G3RUH (typical)", "25 kHz ch.", 125, "—", fixed=1.5, src="results.md 5")
ref("M17 packet (4FSK 9600)", "9 kHz", 562, "—", fixed=0.5, src="results.md 5, M17 spec")

out = []
P = out.append
P("| Design | Occupied BW | Channels per allotment | Net rate (bulk) | Sensitivity (target) | 48 B | 200 B | 500 B | 1000 B |")
P("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
for d in D:
    net = f"{d['net']:.1f} B/s ({d['net']*8:.0f} b/s)" if d['net'] < 100 else f"{d['net']:.0f} B/s ({d['net']*8/1000:.1f} kb/s)"
    P(f"| {d['name']} | {d['bw']} | {d['per100']} | {net} | {d['sens']} | " + " | ".join(fmt(t) for t in d['air']) + " |")
P("")
P("| Reference mode | BW | Net rate | Threshold (2500 Hz) | 48 B | 200 B | 500 B | 1000 B | basis |")
P("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
for r in REF:
    P(f"| {r['name']} | {r['bw']} | {r['net']:.1f} B/s | {r['sens']} | " + " | ".join(fmt(t) for t in r['air']) + f" | {r['src']} |")
s = "\n".join(out)
open("vhf_tables.md", "w").write(s + "\n")
print(s)
