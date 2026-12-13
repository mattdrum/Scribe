# SCRIBE 1.0 draft — Part 2: PARTS transport

**Status:** SCRIBE 1.0 draft. The keywords MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119 when capitalised. PARTS is independent of the drawing grammar: it carries any byte string. A SCRIBE message on a packet link is the **stream form** (no file magic).

The normative behaviour is the reference code in `scribe/scribe/transport/`. This part restates it. The historical prototype note is `scribe/scribe/transport/TRANSPORT_SPEC.md`.

<!-- The SCRIBE 1.0 draft of this text is spec/transport.md. -->

Status: draft 0, prototype-tested. Independent of the SCRIBE core: PARTS carries any byte string, and is
chunk-aware only for the optional progressive-render feature. A SCRIBE message on a packet link is the **stream form**
(no file magic) sent either as one packet or as parts of a larger one.

Goals: (1) one-packet messages cost 1 byte of overhead, (2) multi-packet messages survive drops without any
feedback (erasure coding), (3) where a return path exists, repair is one tiny packet and costs only as much airtime as was
lost, (4) never flood a shared mesh, (5) a half-received message still renders what arrived and says what is missing.

## 1. Links and MTU

MTU = the largest PARTS packet (our bytes) the link carries end to end. It is a parameter: `--mtu meshtastic|meshcore|aprs|ax25-256|qr-v40|<bytes>`.

| preset | MTU | derivation | source |
|---|---|---|---|
| `meshtastic` | **225** | `Data.payload` is capped at 233 B (`DATA_PAYLOAD_LEN`). The stock Android client also checks the whole encoded `Data` message (portnum 3 B for a port >= 128, payload tag+length 3 B, bitfield 2 B) against 233, so 233 - 8 = 225. A plain channel therefore carries 225 B. (AES-CCM authenticated channel: 220 B; XEdDSA signed: 166 B; use a custom MTU there.) | `meshtastic/protobufs` `mesh.proto` `Constants.DATA_PAYLOAD_LEN = 233`; firmware `mesh.pb.h` `PB_BYTES_ARRAY_T(233)`; `meshtastic/TAKPacket-SDK` `WIRE_FORMAT.md` |
| `meshcore` | **165** | `MAX_PACKET_PAYLOAD = 184`. A group datagram (`PAYLOAD_TYPE_GRP_DATA`) = 1 B channel hash + 2 B MAC + AES-128 ciphertext of {data type u16, length u8, blob}; `MAX_GROUP_DATA_LENGTH = 184 - 16 - 3 = 165` bytes of blob. The companion firmware rejects larger payloads. `RAW_CUSTOM` allows 184 B but defines no encryption, so it is not used by default. | MeshCore `src/MeshCore.h`, `docs/payloads.md` (Group datagram), `docs/number_allocations.md`, `examples/companion_radio/MyMesh.cpp` (`CMD_SEND_CHANNEL_DATA`) |
| `aprs` | **53** (ASCII85 text) | APRS message text <= 67 printable characters, no `\|`, `~`, `{`. ASCII85 uses `!`..`u` only, 5 chars per 4 B: floor(67/5)*4 + 1 = 53 B. | APRS 1.0.1 ch. 14 |
| `ax25-256` | **256** | AX.25 v2.2 default information field N1 = 256 B (UI frame, PID `F0`); the FCS protects it, so per-packet CRC is optional. | AX.25 v2.2 sec. 6.7.2.2 |
| `qr-v40` | **2953** | QR version 40-L, byte mode. For phone scanning use a smaller custom MTU (about 400 B per code is version 17-L). | ISO/IEC 18004:2015 table 7 |

Port / data-type allocation is needed for each link (Meshtastic `portnum`, MeshCore group `data type`; MeshCore reserves `0xFF00-0xFFFF` for development). Not decided here.

## 2. Packet format

First byte: `KK VV FFFF`.

