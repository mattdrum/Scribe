# 0007. FM audio bulletin

**Status:** accepted (experimental section). **Spec:** §33. **Code:** `app/fm/` (modem, framing,
airtime, CW ID, sessions), `app/fm-plugin/` (Android and desktop audio). Merged in PR #15 (a388427).
**Wiki:** FM-Bulletin.

**Context.** Many users have a VHF/UHF FM handheld and a phone, and nothing else. A bundled
transmit-and-receive in the app, in the style of Rattlegram, lets SCRIBE messages cross a repeater
or simplex link with no extra hardware or digital-mode software.

**Decision.**

- **Physical layer: Rattlegram, unchanged.** Ahmet Inan's OFDM modem (0BSD-style licence, `app/fm/NOTICE`)
  at 8 kHz, 1500 Hz centre, 180 ms symbols (1440 samples). Our own clean-room modem was measured and
  lost to it, so we reuse the waveform. Acoustic coupling (phone speaker and microphone) is the primary
  path; a cable (Digirig) works the same way.
- **Frames.** One Rattlegram burst per frame: sync, preamble (base callsign, at most 9 characters,
  and the mode), 4 payload symbols, closing silence = **7 symbols, 1.26 s**. A 2-symbol (0.36 s)
  noise lead-in opens VOX before the first frame only (0 to 16 symbols, operator setting).
- **Modes and data rate.** Payload per frame, of which 5 bytes are the bulletin header:

  | mode | payload | body | net rate (body / 1.26 s) |
  |---:|---:|---:|---:|
  | 16 (default, most robust) | 85 B | 80 B | 63 B/s, about 508 bit/s |
  | 15 | 128 B | 123 B | 98 B/s, about 781 bit/s |
  | 14 | 170 B | 165 B | 131 B/s, about 1 048 bit/s |

  Airtime = `0.18 s x (lead symbols + 7 x (data frames + parity frames))`, data frames =
  ceil(application bytes / body). Measured: a station card (541 B on the air) is 7 frames, 9.18 s in
  mode 16; a QSL by reference (296 B file) is 4 frames, 5.40 s; one parity frame adds 1.26 s.
- **Bulletin header** (5 bytes): `msg_id`, `index`, `count` (1-64 data frames), `0xA0 | parity`
  (0-15 parity frames; the `0xA` nibble tells it apart from Rattlegram text), `last_len` (copied onto
  every frame). Binary frames pass an explicit length to the encoder instead of the upstream scan to the
  first `0x00`.
- **Erasure coding, not ARQ.** Optional Reed-Solomon parity frames over GF(256), polynomial `0x11d`,
  one byte column across the frames (`reed-solomon-erasure` 6.0.0): any `count` of the frames rebuild
  the document. FETCH/HAVE repair is not used in version 1.
- **Application bytes.** `u8 suffix_len`, the callsign suffix (for example `/P`), then the SCRIBE stream
  form (file magic stripped).
- **Rattlegram interop.** A frame without the bulletin header that is UTF-8 up to the first `0x00` is
  Rattlegram text, shown as text; the app also sends plain Rattlegram text.
- **Identification and Part 97.** Every preamble carries the callsign; MCW (800 Hz, 20 wpm or slower)
  sends the full callsign every 10 minutes of a session and when the session ends. A one-way
  transmission is a *bulletin* (§97.113(b)); the code is published (§97.309).

**Consequences.** The modem carries ordinary SCRIBE streams, so it does not change the format. §33 is
experimental under the alpha compatibility freeze (ADR 0010). Measured on simulated FM and acoustic
channels only; real-radio tuning (deviation, VOX hang, phone distance) is still to be done on the air.
