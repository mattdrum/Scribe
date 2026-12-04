# References and Threads

Part of the [[Home|SCRIBE 1.0 draft]]. [[Transport]] [[File-Format]] [[Mismatch-Policy]] [[Samples-Gallery]]

## 28. References, threads and store-and-forward

A message can point at an earlier message: reply to it, quote it, mark it up, correct it, acknowledge it or forward it. Nothing in this section changes the core grammar. The pointer is one ancillary chunk, `p`, which every v1 decoder skips, and the identity of a message is a truncated hash that costs nothing to carry. The cost of a reply that names its parent is **9 bytes**.

The reference code is `scribe/refs.py` (IDs, REF codec, store, patching), `scribe/threadview.py` (rendering), `scribe/transport/wire.py` (FETCH, HAVE, RELAY), `scribe/transport/storefwd.py` (cache) and `scribe/transport/sfsim.py` (simulator). Vectors: `id_kat`, `ref_*`, `caps_*` in `spec/vectors/VECTORS.md`. Where this prose and the code disagree about a number, the code wins and the prose is corrected.

### 28.1 Overhead at a glance

| item | bytes on air |
|---|---:|
| REF chunk, one reply, 4-byte parent ID, no origin (`70 05` + 5 + CRC) | **9** |
| the same with a 16-bit origin hash | 12 |
| the same with a callsign origin (`K4XYZ`) | 15 |
| 6-byte instead of 4-byte ID | +2 |
| a selector (field range 3, 1) | +4 |
| an acknowledgement and nothing else (3-byte header + REF chunk) | **12** |
| a second entry that inherits the origin | +5 |
| capability bit 16384 | 0 (not set by default, §3.1.1) |
| the message's own ID | 0 (computed, never sent) |
| RELAY envelope per packet (store-and-forward only) | +2 |
| FETCH for one message, with sender tag / for two | 7 / 11 |
| HAVE, 48-byte Bloom summary, with sender tag | 52 |

Measured examples (`samples/refs/bytes.json`): a field team's annotation of a 278-byte SAR map is **141 bytes** against 385 for re-sending the map with the additions (63% less, 2.7 times smaller); a typo correction is **27 bytes** against 59 for re-sending the whole report (54% less).

### 28.2 Message ID

The **ID** of a message is the first *n* bytes of a SHA-256 over its canonical bytes:

```
id(n)      = SHA-256( "SCRIBE-ID1" || canonical )[0 : n]            n in {4, 5, 6, 8}
canonical  = version(1 byte)
             || libset [ liblist ]          exactly the header bytes after `caps`
             || for each chunk, in stream order:  typ  u len  payload
```

* `typ` is the chunk type byte **including the compression flag** (bit 7). `u len` and `payload` are exactly as they were framed. The payload is **not decompressed**, so no dictionary is needed to compute an ID, and the same drawing compressed two ways is two different messages.
* Left out: the file magic (so a file and its stream form share an ID), the `caps` field (a gateway may rewrite it, §3.1.1), and the 2-byte chunk CRCs (they depend only on the bytes above). A message that arrives with a chunk missing or a CRC failure has **no** ID (a receiver can still show what it has, but cannot be referenced by or answer a FETCH for it until it holds the whole message).
* The REF chunk is a chunk like any other, so it is hashed: a child's ID depends on its parent's ID, and two replies to different parents never collide.
* A message has no mutable fields. Time-to-live and hop count live in the RELAY envelope (§28.9), outside the stream.
* Lengths: 4 bytes costs nothing and suffices in a small scope. The probability that two of *N* messages in one scope share a 4-byte ID is about *N*²/2³³: 1 in 8,000 at N = 1,000, 1 in 80 at N = 10,000. At 6 bytes the figure is *N*²/2⁹⁷ (about 1 in 5.6 million at N = 10,000), at 8 bytes 1 in 3·10¹¹. A sender picks the length per reference. A receiver resolves a reference by **prefix**: if the reference matches two or more different messages it is *ambiguous* and counts as not found.
* **Scope.** The key of a message is (originator, ID). The originator is the `META AUTHOR` record if the message has one, otherwise the sender the transport reports. A reference may carry an originator (a callsign, or its 16-bit hash, CRC-16/CCITT-FALSE of the upper-case callsign), which narrows the match and makes a 4-byte ID safe on a busy channel: a collision now has to occur inside one station's messages. An ID is **not** a signature and not a proof of origin.
* Known answer (`id_kat`): the stream `0100014803201802b5cb440a00100111003402040a0817e4` (a 32 by 24 white canvas and a black rectangle) has canonical bytes `01014803201802440a00100111003402040a08` and ID(8) = `1e47b3b2b95ee1be`, ID(4) = `1e47b3b2`.

