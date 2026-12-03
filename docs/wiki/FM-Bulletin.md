# FM bulletin

Part of the [[Home|SCRIBE 1.0 draft]]. [[QUILL-V]] [[Transport]] [[References-and-Threads]]

A SCRIBE document sent over a VHF or UHF FM voice channel. The phone sits against the handheld's speaker and microphone, or a cable or Digirig carries the same audio and the radio keys by VOX. This is a **bulletin** to other amateur stations. It is not a broadcast.

It is not [[QUILL-V]]. QUILL-V is a design study. This page is the waveform the viewer actually sends. The normative text is section 33 of `spec/scribe-1.0.md`.

## What goes on the air

The modem is Rattlegram (Ahmet Inan, github.com/aicodix/rattlegram, plus the `code` and `modem` headers). Its licence is the 0BSD-style grant in `app/fm/NOTICE`. The centre frequency is 1500 Hz. A symbol is 180 ms. The default mode is the robust one: 85 bytes a frame, Rattlegram mode 16. The operator can pick 128 bytes (mode 15) or 170 bytes (mode 14).

Each frame starts with a noise lead-in only on the first frame (two symbols, 0.36 s, adjustable) so VOX and the squelch open. Then sync, a preamble that carries the base callsign, four payload symbols, and the modem's own closing silence. That silence is the one gap before the next frame. A second gap is not added. Seven symbols, 1.26 s, per frame after the lead-in.

The base callsign in the preamble is at most nine characters, letters, digits and space. A suffix such as `/P` does not fit there. It is carried in the payload.

## The five bytes at the front of each payload

Rattlegram's own encoder stops its mode scan at the first zero byte. A SCRIBE document is binary, so the length is passed in and the mode follows that length. The five bytes inside the payload are:

| offset | meaning |
|---:|---|
| 0 | message id |
| 1 | frame index |
| 2 | how many data frames |
| 3 | `0xA0` plus the number of Reed–Solomon parity frames (0–15) in the low four bits |
| 4 | how many bytes of the last data frame are real |

The constant `0xA` is how a receiver tells a bulletin from ordinary Rattlegram text. Text in either direction is unchanged: one frame, no header, the same waveform as the Rattlegram app.

Parity frames are optional. They are Reed–Solomon over GF(256), polynomial `0x11d`, one byte column across the frames. Any `count` of the data-plus-parity frames rebuild the document. There is no ARQ in this version. A later one may use the FETCH and HAVE packets in [[References-and-Threads]].

After the frames are put back together the bytes are: one length byte, the suffix, then the SCRIBE document in stream form (the eight-byte file magic is not sent).

## Identification

The preamble callsign is on every frame. The station also sends MCW, an 800 Hz tone keyed at 20 words per minute or slower, every ten minutes of a session and again when the session ends. The CW identification includes the suffix.

## In the app

The editor's side panel is the transmit panel: callsign (required), mode, parity frames, the VOX lead-in, an airtime estimate, a level-test tone, a CW ID switch, and a reminder to hold the phone close. **Send bulletin** sends the open document. **Send Rattlegram text** sends a plain text message.

**Listen** opens the microphone, draws a level meter and a waterfall, and counts frames. A finished bulletin opens in the viewer. Rattlegram text is listed in the log, and so is every received bulletin. **End session** sends the CW identification and stops listening.

On Android the microphone is `AudioRecord` with the unprocessed source when the phone allows it, and voice-recognition otherwise. Playback is `AudioTrack`. A foreground service keeps listening if the screen sleeps. The desktop build uses the system sound devices, so a Digirig is selected by making it the default input and output.

## Airtime

A station card (546 bytes in the file, 541 bytes on the air once the magic is removed and a `/P` suffix is added) is 7 frames in mode 16, 9.18 s, plus the CW identification at the end of the session. A QSL sent by reference (296 bytes in the file) is 4 frames, 5.40 s. One parity frame adds 1.26 s. The same numbers are in `research/fm/results/airtime_rattlegram_framing.md`.

## Still for a real radio

The tests run the modem through a simulated FM channel, with and without a short acoustic path. They are not a substitute for a handheld, a room, and a second phone running Rattlegram. Deviation, VOX hang time, and how close the phone has to be are set on the air with the level-test tone.

## Information requests

The FM panel can request a public information bulletin from a participating gateway. See [Information requests](Information-Requests.md) for the requester and gateway controls, product catalog and wire example.
