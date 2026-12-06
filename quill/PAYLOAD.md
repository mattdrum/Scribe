# QUILL opaque payload service — research profile 1

A caller supplies an opaque byte string and an optional one-byte type hint.
On successful reassembly the receiver delivers the identical bytes once for
that transfer, with the hint as metadata. The receiver needs no SCRIBE parser.
In a net the ACK endpoint is the receiving controller. In a directed
no-net QSO the addressed station serves as the ACK endpoint. Discovery
heartbeats request no broadcast ACK. [No-net use](NO_NET.md)

## HF250 frame identification

The V1 protected header declares the frame profile before body decoding. Compact DATA and ACK use words `117c` and `120f` (hex). A sender MUST use revision 1 only when the peer is known to support it. Historical length-only captures remain playable using their recorded frame kind or session/grant context and the original length and integrity checks. [Header word and compatibility rules](../docs/adr/hf250-protected-profile.md)

## Compact DATA for a bound transfer

The proposed compact profile uses an **8 B header** and the existing 4 B
per-frame CRC. It retains the whole-object CRC and the optional 8-bit hint.
The normal and flutter PHY information block is 124 B including up to 112 B
of opaque data. A protected grant or agreed QSO format names this profile
and binds the session and source before the first compact fragment. Keep
the explicit 18 B format below for unbound transfers and older peers.
The short format is never inferred from user bytes.

| Byte | Field |
|---|---|
| 0 | Type hint, zero if unspecified |
| 1 | Short object ID, 0–255 within the active session/source binding |
| 2 | High nibble fragment index, low nibble fragment count minus one |
| 3 | Number of body bytes in the last fragment, repeated on every fragment |
| 4–7 | Whole-object CRC-32, big-endian |

Every nonfinal fragment contains 112 B; object length is
112 × (count − 1) + last. A zero last-length is valid only for a one-fragment
empty object. After the body append the big-endian IEEE CRC-32 of
`session:uint16 || source:uint16 || header || body` (network order).
Those four binding bytes enter the CRC calculation and occupy no airtime.
Pad zeros after the CRC to 124 B for the fixed short codeword. A receiver
requires the same binding, validates length, count, CRCs and padding, and
uses the existing 15 B bitmap ACK with the short ID zero-extended.
Never reuse a short ID while an older transfer, delayed retry or completed
key remains live. If all 256 IDs are occupied, wait or negotiate a new
session. A new binding must be confirmed after lost session state. Protect
against duplicate deliveries across failover as in the original profile.

| Object | Fragments | Previous → compact overhead, including frame CRCs | Previous → compact DATA bytes |
|---|---:|---:|---:|
| 48 B | 1 | 22 → 12 B | 70 → 60 B |
| 400 B | 4 | 88 → 48 B | 488 → 448 B |
| 1,000 B | 9 | 198 → 108 B | 1,198 → 1,108 B |

A full compact fragment uses K=992 information bits and 3,100 IRA coded bits.
Normal keyed time drops from 19.640 to 18.616 s; flutter drops from 54.624 to
50.624 s. The 1 s transition assumption gives 20 s and 52 s grants. The
1,000 B object still uses nine grants and eight total PHY padding bytes.
The reference codec selects the profile with `compact=True` on transmit and
an explicit `binding=(session, source)` on receive. [Experiment](research/net/COMPACT.md)

## Original data frame

Integers are unsigned and big-endian. The grant supplies the destination and
net context. The frame length comes from the outer PHY. The fixed header is
18 B, followed by 0–112 B of body and a 4 B frame CRC, for **22 B overhead**
per fragment. CRCs are IEEE CRC-32 as returned by Python `zlib.crc32`,
transmitted big-endian. The frame CRC covers every byte preceding it.

| Offset | Bytes | Field |
|---:|---:|---|
| 0 | 1 | Version/type, 0x10 for DATA |
| 1 | 1 | Type hint, 0 for unspecified |
| 2 | 2 | Sender session ID |
| 4 | 2 | Source short ID bound to the sender |
| 6 | 4 | Object ID allocated by that sender |
| 10 | 1 | Fragment index, starting at zero |
| 11 | 1 | Fragment count, 1–16 |
| 12 | 2 | Whole object length in bytes |
| 14 | 4 | Whole-object CRC-32 over opaque bytes in original order |