### 28.3 REF chunk (`p`)

Chunk type `p` (0x70), lower case: **ancillary**. The payload is a list of entries until the end of the chunk. An encoder SHOULD put it right after `H` (or first), so a receiver that has to shed chunks sees it early. A message may carry any number of entries, in one chunk or several; entries are processed in order. A truncated last entry is dropped. A message whose only chunk besides the header is `p` is valid (an acknowledgement).

```
entry  = b0  [u ext]  id[n]  [origin]  [selector]

b0     = rel(3 bits) << 5 | idlen(2 bits) << 3 | O << 2 | T << 1 | I
         rel      0 reply  1 quote  2 annotate  3 supersede  4 ack  5 forward  6 root  7 ext
                  (rel 7: `u e` follows, relation = 7 + e)
         idlen    0 -> 4 bytes, 1 -> 5, 2 -> 6, 3 -> 8
         O        an origin follows the id
         T        a selector follows (after the origin)
         I        with O = 0: the origin is the previous entry's origin ("same origin")

origin   = u olen  bytes        olen = 2: 16-bit origin hash (big-endian)
                                olen >= 3: ASCII callsign, upper case, no padding
selector = u slen  b kind  body
```

Selectors say *which part* of the parent the child talks about:

| kind | name | body | addresses |
|---:|---|---|---|
| 0 | `ops` | `u first, u count` | operators, counted across all `D` chunks in stream order, from 0 |
| 1 | `records` | `u first, u count` | records in `r` chunks, in order, from 0 |
| 2 | `bbox` | `b e, s lat0, s lon0, u dlat, u dlon` | geographic box: unit 10^-(4+e) degree (e = 0: about 11 m), (lat0, lon0) the south-west corner, dlat and dlon the extents |
| 3 | `time` | `u start_ms, u dur_ms` | span of the parent's timeline (animation or audio) |
| 4 | `cell` | `u table, u row, u col` | a table cell: the *table*th TABLE operator, row, column, from 0 |
| 5 | `rect` | `s x, s y, u w, u h` | rectangle in the parent's canvas grid units |
| 6 | `fields` | `u first, u count` | values of the first `F` chunk |

A selector with an unknown kind, or a relation number a receiver does not know, is **kept and shown** ("reply", "rel9"), never an error. A receiver that does not understand a selector treats the entry as if it had none.

Byte layout of the smallest message: `70` (type `p`) `05` (length) `00` (reply, 4-byte id, no origin, no selector) `i0 i1 i2 i3` `c0 c1` (CRC-16). With the 3-byte header (version 1, `caps` 0, libset 1) that is 12 bytes: the acknowledgement.

### 28.4 Relations

