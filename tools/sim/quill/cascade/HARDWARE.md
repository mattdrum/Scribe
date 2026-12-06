# Passive drift measurement and native timing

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

## Timing on personal hardware

Use the same commit and fixtures on both devices. Record model, OS, temperature, governor, battery state, compiler target and software version. Run each process three times after cooling. Report medians per group and peak RSS per policy. The benchmark uses files only.

For the Python reference on 64-bit Raspberry Pi OS use Python 3.12 with NumPy 2.5.5, SciPy 1.18.1 and Numba 0.68.1. From the checkout root:

```sh
b=tools/sim/quill/hardening/benchmark.py
mkdir -p "$HOME/hf250-bench"
export OPENBLAS_NUM_THREADS=1
python "$b" prepare "$HOME/hf250-bench/iq"
for policy in stock marker dd cascade; do
    /usr/bin/time -v -o "$HOME/hf250-bench/pi-$policy.rss" \
        python "$b" run "$HOME/hf250-bench/iq" --platform physical-pi --policy "$policy" \
        > "$HOME/hf250-bench/pi-$policy.csv"
done
```

For comparable Package F results, prepare the benchmark once on a host with the Python scientific dependencies above. The file contains 38 local test records, including six warm-up records. The CSV index supplies the expected bytes and identifies 32 timed records.

```sh
export OPENBLAS_NUM_THREADS=1
python tools/sim/quill/cascade/cost.py prepare /tmp/hf250-f --platform fixture-builder
```

On a Pi with a 64-bit userspace and Rust installed, copy the fixture directory to `/tmp/hf250-f` and run from the same checkout:

```sh
cargo build --locked --release --manifest-path quill/hf250-rx/Cargo.toml
rx=quill/hf250-rx/target/release/hf250-replay
for p in stock marker dd cascade; do
    /usr/bin/time -v -o "/tmp/hf250-f/pi-$p.rss" "$rx" /tmp/hf250-f/timing.bin "$p" --timing > "/tmp/hf250-f/pi-$p.csv"
done
```

For a recent ARM64 Android phone with USB debugging, install the Android NDK on a Linux x86_64 build host. Set `ANDROID_NDK_HOME` to that installed NDK, connect the handset with ADB and select it with `ANDROID_SERIAL` if several are present. ADB copies an **offline file benchmark** to the phone. This does not use audio, USB radio or antenna hardware.

```sh
rustup target add aarch64-linux-android
export CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android24-clang"
cargo build --locked --release --target aarch64-linux-android --manifest-path quill/hf250-rx/Cargo.toml
adb shell getprop ro.product.cpu.abi
adb shell mkdir -p /data/local/tmp/hf250-f
adb push quill/hf250-rx/target/aarch64-linux-android/release/hf250-replay /data/local/tmp/hf250-f/rx
adb push /tmp/hf250-f/timing.bin /data/local/tmp/hf250-f/timing.bin
adb shell chmod 755 /data/local/tmp/hf250-f/rx
for p in stock marker dd cascade; do
    adb shell /data/local/tmp/hf250-f/rx /data/local/tmp/hf250-f/timing.bin "$p" --timing > "/tmp/hf250-f/phone-$p.csv"
done
```

The native output columns are stage, total attempts, input onset, wall microseconds, accepted frame hex, thread CPU nanoseconds and peak process KiB. CPU and peak memory read Linux procfs on the device. A blank field means that the kernel withheld the counter. Join by row order to `timing-index.csv`, omit draw −1 and 0, and compare decoded hex with the index. For the Python implementation use `cost.py python /tmp/hf250-f --platform physical-pi --policy cascade` and repeat for the other policies. Each new command starts a fresh process.