One object holds 0–1,792 B in this first profile. An empty object uses one
empty fragment. Each nonfinal fragment carries 112 B. The final fragment
carries the remaining bytes. Reject lengths, counts, indices, version, CRC
or repeated metadata that disagree. Index order may differ from arrival order.
Key receiver state by net plus (session, source, object). Keep completed keys
and ACK maps through the retry horizon so a lost ACK cannot cause a second
delivery. Session IDs and object IDs must avoid reuse while old records are
live. The simulation retains records across takeover for the whole run.
Expiry, restart persistence and a larger-object profile are open design work.

## Selective acknowledgement and retries

An ACK is **15 B**, with version/type 0x11 (1 B), sender session (2 B),
source (2 B), object (4 B), received bitmap (2 B), and frame CRC-32 (4 B).
Bit 0 corresponds to fragment 0. Bits above the fragment count must be zero.
Source identifies the transfer origin even when the controller emits the ACK.
A set bit acknowledges a frame with a valid CRC. Set the final outstanding
bit for transmission only after validating the object length and CRC.
Reject conflicting fragments. A failed whole-object check aborts that
assembly. A sender starting it again must use a fresh object ID. A transport failure/reset
indication is still needed for recovery from that case.

Merge valid ACKs for the same transfer with bitwise OR. A duplicate DATA
refreshes the current bitmap. Complete the transfer at the sender when every
bit is set. The research simulation allows either one send per fragment or
up to four total attempts per fragment. Both options receive ACKs. At each
fresh designated turn, send an unacknowledged fragment with the fewest
previous sends, breaking ties by lowest index. This sends all new fragments
before repeating missing ones. Lost ACKs can therefore cost an extra grant.
There is no transmitter contention for a retry. A sender at the retry cap
can still accept a late ACK. Report incomplete and unconfirmed objects
separately at the observation deadline.

| Opaque bytes | Fragments | DATA overhead | Total DATA bytes before retries |
|---:|---:|---:|---:|
| 48 | 1 | 22 B | 70 B |
| 400 | 4 | 88 B | 488 B |
| 1,000 | 9 | 198 B | 1,198 B |

ACKs, beacons, grants, key-up, guards, preambles, coding and retransmissions
are additional. A 3 s HF slot with 13 information bytes cannot carry even
the empty DATA frame in this profile. Short scheduled bursts in the net
model assume a future variable-length PHY. The current fixed F4 codeword
takes about 60 s. [Reference codec](research/net/transport.py) ·
[Traffic experiment](research/net/TRAFFIC.md)


## Selected 250-baud HF grant

One normal burst carries one DATA fragment. Keep the 18 B header and 4 B
frame CRC above. A maximum 112 B application chunk makes 134 B on the wire.
Pad a short final packet with zeros **after** its frame CRC to a 134 B PHY
information block. Infer the unpadded size from the checked fragment metadata,
reject nonzero padding, and verify the frame and object CRCs before delivery.
No additional bulk CRC is charged. A 1,000 B object uses nine separate bursts,
198 B of DATA overhead and 8 B of final PHY padding before FEC. Retransmit
only the selected fragment. ACKs and channel access occupy separate turns.

The short IRA uses K=1,072 bits, N=3,350 bits, rate 0.32. Interleave, then
place 56 coded bits per 64 symbols in 60 pilot runs/blocks, padding the last
data block. Preamble, protected header and postamble occupy 4.280 s. The body
occupies 15.360 s at 250 baud. **19.640 s keyed plus an assumed 1 s total
radio transition allowance fits a 21 s grant.** The flutter fallback uses the
same 134 B block in 54.624 s keyed and a 56 s grant. Both fit the 60 s ceiling
without widening. The original 1,008 B codeword remains a historical bandwidth
comparison. [Sample-level tests, spectra and traffic cost](research/channel/FLUTTER.md)