| rel | name | meaning | rendering |
|---:|---|---|---|
| 0 | reply | a message that answers the parent | own content under a header line "reply  re: CALL #id" and the parent's title, if it has one |
| 1 | quote | the same, and the selected part of the parent is quoted | as reply, with the quoted part (or the parent's first text) under the header |
| 2 | annotate | the child's drawing is an **overlay** on the parent's | §28.5 |
| 3 | supersede | the child replaces the parent (or the selected part of it) | §28.6 |
| 4 | ack | "received" | a small card "ack: re: CALL #id"; **no other content is needed** |
| 5 | forward | the child carries a copy of the parent's content (the parent is not required), so a node can pass it on or move it to another channel | as reply; the carried copy is rendered |
| 6 | root | names the thread's first message | not drawn; lets a receiver group the thread |
| 7+ | ext | registered in the registry | unknown: shown as `relN` |

### 28.5 Overlay (annotate)

When the parent is present, the receiver draws **the parent's chunks, then a translucent white wash over them (alpha 120 of 255), then the child's `D` chunks**, on the parent's canvas. The wash makes the child's marks stand out; the child's drawing uses its own colours. Rules:

1. The child's first `D` chunk starts from the **parent's final map frame**: the `map` and `mapopt` state (MAPVIEW, projection, scale) with which the parent's last `D` chunk ended is inherited, so the child can draw a circle with `lat/lon` coordinates or a new waypoint without resending the view. (Every other drawing-state field still resets at the start of a `D` chunk, §3.) Inheritance happens at render time; there is no new opcode.
2. The child's `H` chunk contributes only its palette operators. The canvas size and background are the parent's. A child that has no `H` at all is valid.
3. A header line "re: CALL #id   annotation by CALL2" is drawn at the top in a distinct colour (teal), and with the selector, if any, in brackets.
4. Several annotations of one parent are drawn in the order of arrival; an annotation of an annotation is drawn over the annotated overlay.

### 28.6 Corrections (supersede)

* **With a selector** the child is a patch. `ops`: the parent's operators in that range are replaced by the operators of the child's `D` chunks. `records`: the same for `r` records. `fields`: the values of the child's first `F` chunk replace that range of the parent's first `F` chunk (so a typo in one field costs an `F` chunk with one value). Any other selector kind is not usable for a correction: the child is shown as a reply with that note. A range beyond the end of the parent is not applied, and a note says so.
* **Without a selector** the child replaces the whole parent.
* The corrected message is rendered as the **head** of the chain: its banner reads "correction of CALL #id" in green. The *original*, if the user opens it, is stamped **SUPERSEDED by #id** in red.
* **Who may correct.** A correction is honoured only if its originator equals the parent's originator, or the child carries a SIG whose signature the receiver has verified (the reference code only checks that a SIG is present; a deployment SHOULD verify it). Otherwise the child is shown as a reply with the note "correction not from the original sender". The originator comes from `META AUTHOR` or, if there is none, from the transport.
* **Chains and forks.** A correction may itself be corrected; the receiver follows valid supersede links to the newest version. If two valid corrections name one parent, that is a **conflict**: the receiver picks the one with the greater digest (so every receiver picks the same one), shows it, and flags "[conflicting corrections]".

### 28.7 Missing parents (orphans)

If the parent is not held (or the reference is ambiguous), the receiver:

1. renders the message **on its own**, as if it had no REF chunk, so it is never worse than a plain message; an overlay is drawn on a blank white canvas of the child's size, with any map-frame operators listed as text because there is no frame to place them on;
2. shows an amber banner **"ORIGINAL NOT RECEIVED: showing this message on its own"** under the header "re: CALL #id (relation)", and for a bbox selector, a line with the box in degrees;
3. MAY send a **FETCH** (§28.9) for the parent, subject to the back-off rules there, and re-render when the parent arrives.

A correction whose original is missing is shown as "correction of CALL #id (original not received)" with its own content. An ack whose original is missing says so on its card.

### 28.8 Relation between PARTS and SCRIBE IDs

A PARTS message ID (`msgid`, 16 bits, transport.md §2) names **one transmission**: it is chosen by the sender of that transmission and means something only with the sender tag. The SCRIBE ID names **the content**. After a PARTS message is reassembled, the receiver hashes the result (§28.2) and keeps a table (sender, `msgid`) → SCRIBE ID until the PARTS key expires, so that repair packets that arrive late are matched and do not restart the message. A node that relays a message sends it again with a **fresh** `msgid`; the SCRIBE ID does not change, which is what lets the next node discard a duplicate that arrives with a different `msgid` from a different neighbour. A SINGLE packet has no `msgid`; its SCRIBE ID is computed from the packet body. The IDs of parts and messages are never mixed: `FETCH` and `HAVE` carry SCRIBE IDs only.

### 28.9 Store-and-forward

All of this is optional and ignored by a node that does not implement it. It uses three PARTS additions (transport.md §8): the RELAY envelope (kind 2), FETCH (control subtype 2) and HAVE (control subtype 3). Receivers built before them ignore the packets (§28.10).

**Dedupe.** A node keeps a *seen set* of 4-byte IDs, which outlives the payload: 1,024 IDs take 4 KiB. A message whose ID is in the set is dropped after its first copy, is not forwarded again, and never costs a re-render. A message that was seen but evicted and arrives again is stored again (that is how a FETCH reply gets cached) but is not re-announced.

**TTL and hop count.** In the RELAY envelope, `hop = ttl << 4 | hops` (4 bits each). The originator sends `ttl` = the allowed number of hops (default 6) and `hops` = 0. A relay forwards a message only if `hops < ttl`, and adds 1 to `hops`. The envelope is **not** part of the ID: it adds 2 bytes to each packet and nothing to the message. A node on a link that already carries hop information (Meshtastic `hop_limit`) uses that and omits RELAY.

**Orphan hold.** A message whose parent is missing is kept (default one hour) and displayed standalone (§28.7). The node sends FETCH for the parent, with an exponential back-off: the first request as soon as the orphan is stored, then after 3, 6, 12, 24 and 48 minutes, then every 60 minutes (the schedule `3 x 2^n` minutes, capped at 60, that the simulation uses) until the hold expires. A request is cancelled when the parent arrives. On a broadcast channel, wait a random 0 to 30 s first, and cancel if you overhear a FETCH for the same ID (as for NACK, transport.md §4).

**FETCH.** `CONTROL`, subtype 2 (header byte `C8` or `C9` with a sender tag):

```
FETCH  byte0 [src] b  [u olen, origin]  id[n] x count
       b = idlen << 6 | O << 5 | (count - 1)         idlen as in §28.3, count 1..32, all ids one length
```

A node that holds a requested message answers with the message (as an ordinary SINGLE or PARTS transmission, unicast if the link has it), at most 4 per FETCH (the simulation answers 2), and SHOULD skip it if it has just heard the same message sent. One FETCH for one 4-byte ID with a sender tag is **7 bytes**; two IDs, 11.

**HAVE.** `CONTROL`, subtype 3 (header byte `CC` or `CD`): what the sender holds, so a neighbour pushes only what is missing. Two forms, chosen by the top two bits of the byte after the header:

```
list   b = 0<<6 | idlen<<4 | (n-1)      id[n] x count        n = 1..16 newest IDs
Bloom  b = 1<<6 | (k-1)<<3 | seed       m   bits[m]          k = 1..8, seed = 0..7, m = 1..255 bytes
```

Bloom positions use only the **first four bytes of the ID**, so every ID length hashes alike: `x = u32be(id[0:4]) xor (seed * 0x11111111)`, position *i* (0 to k-1) = `fmix32((x + i * 0x9E3779B9) mod 2³²) mod (8m)`, where `fmix32` is the Murmur3 finalizer (`h ^= h>>16; h *= 0x85EBCA6B; h ^= h>>13; h *= 0xC2B2AE35; h ^= h>>16`, all mod 2³²). Bit *p* is byte `p>>3`, bit `p&7`. Different seeds give different filters, so a node SHOULD vary the seed between exchanges; a false positive then does not hide a message for ever. A Bloom filter has no false negatives: everything the filter does *not* contain is really missing at the sender, and a false positive only delays a message by one exchange.

| summary | bytes on air (with sender tag) | false positives at 16 / 32 / 64 / 128 held IDs |
|---|---:|---|
| list of 16 IDs | 67 | none |
| Bloom 32 bytes | 36 | 0.14% / 2.2% / 18% / 65% |
| **Bloom 48 bytes** (default, k = 5) | **52** | 0.02% / 0.5% / 5.8% / 35% |
| Bloom 96 bytes | 100 | 0% / 0.02% / 0.5% / 5.8% |

A node sends HAVE at most every 6 minutes and **only if its cache or its neighbours changed**, or after 30 quiet minutes (the simulation's schedule). The Bloom summary covers the 64 newest IDs; use a seed that changes between exchanges (`minute mod 8` in the simulation). When 64 IDs are too many for the filter size, send the list form of the 16 newest or raise m. A node that receives a HAVE pushes the messages the sender lacks, newest first, at most 4 (the simulation pushes 2).

**Cache size and eviction.** Two stores, as in `storefwd.Cache`:

| store | size | rule |
|---|---|---|
| seen set | 4 bytes per ID, 4,096 IDs = **16 KiB** (1,024 IDs = 4 KiB on a small node) | oldest out |
| payload cache | the node's budget, **16 KiB** default | policy `thread` (default): evict superseded originals first, then the oldest message of the least recently active thread. Policy `fifo`: oldest arrival first |
| orphan holds | inside the payload cache | 1 hour, then dropped |

In the simulation (40 messages, about 16 KiB in all, per-packet loss 5% to 60%) a cache of 1 KiB per node held 10% of the messages, 4 KiB 45%, 8 KiB 89% and 16 KiB 97%, with the orphan share falling from 90% to 5%. The two policies differ by a few percent and neither wins everywhere in this workload (at 4 KiB `thread` leaves 43% orphans against 51% for `fifo`; at 8 KiB `fifo` leaves 10% against 19%), so `fifo` is acceptable on a node that cannot track threads. A node with less than 4 KiB should keep only the seen set and relay without storing.

**Gateways.** A gateway to a text link (APRS) sends FETCH and HAVE as ASCII85 like any PARTS packet. A Winlink or e-mail gateway needs none of this: it carries the file form and the receiver computes the ID (the IDs of a stream and of its file form are equal). An email subject MAY carry the 8-byte ID in hex, so a mail client can thread messages.

**Simulation** (`sfsim.py`, `samples/refs/sfsim/`): 36 moving nodes, 2.2 km radio range, 8 hours, 40 messages (sizes 90 to 1,100 bytes; 45% of them replies, annotations or corrections of a recent message, 90 to 260 bytes), TTL 6, per-packet loss 5% to 60% by distance, a budget of 1,200 bytes per node per minute, packets counted as in PARTS with the RELAY envelope, mean of 8 seeds.

| behaviour | pairs delivered | bytes on air | per delivery | duplicate copies per delivery | orphan share | median latency |
|---|---:|---:|---:|---:|---:|---:|
| flood, no ID (rebroadcast every copy) | 88.5% | 16.9 MB | 13,331 B | 190.6 | 8.4% | 9 min |
| dedupe by ID | 55.5% | 248 kB | 308 B | 2.8 | 45% | 1 min |
| dedupe + HAVE/FETCH + cache | **96.7%** | 795 kB (657 kB messages, 138 kB HAVE and FETCH) | 570 B | 2.5 | **3.5%** | 2.1 min |

Deduping by ID alone cuts the traffic by a factor of 68 but delivers fewer messages, because a message that was lost on its single pass is gone. Adding HAVE and FETCH raises delivery to 97% for 3.2 times that cost; HAVE and FETCH are 17% of the bytes.

### 28.10 Compatibility and the mismatch policy

* **Nothing in this section breaks a v1 stream or packet.** `p` is lower case, so every v1 decoder skips it. A decoder that does not know it draws the message as a plain message; the reference to the parent is lost, nothing else. The default encoder does not set capability bit 16384 (§3.1.1); the capability class of 16384 is *ignorable*, so a decoder built to §3.1.1 accepts it whether or not it knows it.
* **PARTS.** Kind 2 was reserved and *ignored*; control subtypes 2 and 3 were unassigned. A receiver built before this section ignores RELAY, FETCH and HAVE (it returns "unknown", at most a notice). A RELAY envelope that fails to parse is ignored, never forwarded.
* **Mismatch policy.** An unknown relation, selector kind or ID length is *kept and shown*, not rejected. A parent that is missing, ambiguous, or in a different library version is rendered standalone, with the notice, as in §3.1. An overlay of a parent whose map the receiver cannot draw (no MAPVIEW) lists the map items as text. Nothing here makes a message *must-understand*: a stream whose renderer does not understand the reference is still a complete picture.
* **Security.** An ID is not secret and proves nothing; a correction that matters is signed. A forwarded or fetched message is the original bytes, so a SIG on it still verifies (SIG covers the stream prefix, so do not rewrite `caps` on a signed message). A FETCH that cannot be answered costs the asker 7 bytes; nodes SHOULD rate-limit answers (at most 4 messages per FETCH, one answer per ID per 10 s). A node MUST NOT follow a reference automatically to a *remote* resource; every reference is to a message the node already holds or fetches over the same link.

## Samples

A message names an earlier one by a truncated hash of its bytes (4 to 8 bytes, never sent for the message itself) in one ancillary `p` chunk. A reply that names its parent costs **9 bytes**. Older receivers skip the chunk and draw the message on its own.

### 1. A field team marks up a SAR map

![SAR markup](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/refs/sar_markup/sar_markup.png)

K4XYZ sends the sector map (279 B). KN4ABC marks it up with a circle, a note with a leader and a new waypoint, and sends **141 bytes**: the REF chunk (15 B, with a callsign origin) and the new `D` chunk, which inherits the parent's map frame. Re-sending the whole map with the additions would be 386 B, so the annotation is **63% smaller (2.7 times)**.

| file | bytes |
|---|---:|
| `sar_markup/parent.sbrd` | 279 |
| `sar_markup/annotation.sbrd` | 141 |
| `sar_markup/resend_whole_map.sbrd` | 386 |

Also in the directory: `parent.png`, `annotation_overlay.png` (the annotation with its parent present), `annotation_orphan.png` (without it).

### 2. A three-message reply thread

![thread](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/refs/thread3/thread.png)

| message | bytes | REF chunk |
|---|---:|---|
| `msg1` (root) | 112 | none |
| `msg2` reply to msg1 | 118 | 15 B: 4-byte id, callsign origin |
| `msg3` reply to msg2 | 122 | 17 B: 4-byte id, 16-bit origin hash, plus a thread-root entry that inherits the origin |

`msg3_alone.png` is msg3 when neither parent has arrived.

### 3. A correction supersedes a typo'd net report

![correction](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/refs/correction/correction.png)

The net report (60 B on top of the cached 230 B template) says 71 check-ins; the correct count is 17. The correction is **27 bytes**: a `p` chunk of 13 B (supersede, field selector `fields[3:4]`) and an `F` chunk with one value. Re-sending the whole report would be 60 B, so the correction is 55% smaller, and the receiver shows the corrected report with the original stamped SUPERSEDED. A correction from a different callsign is not honoured: `correction_from_stranger.png` shows it as a reply with the note "correction not from the original sender".

Images: `report_as_first_received.png`, `corrected.png`, `report_superseded.png`, `correction.png`, `correction_from_stranger.png`.

### 4. Orphans: the parent never arrived

![orphans](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/refs/orphan/orphans.png)

Each message is drawn on its own with an amber "ORIGINAL NOT RECEIVED" banner. The node may ask for the parent with a FETCH: `orphan/fetch_request.hex` is a 12-byte FETCH for the SAR map with its originator, and a 7-byte one for a single 4-byte ID with a sender tag.

### 5. Store-and-forward over a lossy multi-hop mesh

![sfsim](https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/refs/sfsim/sfsim.png)

36 moving nodes, 2.2 km radio range, 8 hours, 40 messages, TTL 6, per-packet loss 5% to 60%, mean of 8 seeds (`sfsim/results.json`):

| behaviour | delivered | bytes on air | per delivery | duplicate copies per delivery | orphan share |
|---|---:|---:|---:|---:|---:|
| flood, no ID | 88.5% | 16.9 MB | 13,331 B | 190.6 | 8.4% |
| dedupe by ID | 55.5% | 248 kB | 308 B | 2.8 | 45% |
| dedupe + HAVE/FETCH + cache | **96.7%** | 795 kB | 570 B | 2.5 | **3.5%** |

The bottom-right panel is the delivery fraction against the per-node cache size: 4 KiB holds 45% of the messages, 8 KiB 89%, 16 KiB 97%.
