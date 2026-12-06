# Complete-burst HF bandwidth

**Carry the 250 b/s candidate forward for offline receiver work.** Its largest
whole-burst mean-referenced −26 dB width was 302.7 Hz, compared with 600.6 Hz
for 500 b/s F4. At 300 b/s the worst short window came within 0.4 dB of the
−26 dB level at the outside of a fixed 500 Hz band. At 250 b/s the corresponding
margin was 8.9 dB. The price is a 120 s burst for a 1,008 B body. This exceeds
the net design's initial 60 s HF grant cap. A shorter codeword or a different
grant profile would need a separate airtime and receiver assessment.

| Bulk GMSK bit rate | Keyed duration | Median whole-burst OBW99 | Maximum whole-burst peak-referenced −26 dB width | Maximum whole-burst mean-referenced −26 dB width | Worst short-window level outside ±250 Hz |
|---|---:|---:|---:|---:|---:|
| 500 b/s (F4) | 59.996 s | 429.4 Hz | 565.4 Hz | 600.6 Hz | −5.0 dB |
| 300 b/s | 99.994 s | 258.1 Hz | 339.8 Hz | 362.3 Hz | −26.4 dB |
| 250 b/s | 119.992 s | 215.2 Hz | 284.2 Hz | 302.7 Hz | −34.9 dB |

The table pools both analysis window sizes across 27 bursts per profile. The
widest **section-averaged** mean-referenced widths were 613.3, 367.2 and
306.6 Hz respectively, each in a protected header. For spectra averaged over
the entire burst, the strongest bin outside ±250 Hz was −15.7, −35.5 and
−47.3 dB respectively relative to mean PSD inside that band. Short-window
peaks in the last column use the same reference within each individual window.
The historical data-only figures were 427 Hz for OBW99, about 494 Hz for the
central 99.75% width and about 557 Hz for width at −26 dB from peak PSD.
These metrics have different reference levels. [Earlier baseline](../BASELINE.md)
· [Per-frame and per-section measurements](bursts.csv) · [Spectra](../plots/framed_bandwidth.png)

## Waveform and measurement

1. Generate the complete, phase-connected F4 framing experiment at 2,000
   complex samples/s. Include the smoothed 56-tone-symbol preamble, protected
   convolutional header, IRA-coded and interleaved bulk body with pilots, and
   seven-tone-symbol postamble. Retain both 20-sample amplitude ramps and all
   internal joins. Frames 0–23 have independently seeded random bodies.
   Frames 24–26 repeat bytes 00, FF and AA, respectively, before the body CRC
   and channel coding. A fresh 16-bit header word is drawn for each frame.
2. Use the identical symbols, BT=0.25, pilot placement and codeword for all
   profiles. Stretch the **entire** burst by 5/3 or 2 via band-limited
   polyphase interpolation (Kaiser beta 9) and play the model at the original
   sample rate. The 250 b/s preamble therefore runs at 25 symbols/s with
   25 Hz tone spacing and the key ramps become 20 ms. All receiver templates,
   pilot clocks and slot durations would need corresponding changes. A
   receiver threshold or goodput at either new rate has not been established.
3. Estimate two-sided PSD using power-averaged Hann periodograms, 75% overlap,
   256 and 512 sample windows (128 and 256 ms). Equivalent noise bandwidths
   are 11.72 and 5.86 Hz. The 2,048-point FFT reports 0.977 Hz bins. Pad with
   silence so windows centered at the key edges include the transitions.
   For each section, group windows by center time, retaining neighboring
   waveform samples at boundaries. No simulated receive noise or frequency
   offset enters a transmitter-spectrum measurement.
4. OBW99 uses the interpolated 0.5% and 99.5% cumulative-energy edges.
   Peak-referenced width uses the two outermost bins at or above peak PSD
   times 10^(−26/10), including disconnected sidelobes. For the
   **mean-referenced engineering estimate**, start from that interval, compute
   arithmetic mean PSD across its bins, reapply the −26 dB threshold to the
   entire spectrum and expand to the outermost hits. Iterate until the edges
   stabilize. Report the full enclosing bin edges. Separately check the
   strongest exterior bin against the mean inside a fixed centered 500 Hz
   band. The fixed-band check catches offsets and brief wide components that
   a single averaged width can hide.

This measures the digital complex envelope of a single centered bulk burst
within the simulated ±1 kHz span. It assumes linear SSB translation.
Unimplemented short-control and ID waveforms, keyed hardware transients,
DAC images, oscillator excursions, radio filtering and PA regrowth can
change the actual emission. Multiple lanes from one transmitter require a
composite measurement. Section 97.3(a)(8) defines bandwidth in terms of mean
power; it does not specify the FFT settings or this bin-averaging algorithm.
Treat the numbers as an engineering screen. [Regulatory memo](../REGULATORY.md)

## Reproduce

From the repository root, using Python 3.12.14 with the research pins:

```sh
python -m pip install -r quill/research/ldpc/requirements.txt
cd quill/research/bandwidth
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1
python -m unittest -v test_measure
python measure.py --seed 7201 --random 24
```

The random stream for each protected burst is [7201, frame index]. The tests
check a known flat band, a disconnected lobe, tone scaling and integrated
power. Each CSV row identifies the window and burst section so a whole-burst
maximum can be reproduced by selecting `segment=full` and grouping by rate.
