# Pre-alpha FM bulletin test

Open the same small SCRIBE card in the web Designer, desktop app, or arm64 Android app. The website requires HTTPS (localhost also works). Microphone audio is decoded locally. **Play** in the Designer plays the score embedded in the card. **Play bulletin** in the browser or **Send bulletin** in an installed app turns the file into modem audio.

1. First test speaker-to-microphone between two devices at moderate volume. On the receiving device choose **Listen** and grant microphone permission. In the installed app, enter a callsign first. For a known test signal, play the [2.88-second QSL recording](../../samples/fm/README.md) on the second device. On the sending device enter your callsign. Use mode 16, zero parity and 0.36 seconds of lead-in to match the browser pre-alpha defaults.
2. For the handheld test, put both radios on the same permitted analog FM simplex channel with matching bandwidth and squelch settings. Use a clear channel and identify as required for your station. Put the receiving radio speaker near the listening device’s mic. Put the sending device’s speaker near the transmitting radio mic, or use a suitable audio interface.
3. Hold the transmitting handheld’s PTT before starting the bulletin. Keep it held through the end of playback, then release. With VOX, check it opens during the lead-in and stays open. Avoid clipped audio, Bluetooth voice processing, and feedback between the two stations.
4. Check the callsign, open the received bulletin, and save it. Compare the two files with `sha256sum` or `Get-FileHash`. Swap ends and repeat. Record the models, audio path, mode, number of attempts, and whether the hashes match. If the bench test passes but RF fails, first check for a clipped first frame, excessive volume, or a muted receive mic.

## Browser modem build

Both browser frontends use the same 8 kHz Rattlegram modem and the same Rust frame builder and assembler as the native apps. The checked-in files in `app/web/radio` also ship in the offline receiver. Regenerate the WASM and bindings with Zig 0.14.1, wasm-bindgen CLI 0.2.100, and Rust with the wasm32-unknown-unknown target installed:

```
node app/fm-browser/build.mjs
```

For the C++ modem alone, use `node app/fm-browser/build.mjs --modem-only`
with Zig 0.14.1. Run `node conformance/security/check_listen_activity.mjs`
to check the shipped modem on a simulated bulletin and verify its 8 MiB
linear-memory ceiling. The limit includes the 1 MiB stack.

Browser listening starts a 30-second startup timer after the user grants
microphone access. Once the modem is ready it must return a processed audio
block at least every 15 seconds, even on a silent channel. A timeout stops
the microphone and closes the listening session. Choose **Listen** to retry.

For changes to the shared Rust bulletin framing only, rebuild the checked-in
browser transport with Rust 1.100.1 and wasm-bindgen CLI 0.2.100:
`bash tools/rebuild-bulletin-wasm.sh --write`. CI compares both generated files
against a fresh build. This does not rebuild the separate C++ modem.