* `KK` kind: 0 SINGLE, 1 PART, 2 RELAY (§8; ignored by receivers that predate it), 3 CONTROL.
* `VV` transport version, **0**. A receiver that sees another version ignores the packet and says so: "PARTS transport version N ... Upgrade recommended."
* `FFFF` flags, kind dependent. Common to all: bit0 `S` = a 1-byte sender tag follows the first byte (use on group channels that do not authenticate the sender; Meshtastic gives the receiver the sender id already); bit1 `C` = a CRC-8 (poly 0x07, init 0, over all preceding bytes) is the last byte, for links without their own check.

```
SINGLE   byte0 [src] data...                                   [crc8]     overhead: 1 byte (2 with S, 2 with C)
PART     byte0 [src] msgid(2, BE) idx k [varint] payload...    [crc8]     overhead: 5 bytes + varint
CONTROL  byte0 [src] msgid(2) ...
```

PART flag `P` (bit 2) signals a varint. For a data shard (`idx < k`), its value is the offset within the shard of the first chunk that starts there. The first chunk in a stream starts immediately after its complete header. The sender omits the varint when the shard contains no chunk start. For a parity shard (`idx >= k`), the varint is always present and is `pad = k*s - L`
(0 <= pad < k), which gives a receiver the message length L from any parity packet. Shards are balanced: s = ceil(L/k), so only the last data shard is shorter, by pad bytes. Varints are LEB128 like the core.

* `msgid`: 16 bits chosen by the sender (random or counter). Receiver key = (src tag or sender link address, msgid, k).
* `idx`: 0..255. `k`: 1..254 data shards (a message may be at most 254 shards: 55 KB at 225 B). `k = 1` never uses PART: it is a SINGLE.
* Parity index p >= k. Parity can be generated lazily and in any order.

CONTROL: flags bit0 `S`, bits 3..2 subtype: 0 NACK, 1 DONE, 2 FETCH and 3 HAVE (§8; ignored by receivers that predate them).

```
NACK  byte0 [src] msgid(2) k need [bitmap...]      need = additional distinct shards wanted (1..255)
                                                   bitmap bit i (LSB first) = shard i is held; length ceil((hi+1)/8), hi = highest index received; may be empty
DONE  byte0 [src] msgid(2)                         message delivered; the sender stops repairing
```

A NACK is 6 bytes with no bitmap, 7 to 8 bytes with one for a 16-shard message.

Text-only links (APRS) wrap each packet in ASCII85 (`wire.armor85`), nothing else changes.

## 3. Erasure code

Systematic Reed-Solomon over GF(256), polynomial 0x11D, Cauchy construction: parity shard `p` is `XOR_i inv(p XOR i) * data_i` for data shard i, with all shards zero-padded to s. Every square submatrix of a Cauchy matrix is invertible, so **any k distinct shards, data or parity, rebuild the message** (MDS). Data shards are sent first, in order, so a loss-free link needs no decoding. n = k + m <= 256.

Why RS and not RaptorQ/LT: messages have 2 to 50 shards, so RS has zero reception overhead where fountain codes need extra shards; it needs only table lookups (ESP32/nRF52 friendly, `bytes.translate` in the reference code); and any index can be generated on demand, which is all the repair path needs. RaptorQ (RFC 6330) would be the next step for messages above a few hundred shards; PARTS v0 does not need it.

`repair` (selectable) sets the parity sent up front: `0`, `25%`, `50%` (m = ceil(ratio * k)), `Nn` (N packets), or `auto`: the smallest m with P(Bin(k+m, 1-p) >= k) >= 99% for an assumed loss p (default 10%, settable). A single-packet message cannot have parity; `repeat` / repair > 0 re-sends the same packet (receivers deduplicate on a CRC-32 of the packet for 5 minutes).

## 4. Repair requests (feedback)

Feedback exists only where the sender is known and reachable: a Meshtastic direct message or any unicast. On a group channel (MeshCore GRP_DATA, Meshtastic broadcast) there is no sender to answer a NACK, so use FEC only (or the broadcast rules below).

