# Tunes and Music library: 0.2 proposal (ADR 0019 draft)

Prototype and data for [ADR 0019](../../docs/adr/0019-tunes-and-music-library.md). Draft only.

## Starter library (library 14, version 1)

`library/tunes-starter-v1.stlb` holds 16 tunes, ids 1-16. Ids 17 and up are reserved for later tunes (append-only, never reused). The container is 1,949 bytes (1,101 bytes with zstd-19). It is receiver-side data and is never sent on the air.

"As notes" is the size of the same tune written into the card as ordinary audio ops (NOTES, or PATDEF/PLAY loops when smaller, plus TEMPO/PROGRAM, or CW/TONE for signals), measured with the existing encoder `scribe.format.encode_ops`. "As id" is a bare `TUNE` (0x95) reference.

| id | tune | category | TUNE bytes | as id | as notes |
|---|---|---|---|---|---|
| 1 | Silent Night (Stille Nacht) | Holiday | `9501` | 2 B | 117 B |
| 2 | Jingle Bells (chorus) | Holiday | `9502` | 2 B | 87 B |
| 3 | O Come, All Ye Faithful (Adeste Fideles) | Holiday | `9503` | 2 B | 170 B |
| 4 | Amazing Grace (New Britain) | Melody (public domain) | `9504` | 2 B | 104 B |
| 5 | Auld Lang Syne | Melody (public domain) | `9505` | 2 B | 140 B |
| 6 | Ode to Joy (Beethoven, Symphony No. 9) | Melody (public domain) | `9506` | 2 B | 149 B |
| 7 | Taps | Bugle call | `9507` | 2 B | 80 B |
| 8 | Happy Birthday to You | Melody (public domain) | `9508` | 2 B | 78 B |
| 9 | CQ Fanfare | Ham jingle | `9509` | 2 B | 24 B |
| 10 | 73 Best Regards | Ham jingle | `950a` | 2 B | 29 B |
| 11 | QSL Confirmed | Ham jingle | `950b` | 2 B | 24 B |
| 12 | Morse CQ (CW) | CW signature | `950c` | 2 B | 15 B |
| 13 | Morse 73 (CW) | CW signature | `950d` | 2 B | 8 B |
| 14 | Two-Tone Alert | Alert / notification chime | `950e` | 2 B | 14 B |
| 15 | Message Received Beep | Alert / notification chime | `950f` | 2 B | 14 B |
| 16 | Rising Chime | Alert / notification chime | `9510` | 2 B | 20 B |

Licences: the melodies are public domain (published before 1930, or traditional), transcribed from public-domain Mutopia editions, Wikimedia Commons (Taps) or by hand. The jingles, CW signatures and chimes are original to the project and dedicated to the public domain (CC0). Per-entry source and licence are in `library/tunes-starter-catalog.json`.

## Files

| file | what it is |
|---|---|
| `library/tunes-starter-v1.stlb` | binary library container `STUN` |
| `library/tunes-starter-catalog.json` | the same 16 entries with source and licence |
| `scripts/build_starter.py` | builds the starter library from the checked 253-tune seed |
| `scripts/libfile.py` | container reader/writer |
| `scripts/tune_ref.py` | reference TUNE/TUNEX encoder and decoder |
| `scripts/tune_resolve.py` | resolves a reference against the library into ordinary audio ops |

## Editor convert-on-edit prototype

`scripts/editor_hybrid.py` models the editor rule:

* A tune placed from the library and left unchanged is written as `95 <id>` (2 bytes for ids 1-16).
* Tempo, transpose, instrument, volume and bar-range choices are not note edits: the placement stays an id and is written as TUNEX.
* Any note edit (pitch, length, move, delete, insert) converts the placement to plain audio ops at that moment. The card then carries those ops instead of the id. Overrides already chosen are baked into the plain ops. Nothing is shown to the user.
* The conversion is one-way.

`scripts/test_editor_hybrid.py` checks these cases (5 tests).

## Test vectors

`vectors/tune-vectors.json` (17 vectors, built by `scripts/make_vectors.py`, checked by `scripts/check_vectors.py`):

* plays from the library: bare TUNE, CW signature, alert chime, TUNEX tempo/transpose, bar range, pickup bar 0, instrument/volume
* unknown id: with inline fallback (plays it), with a title only (silent), bare (silent)
* retired id: bare (silent), with inline fallback (plays it)
* TUNEX with reserved flag bit 7 and unknown bytes: skipped by `len`, the next op is read
* id 0 rejected (TUNE and TUNEX)
* library update that reuses an id rejected; appending a new id accepted
* editor hybrid: stock tune written as an id, after one note edit written as plain ops
