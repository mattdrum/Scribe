# GAPS — SCRIBE V1 format/encoder gaps found during card generation

Scope: things the frozen V1 format cannot express, plus encoder robustness gaps (silent acceptance).
Nothing here is implemented; each entry has a use case and, where relevant, a byte estimate.
All evidence below was produced by commands actually run on local HEAD 94b7ab5cbc7a03f83283d94d6d677fa0c91ebf62.

## P1 — dims LIN offset: encoder accepts a 2-tuple, stream desyncs on decode

`dims.encode_items()` validates point tuples (must be 3-tuples) but not the *offset* argument of a
LIN item. The decoder's `_off_mode()` only understands `None`, `("x"|"y"|"z", dist)` or `(dx, dy, dz)`.
A 2-tuple like `(0, -48)` is accepted by the encoder without error and writes bytes that decode as an
unknown item kind → the rest of the dims list desyncs into STOP. No exception at encode time; a card can
be "valid" (round-trips through `decode` without raising) while its dimensions are silently destroyed.

Minimal reproduce — `research/card-gen/gen/repro_dims_desync.py`:

```python
from scribe import dims as D
good = D.encode_items([D.setup(), ("LIN", (0, 0, 0), (100, 0, 0), ("y", -48), None)])
bad  = D.encode_items([D.setup(), ("LIN", (0, 0, 0), (100, 0, 0), (0, -48),   None)])
print("good payload decodes to:", [i[0] for i in D.decode_items(good)])
print("bad  payload decodes to:", [i[0] for i in D.decode_items(bad)])
```

Verified output:

```
good payload decodes to: ['SETUP', 'LIN']
bad  payload decodes to: ['SETUP', 'STOP']
reproduced: 2-tuple offset encodes without error, decodes as unknown kind -> STOP
```

Impact: caught in round 1 of this benchmark (card a5 scored 0/5 — every dimension missing). This is the
single most damaging silent-acceptance path found: it corrupts an otherwise valid card with no diagnostic.

Recommendation: validate offset shape in `dims.encode_items()` and raise `ValueError` for anything other
than `None`, `("x"|"y"|"z", dist)`, or a 3-tuple. Cost: ~10 lines, zero wire-format change.

## P2 — dims items are silently skipped when the card has no M3_DRAW (3D) object

Dimensions attach to the last M3_DRAW object in render order. If a card calls `b.dims(...)` without any
extrude/draw3d, every item is skipped at render time with **no warning and no INCOMPLETE notice** — the
card encodes, validates, renders blank where dimensions were expected, and tells nobody.

Verified probe (run this session):

```python
from scribe.builder import Builder
from scribe import dims as D
b = Builder(400, 300)                      # no M3_DRAW object anywhere
b.dims(D.setup(), D.lin((0, 0, 0), (100, 0, 0), offset=("y", -20)))
doc = b.build()                            # encodes fine: 40 B, round-trips
info = {}
render_png(decode(as_file(encode(doc))), info=info)
# incomplete: [] | warnings: []            <- nothing is reported
```

Recommendation: when a dims chunk has items but no anchor object exists at render time, append an
INCOMPLETE notice (e.g. `DIMS_NO_CONTEXT`) so the receiver sees the orange badge instead of silence.

## P3 — form text overflow is only discoverable by rendering (informational)

If a form value/label line is wider than its box at the renderer's chosen size, the renderer omits that
line and draws an on-card "INCOMPLETE: Form text omitted: too wide to fit; original form bytes retained."
badge. The receiver-side behavior is good (bytes retained, badge shown), but there is **no sender-side
check**: `forms.chunk()` accepts any string in any box. Hit this with card b7 (ICS-206 labels don't fit a
304 px-wide box — even with zero values filled in).

Recommendation: reuse the layout math at chunk time to warn when a line won't fit, so generators catch it
before dispatch instead of after rendering. No wire-format change needed.

## Proposal (not implementable in V1) — QR self-reference / card integrity digest

Use case: "scan this QR to verify the card" or "scan to open the source". A card cannot embed its own
final bytes or hash in a QR, because the QR content must be known before encoding and the file's contents
change when the QR is added (chicken-and-egg). V1 has no field for "digest of this file" and no two-pass
placeholder.

Byte estimate if it were expressible: ~8–32 B for a digest/reference field plus one extra encode pass, or
an out-of-band sidecar file. Logged per brief; not implemented.

## Builder API footguns (not format gaps — documented in GENERATION_GUIDE.md)

- `Builder.table(..., header=...)` is a **boolean** flag ("first row of cells is the header"). Passing a
  list (the natural mistake) is silently coerced to truthy: the list is discarded and the first *data* row
  gets styled as a header. No error at any layer.
- `templates.example()` returns the slot dictionary, not a Doc — it must be wrapped in `templates.fill()`.