Receiver (`Receiver.poll(now)` returns packets to send; the caller transmits them):

1. A NACK becomes due when no new fragment arrived for `idle` = clamp(3 x smoothed inter-arrival gap, 8 s, 90 s) (all settable; raise the maximum on a duty-cycled link). It never fires for a message it has not heard at least one fragment of, and never for a single-packet message.
2. It asks for `need = k - held` more shards, inflated by the observed loss: `need / (1 - p_est)`, `p_est = 1 - held/(highest_index+1)` capped at 50%. One NACK usually finishes the job.
3. Retries back off exponentially (x2, plus 0 to 50% jitter), at most 4 per message (`max_nacks`), and any two NACKs from one receiver are at least `nack_min_interval` (10 s) apart across all messages.
4. On completion it sends one DONE if it had to ask (so the sender stops).
5. **Broadcast / group**: at most one NACK per message, after an additional random delay in [0, 30 s], and cancelled if the receiver overhears a NACK that asks for at least as much, or a new fragment. NACK suppression of this kind is the standard multicast-repair rule (SRM, NORM).
6. Mode `off` never transmits.

Sender (`Sender.on_control`):

* Default (**on-demand parity**): answer `need` with `need` fresh parity packets (next unused indices). The bitmap is ignored, so there is no bookkeeping per receiver and several receivers asking at once are served by the same packets (the sender answers the largest request, `min_repair_interval` coalesces near-simultaneous NACKs).
* `on_demand=False` (**selective repeat**): re-send exactly the data fragments the bitmap shows missing, padded with parity if fewer are missing than requested. For senders that cannot do Reed-Solomon.
* Budget: cumulative repair packets are capped at `max_repair_frac` x k (default 100%, so a message never costs more than twice its first transmission) and DONE ends repair.
* Pacing guidance (library does not transmit): space packets by at least the airtime of the previous packet; on duty-cycled bands by airtime/duty (see `endtoend.py`). Meshtastic's own firmware stops transmitting above the regional duty cycle (EU_868: 10%/hour; "polite" traffic above 5%/hour or 25% channel utilisation is refused), so a burst of 14 packets must expect to be delayed, not dropped.

## 5. Reassembly rules

* Out-of-order and duplicate fragments are fine; a duplicate index is ignored. A fragment whose length contradicts earlier fragments (shard length, pad) of the same key is ignored with a notice.
* Completion needs k distinct shards of equal shard length; the message length comes from the last data shard or any parity pad.
* Memory caps: `max_msgs` (4) incomplete messages and `max_bytes` (32 KiB) of buffered shards; when exceeded the least recently updated incomplete message is dropped with a notice. `ttl` (15 min) after the last fragment: an `expired` event hands the application the partial state for a final best-effort render.
* Completed keys are remembered for 5 minutes so late repair packets do not restart a message.
* Corrupted fragment (CRC-8 mismatch): dropped, as if lost.

## 6. Progressive render

SCRIBE chunks carry a type, length, payload and a CRC-16 unless grammar 2 sets NOCRC. A receiver holding a subset of data shards uses `progressive.salvage` for a partial render.

1. When byte 0 is available, the receiver finds whole chunks using the PART boundary pointers to resume after gaps. Without byte 0 it reports a partial transfer with zero recoverable chunks.
2. It verifies each carried CRC-16 and prefixes the recovered frames with the complete stream header when available. For a partial header it uses the received grammar, zero caps and the default libset. Grammar 2 retains NOCRC and LITE. The core decodes this stream with the `best-effort` policy.
3. It appends a notice to the document's warnings, which the reference renderer shows as a banner: "PARTIAL: 8 of 10 fragments received. 2 missing (#3, #7; about 20% of the data). 7 chunk(s) arrived whole, 2 cut by a gap. Rendering available data. Repair requested or more packets needed."

