# ADR 0019 (draft): Tunes and Music library, 0.2 proposal

**Status:** proposed (draft for Matthew's review). Draft PR only; nothing merged. Numbered 0019 because 0018 is the 0.2 reorganization draft.
**Spec:** §10 (audio, the `u` chunk), §22 (Part 97), §23 (versioning), §24 and Appendix B (libraries and registry).
**Relates:** ADR 0006 (receiver-side data), the 0.2 numbering plan (0x95 TUNE, 0x96 TUNEX; 0xD2 released).
**Matthew's decisions (Dec 7, 2026):**
* A card names a stock tune by a short library id, and the receiver looks it up. SCRIBE 0.2 (breaking).
* Codes: plain audio-family codes **0x95 TUNE** and **0x96 TUNEX**. **0xD2 is released.**
* **Hybrid behaviour:** a stock tune used 100% unchanged goes on the wire as a tune id (a couple of bytes). If the user edits any note, the editor silently converts that tune to plain note events. No UI note about the switch.
* **Small library to start:** about 12–16 tunes: public-domain melodies (pre-1930), CW signatures, short ham jingles, a few holiday tunes, alert and notification chimes. The remaining ids are reserved for later.
* Unknown tune: fallback notes if the sender included them, otherwise silence.
* Library number 14. Store whole tunes and use bar ranges. Original jingles are CC0. The four melodic alerts stay marked not music.
* No warning about music in the UI. The spec gets at most a neutral one-line reference to 47 CFR 97.113(a)(4).

## 1. Context

V1 already sends sound as receiver-synthesized events in the ancillary `u` chunk: NOTES, PATDEF/PLAY, CW, TONE, CHIRP, TEMPO, TPQ, PROGRAM, VOLUME. A melody sent note by note costs about 3 bytes a note. A library reference replaces those bytes with a 1-byte id for the starter library. The library is receiver-side data, like the basemap (ADR 0006).

## 2. Decision

### 2.1 Opcodes

| code | op | operands | meaning |
|---|---|---|---|
| **0x95** | TUNE | `u id` | Play library tune `id` from the current clip cursor. |
| **0x96** | TUNEX | `u len  u id  b flags  fields…` | The same, with overrides and fallbacks (2.4). `len` covers everything after the `len` byte. |

Both are plain audio-family codes (audio family 0x88–0x97), as in the 0.2 numbering plan. 0xD2 returns to the skippable growth pool. Both sit inside the `u` chunk, which a receiver without audio skips as a whole, so no capability bit is needed.

TUNEX carries its own `len`, so a later flag bit that adds a field is skipped by a receiver that does not know it: the receiver reads the fields for the bits it knows and jumps to the end of `len`.

### 2.2 Tune ids

* `u id` is ULEB128. **Id 0 is reserved** and invalid.
* Ids 1–127 are one byte, 128–16383 are two bytes, 16384 and up are three bytes (reserved for growth).
* **Starter library: ids 1–16.** Ids 17 and up are reserved for later tunes, added append-only.
* Ids are never reused (2.5).

Cost of one reference:

| form | 1-byte id | 2-byte id |
|---|---|---|
| TUNE | **2 B** | 3 B |
| TUNEX, no overrides | 4 B | 5 B |
| TUNEX with tempo + transpose, or a bar range | 6 B | 7 B |

### 2.3 Hybrid: stock tune by id, edited tune as notes

* The editor offers the library tunes. A tune placed from the library and left **unchanged** (no note added, removed, moved or re-pitched; tempo, transpose, instrument, volume and bar-range choices do not count as edits) is written as TUNE, or TUNEX when it has overrides.
* If the user edits **any note**, the editor converts that placement to plain note events at the moment of the edit and writes it as NOTES (or PATDEF/PLAY loops). The tune id is dropped.
* The switch is silent: no dialog, no status line, no explanatory text.
* The conversion is one-way in the editor. A later edit that happens to restore the stock notes does not turn it back into an id (the editor does not compare against the library).
* Receivers do not need to know about the hybrid: TUNE/TUNEX resolve to ordinary audio ops, and NOTES is already an audio op.

### 2.4 Fallbacks: an unknown or retired id never breaks a card

Chosen fallback, consistent with the 0.2 skippable-unknowns plan (an unknown item is passed over; the rest of the card is unaffected):

1. The id is known and current: play the library tune, with any overrides.
2. The id is unknown (newer than the installed library) or retired: **play the inline audio fallback carried in TUNEX (flag bit 5) if there is one; otherwise the tune is silent.**
3. In both cases the card is valid and the picture is unaffected.
4. No substitute sound: the receiver never plays a default chime for an unknown tune.

* Every library entry has a `text_fallback` (its title). TUNEX may carry an inline title (flag bit 6). Nothing is drawn on the card unless the card itself has text.
* Note on opcodes: TUNE and TUNEX are plain codes inside the `u` chunk. A receiver that predates 0.2 cannot read 0.2 streams at all (0.2 re-sorts the opcodes), so an unknown *opcode* is not a case this ADR has to handle. The unknown *id* case above is the one that matters, and it behaves like a skipped unknown: nothing fails, nothing else changes.

TUNEX flags: bit0 tempo (`u` quarter bpm), bit1 transpose (zigzag `u`), bit2 program (`u` GM 0–127), bit3 volume (`b` 0–255), bit4 bar range (`u from_bar, u to_bar`, inclusive, pickup = bar 0), bit5 inline fallback (`u n`, n bytes of audio ops), bit6 inline title (`str`), bit7 reserved (length-delimited).

### 2.5 Ids are never reused

* Tune ids are append-only.
* A retired id stays allocated and is marked `retired` in the library table; the signed library manifest carries it in a revocation list.
* `retired` is final. Only the signed manifest can retire a tune.
* A library update that drops an id, or gives an existing id a different tune or changed content, is rejected.

### 2.6 Receiver library container `STUN` (library 14)

```
magic 'STUN'  u format_version=1  u library_id=14  u library_version  u entry_count
index:  entry_count x (u id, u offset)          sorted by id, retired ids kept
groups: u n, n x str
entry:  b flags (bit0 retired, bit1 excerpt, bit2 has_pickup, bit3 music)
        u group  u tempo  b tpq  b program (0xFF none)
        bar table (explicit list, or compact uniform form)
        str title  str text_fallback
        u ops_len  ops bytes   (ordinary audio ops)
```

The tune body is ordinary audio ops, so the existing synth, MIDI export and loop compression apply. The library is never sent on the air.

### 2.7 Part 97

Each entry keeps a music flag (container flag bit 3) as library metadata. **The UI shows no warning about music.** Spec §22 carries at most a neutral one-line reference to 47 CFR 97.113(a)(4).

## 3. Starter library (100 tunes, ids 1–100; ids 1–16 unchanged)

Public-domain melodies only (pre-1930), plus CW signatures, short original ham jingles (CC0) and alert/notification chimes. The table with bytes per tune as a reference and as notes is in `proposals/tunes-0.2/README.md`.

## 4. Consequences

* A stock tune costs 2 bytes on the wire; an edited tune costs what its notes cost.
* Two receivers with different library versions may differ only for ids the older one lacks: silent, or the inline fallback.
* The library joins the signed library manifest with append-only updates.
* The 1,281 slot budgets are not affected: TUNE/TUNEX live in the `u` chunk and change no template slot encoding.

## 5. Open items

* Whether the larger seed (253 checked public-domain tunes) is added later as ids 17+, and in what order.
* The 17 other Commons bugle calls (only Taps is in the starter library).
