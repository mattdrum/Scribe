# Make and fill a reusable SCRIBE template

A custom template separates a drawing (the labels and positions) from the values
that change. Use the reference Builder today; this guide does not assume that
every packaged editor can author custom on-wire templates. See the
[format and existing T/F chunks](../../../spec/scribe-1.0.md#3-stream-and-chunks) and the
[viewer and editor guide](../../wiki/Editor.md).

## Build and preview a small custom template

Run this from the repository root in an environment with the
[reference package](../../../scribe/README.md) installed. The layout uses
a document-local ID and numbers fields from zero. Field names in this code
are labels you draw, not globally allocated slots.

```python
from pathlib import Path

from scribe.builder import Builder
from scribe.format import Doc, decode, encode
from scribe.render import render_png

layout = Builder(400, 180, bg="white")
card = layout.template(1)
card.text(18, 36, "Training check-in", size=18, width=2)
card.text(18, 79, "Station", size=14)
card.text(18, 125, "Traffic", size=14)
card.field(157, 79, 0, size=14)
card.field(157, 125, 1, size=14)

blank = layout.build(include=("T",))
answers = layout.fields_chunk(1, ["K2XYZ", "None"])
filled = Doc([*blank, answers])

Path("training.template.sbrd").write_bytes(encode(blank, file=True))
Path("training.values.sbrd").write_bytes(encode(Doc([answers]), file=True))
Path("training.sbrd").write_bytes(encode(filled, file=True))
render_png(decode(Path("training.sbrd").read_bytes()), "training.png")
```

1. Open the filled file or PNG to check the recipient’s view. Keep the
   filled SCRIBE file if the recipient does not already have the layout.
2. To send values alone, share the exact layout file first and confirm the
   recipient can load it. Use the values file afterward. The F chunk carries
   the layout ID and CRC of the original T payload; a mismatched layout must
   not display values under the wrong labels. The CRC detects a stale layout;
   it is not a security signature.
3. Change values in field order. If you change the layout, distribute the new
   T payload and generate matching F payloads. Keep old copies when you still
   need to read old fills.
4. A reference tool can render the values against explicitly loaded templates:

```python
blank = decode(Path("training.template.sbrd").read_bytes())
answers = decode(Path("training.values.sbrd").read_bytes())
render_png(answers, "training-received.png",
           templates={part.tid: part for part in blank if part.type == "T"})
```

## Reproduce the README measurements

From the repository root, with the reference renderer and Pillow installed:

```sh
PYTHONPATH=scribe python tools/build_readme_templates.py
PYTHONPATH=scribe python tools/build_readme_templates.py --check
```

The generator encodes the built-in Minimal QSL as an actual Starter Pack
reference, renders the decoded file, and derives an ASCII transcription from
the same contact. The PNG and JPEG depict the same 640×408 pixels
(JPEG quality 82 with 4:4:4 sampling). The baseline size is the length of
each committed file. The custom examples use existing layout and field chunks;
the filled files contain both chunks and render without a separately installed
layout. The values-only size counts the SCRIBE stream without its eight-byte
file signature. No modem overhead or airtime is estimated here.

[Vectors](vectors.json) pin the custom layouts, exact values streams,
self-contained files, expected fields and template CRCs. CI verifies the
re-encoded bytes, the filled and cached renders, and the missing-layout notice.