The transport cannot know *where on the canvas* a lost chunk would have drawn, so it states what fraction of the data is missing and which chunks were cut. A mesh-aware encoder should emit chunks of about one shard (60 to 120 B), most important first: a lost fragment then costs at most one or two chunks. Chunking costs about 4 to 5 bytes per chunk; the `--chunk` option of `scribe encode` already does this.

## 7. Limits and non-goals (v0)

* Not an authenticated or confidential channel: use the link's encryption (Meshtastic channel key, MeshCore group secret) or SCRIBE's Ed25519 signature record. Part 97.113 still applies to ham use: PARTS adds no obscuring; the format is public.
* One RS block per message (k <= 254). Larger payloads: split at the application level.
* No congestion control beyond the pacing guidance above; no ordering across messages; no sender-side retry for a single-packet message (use the link's own ACK, e.g. Meshtastic `want_ack`, or `repeat`).
* On Meshtastic multi-hop mesh the link layer already retransmits direct messages with `want_ack` up to three times; the figures in `results/SIM_REPORT.md` treat the loss rate as the end-to-end rate the application sees.

## 8. Store-and-forward additions (RELAY, FETCH, HAVE)

These use the kind and the control subtypes that were reserved in the first draft. A receiver that predates them ignores the packet (`wire.parse` returns `Unknown`; the reassembler is untouched), so nothing here changes how SINGLE, PART, NACK or DONE behave. The messages they carry are named by their **SCRIBE ID** (SPEC §28.2), a truncated hash of the content, never by the PARTS `msgid`. Policy (dedupe, hold, eviction, schedules) is in SPEC §28.9; this section is the byte layout.

First bytes are `KK VV FFFF` as in §2 (`VV` = 0), so: RELAY `80` or `81` (with `S`), FETCH `C8` or `C9`, HAVE `CC` or `CD`.

```
RELAY  K=2  F: bit0 S    byte0 [src] hop inner-packet           overhead: 2 bytes (3 with S)
         hop = ttl << 4 | hops      (4 bits each; ttl = hops allowed, hops = hops taken so far)
         inner-packet = a complete SINGLE, PART or CONTROL packet, itself a PARTS packet (no RELAY inside RELAY)

FETCH  K=3, subtype 2    byte0 [src] b [u olen, origin] id[n] x count
         b = idlen << 6 | O << 5 | (count - 1)         idlen: 0 -> 4 B, 1 -> 5, 2 -> 6, 3 -> 8;  count 1..32;  one length for all ids
         O = 1: an origin follows (upper-case ASCII callsign, `u olen` + bytes) that scopes all the ids

HAVE   K=3, subtype 3    byte0 [src] b ...
         list   b = 0<<6 | idlen << 4 | (n-1)          id[n] x count         n = 1..16
         Bloom  b = 1<<6 | (k-1) << 3 | seed           m  bits[m]            k = 1..8, seed 0..7, m = 1..255
```

An envelope whose inner packet does not parse, or that holds another RELAY, is `Unknown`. The envelope is not part of any ID, so a relay changes `hops` without changing the message. The Bloom filter's bit positions use only the first four bytes of an ID: `x = u32be(id[0:4]) xor (seed * 0x11111111)`, position *i* = `fmix32((x + i * 0x9E3779B9) mod 2^32) mod (8m)`, with `fmix32` the Murmur3 finalizer (`h ^= h>>16; h *= 0x85EBCA6B; h ^= h>>13; h *= 0xC2B2AE35; h ^= h>>16`, mod 2^32); bit *p* is byte `p>>3`, bit `p & 7`. Sizes with a sender tag: FETCH of one 4-byte ID 7 bytes, HAVE with 16 IDs 67 bytes, HAVE with a 48-byte Bloom 52 bytes. Text links wrap them in ASCII85 as any other packet; a 48-byte Bloom HAVE (52 bytes) fits the 53-byte APRS MTU, but not inside a RELAY envelope with a sender tag; use a 32-byte filter or the list form there.
