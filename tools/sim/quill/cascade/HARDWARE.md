# Passive drift measurement and native timing

## Receive-only setup checklist

- [ ] Disable VOX and confirm the transceiver is in RX mode.
- [ ] No CAT or USB cable connects to the transceiver.
- [ ] No PTT or ACC line connects to the transceiver.
- [ ] Use receive audio only, from a receive-audio output to the recorder’s audio input. The separate RX888 can use its own receive-only host interface.
- [ ] Disconnect transmit hardware, keying interfaces and transmit audio paths before recording.

## Cold-start experiment

1. Choose WWV on 5, 10 or 15 MHz according to reception, or a traceable carrier with known uncertainty. Start with the rig at room temperature after a documented power-off period. Record model, TCXO option, temperature, carrier, filter, sample rate, dial, reference clock and UTC zero. Leave transmit hardware disconnected. [NIST WWV broadcasts](https://www.nist.gov/pml/time-and-frequency-division/time-distribution/radio-station-wwv) · [HamSCI receive instructions](https://hamsci.org/doppler-instructions)
2. For 10 MHz, use USB at 9.999000 MHz for a nominal **+1,000 Hz** beat. Fix RIT, tuning and gain. Start recording before powering up and align sample zero to power-on when exporting. Record 31 minutes or longer. A 61-minute capture covers the IC-718 specified interval. Keep the dial fixed.
3. For the RX888, select the same carrier in its receive software. Export downconverted **I then Q** stereo PCM16 WAV at 12 or 48 ksample/s with the carrier at +1,000 Hz, or export demodulated USB audio as mono PCM16. Downconvert full-band ADC recordings first. Confirm IQ orientation on a known signal. Document recording gaps, sample-clock calibration and DDC settings.
4. Split the same received signal between the cold rig and a warmed, frequency-referenced receiver. A warmed RX888 can serve as the reference when its oscillator and sampling clock have been characterized or externally referenced. Record simultaneously. Align the WAV files on a common UTC marker or tick. Measure each rig separately against the reference. A single WWV trace contains rig, path and sample-clock error together. Label that trace an *effective received offset* and avoid adding the path twice in replay. A receive LO is a proxy for a TX oscillator only if they share a documented reference.
5. For a local Linux audio interface, find the input with `arecord -l` and set `CAPTURE_DEVICE` to its ALSA name. For an RX888 use the DDC export above. Use positive-frequency complex IQ or USB. LSB reverses the error sign.

```sh
arecord -D "$CAPTURE_DEVICE" -t wav -f S16_LE -c 1 -r 12000 -d 3660 cold-rig.wav
s=tools/sim/quill/cascade
python "$s/measure.py" cold-rig.wav --reference warm-rx888.wav --min-seconds 1800 > station-a.csv
python "$s/measure.py" second-rig.wav --reference simultaneous-ref-b.wav --min-seconds 1800 > station-b.csv
python "$s/measure.py" rx888-ddc.wav --nominal-hz 1000 --min-seconds 1800 > effective-offset.csv
OPENBLAS_NUM_THREADS=1 python "$s/rig_trials.py" --tx-curve station-a.csv --rx-curve station-b.csv \
    --start-s 65 --draws 256 > measured-trials.csv
```

The logger estimates frequency in one-second Hann-windowed blocks by three-bin log-power interpolation. It writes recording seconds at the window midpoint, LO error in Hz, validity, both observed beat errors and peak-to-floor dB. A high LO lowers the USB beat. Subtracting simultaneous beat errors yields rig LO minus reference LO. Clipping, a peak at the band edge, less than 15 dB above the search-band median, or a rival within 6 dB more than 4 Hz away marks a window invalid. Inspect fades, nearby signals and clock steps before inferring slopes. Use `--search-hz` to widen the default ±240 Hz only after identifying the carrier. Replay interpolates covered valid segments, refuses gaps and uses TX LO minus RX LO with station roles reversed for ACK. Supply both traces at the comparison frequency in Hz. A time series of effective path-plus-rig error should be paired with a zero-reference curve, and used only for that measured path.

## Replay an entire object

After exporting independent TX-reference and RX-reference estimates with the logger, use the following command. Each simulated endpoint reads only its own received IQ. Select a starting age that leaves coverage for the transfer and all resends. A fully exhausted 2 KiB trial can take over 32 minutes, so a 61-minute recording is preferable. The reader rejects dropouts and out-of-range times. The measured mode adds independent AWGN and uses the supplied frequency histories directly. Match both traces to the same RF frequency. Effective WWV path-plus-rig traces must not be counted twice.

```sh
OPENBLAS_NUM_THREADS=1 python tools/sim/quill/cascade/persistent.py measured --compare-peer \
  --tx-curve station-a.csv --rx-curve station-b.csv --start-s 65 --draws 256 > measured-objects.csv
```

## Timing on personal hardware

Use the same commit and fixtures on both devices. Record model, OS, temperature, governor, battery state, compiler target and software version. Run each process three times after cooling. Report medians per group and peak RSS per policy. The benchmark uses files only.

Use the checkout at the reviewed PR head on each machine. The following commands assume a fresh working directory. Both machines run the same Python reference and use the existing simulated IQ generator.

On 64-bit Raspberry Pi OS:

```sh
sudo apt-get update
sudo apt-get install -y git time python3-numpy python3-scipy python3-numba
git clone --branch side-r1/hf250-peer-tracking --single-branch https://github.com/mattdrum/Scribe.git Scribe-F
cd Scribe-F
sh tools/sim/quill/cascade/time-device.sh physical-pi
```

On a 64-bit ARM Android phone, run in Termux. The second command installs an ARM64 Debian userland. CPU execution is native to the phone. PRoot adds system-call overhead, so identify the result as Android/PRoot. The reference Python stack needs no Android app build.

```sh
pkg install -y proot-distro
proot-distro install debian
proot-distro login debian -- bash -lc '
  set -eu
  apt-get update
  apt-get install -y git time python3-numpy python3-scipy python3-numba
  git clone --branch side-r1/hf250-peer-tracking --single-branch https://github.com/mattdrum/Scribe.git Scribe-F
  cd Scribe-F
  sh tools/sim/quill/cascade/time-device.sh physical-android-proot
'
```

The runner prints the exact Git SHA, architecture, kernel and dependency versions into the output directory. Its default directory is `$HOME/hf250-bench/PLATFORM`. If comparing a later branch head to this report, check out the report’s tested commit before starting. Debian package versions can differ from the pinned Linux CI environment. Keep the recorded versions with the results. Per-burst CSVs contain total CPU and wall milliseconds, attempt count, correctness and process peak KiB. The separate GNU time logs include process startup and JIT. Each policy runs in a fresh process three times. The eight measured draws per group follow clean and stressed warm-up captures.

The device runner also writes Package G first-contact and predicted DATA/ACK timings, plus full 26-second nine-lane idle scans with and without a scheduled receive grant. Each policy runs in a fresh process. The first iteration warms the code before recording CPU, wall time and process peak RSS.
