# Audio

Part of the [[Home|SCRIBE 1.0 draft]]. [[Animation]] [[3D]] [[Opcodes]] [[Samples-Gallery]]

## 10. Audio (u chunk, ancillary)

A `u` chunk is a short clip that the **receiver synthesizes**. No audio samples are sent: it
carries note events (MIDI-like), CW text, and tone/chirp primitives. A document may have
several `u` chunks; they mix together.

### 10.1 Opcodes

| hex | op | args | meaning |
|---|---|---|---|
| 90 | TEMPO | u bpm | default 120 |
| 91 | TPQ | u | ticks per quarter note, default 4 (one tick = a 16th note) |
| 92 | PROGRAM | b ch, u prog | General MIDI program 0-127 for channel 0-15. **Channel 9 = GM percussion** (note number = GM drum key) |
| 93 | NOTES | b ch, u n, n × (u dt, b note′, [b vel], u dur) | a note block. `note′` bit 7 set means a velocity byte follows; otherwise the previous velocity in this block is reused (initial value 100). dt and dur are in ticks |
| 94 | CW | u dt, u wpm, u Hz, b vol, str | Morse text, keyed by the receiver |
| 95 | TONE | u dt, u Hz, u dur, b vol, b wave | wave 0 sine, 1 square, 2 triangle, 3 saw, 4 noise |
| 96 | CHIRP | u dt, u f0, u f1, u dur, b vol | linear frequency sweep |
| 97 | WAIT | u dt | advances the cursor |
| 98 | START | u t | the clip starts at timeline time t (10 ms ticks) |
| 99 | START_KEY | u obj, b prop, u k | the clip starts at the time of key #k of animation track (obj, prop) |
| 9A | VOLUME | b | clip master volume, 0-255 (default 255) |
| 9B | PATDEF | u id, b ch, NOTES-list | defines a note pattern (not played) |
| 9C | PLAY | u dt, u id, u count, u period | plays pattern `id` `count` times, every `period` ticks, from the cursor + dt (dt moves the cursor; the pattern does not) |

Pattern loops cut the Jingle Bells clip from 309 to 202 bytes (−35%); the notes are identical (tested).

### 10.2 Timing (normative)
* TEMPO and TPQ are constant for the whole clip: `tick = 60 / (bpm × tpq)` seconds. If the
  tempo changes, send another `u` chunk with its own START.
* The clip has one **cursor** in ticks, starting at 0. CW, TONE, CHIRP and WAIT add `dt` to the
  cursor first; the event then starts at the cursor. CW/TONE/CHIRP do *not* advance the
  cursor by their own length.
* A NOTES block starts at the current cursor. Within the block each note starts `dt` after
  the previous note's start (so chords use dt = 0). The block **does not move the cursor**,
  so consecutive blocks play in parallel, like MIDI tracks.
* Clip time 0 is placed on the animation timeline by START or START_KEY (default 0). This
  ties music to picture events: "start the jingle when the tree starts to rock".
* CW: PARIS timing, one unit = 1.2 / wpm s; dah = 3 units, letter gap 3, word gap 7. Edges are
  shaped with a 5 ms raised cosine (no key clicks). Characters not in ITU Morse are skipped.

### 10.3 Synthesis
The format fixes *what* plays (pitch, time, GM instrument family, level), not the exact
timbre, just as MIDI does. Receivers may use any GM-compatible synth (a SoundFont, or the
small additive synth in `scribe/audio.py`). Pitch: `440 × 2^((note-69)/12)` Hz. Loudness: velocity/127
(the reference synth uses (v/127)^1.5).

### 10.4 Standard MIDI files
`scribe/midi.py` converts NOTES/TEMPO/PROGRAM to SMF format 1 (one track per channel,
division = TPQ) and back, quantising to the TPQ grid. CW, TONE and CHIRP have no SMF
equivalent and are dropped on export.

### Examples (looping GIFs)

Rendered frame by frame by the SCRIBE renderer from the `.sbrd` files in the [[Samples-Gallery]].

|  |  |
|---|---|
| ![song_sync](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/song_sync/song_sync.gif)<br>**song_sync**: Original phrase, picture synced to the first note (196 B) |  |

### Listen (click a picture to play the MP3)

The receiver synthesizes these from a few bytes of notes. The MP3 is what the reference synthesizer produces.

[![audio_jingle](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/audio_jingle/audio_jingle_roll.png)](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/audio_jingle/audio_jingle.mp3)

**audio_jingle**: General MIDI jingle (Jingle Bells, public domain) (393 B). [Play MP3](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/audio_jingle/audio_jingle.mp3) · [MIDI](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/audio_jingle/audio_jingle.mid)

[![audio_cw](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/audio_cw/audio_cw_roll.png)](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/audio_cw/audio_cw.mp3)

**audio_cw**: CW identification (181 B). [Play MP3](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/audio_cw/audio_cw.mp3)

[![song_sync](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/song_sync/song_sync_roll.png)](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/song_sync/song_sync.mp3)

**song_sync**: Original phrase, picture synced to the first note (196 B). [Play MP3](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/song_sync/song_sync.mp3) · [MIDI](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery/song_sync/song_sync.mid)
