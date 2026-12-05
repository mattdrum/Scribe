# ADR 0033 addendum: admit embedded rasters before native decoding

**Scope:** Phase 4 reference-receiver safety policy; zero wire bytes, no
assignment or change to `IMAGE`, cap 128, existing object identity or codec
values. Not a V1 photo codec decision.

## Decision

An embedded `IMAGE` only reaches a browser image URI or Pillow after
metered bounded header inspection. Canvas dimensions and the sender's layout
rectangle are not evidence of decoded source size. Reference limits are
2,097,152 encoded bytes, no side over 4,096 pixels and no source raster above
4,194,304 pixels. Charge two work units per encoded byte for admission/staging
and one per source pixel for every accepted use, including repeat and nested
render uses. No new budget is allocated for individual images. Preserve 32
units at each admission attempt for a small omission marker and continuing
draw work. Parser bounds and the pixel charge apply before crossing into the
platform image decoder. Python restricts the Pillow plug-in by MIME/codec,
checks that its reported dimensions match, and checks for one frame before
conversion.

Admitted subsets:

- **PNG:** one IHDR and one terminal IEND, IDAT present,
  bounded chunk extents, no animation or compressed ancillary metadata.
- **JPEG:** one eight-bit SOF0/1/2 frame (baseline, extended or progressive),
  bounded segments and complete scan framing, no late dimensions, hierarchy,
  multi-picture records or appended frame.
- **WebP:** RIFF extent and single bounded VP8/VP8L source; any VP8X canvas
  must match the source dimensions. No animated container or chunks.
- **AVIF:** strict single-image reduced-still subset used by the features
  sample: one primary `av01` item; no secondary items, item references, grid,
  tracks, alpha images or open-ended boxes; one final `mdat` extent,
  associated `ispe` and exact match with the coded AV1 sequence dimensions.
  This is not a general ISOBMFF/AV1 validator or codec blessing.

Core/Standard/Full implementations unable to admit or display the image
keep its rectangle as a crossed-box placeholder where possible and show a
deduplicated notice; unrelated commands can still render. Legacy `IMAGE`
has no ALT operand; any independent authored caption remains drawable. The
future V1 ALT binding, once implemented on the appropriate branch, should
use this same fallback path, not bypass admission. An invalid codec payload
may still fail downstream codec validation; the header gate does not claim
full codec integrity or replace platform decoder isolation and timeouts.

## Alternatives and conformance

Reject trusting layout width/height or the platform's image-open defaults:
neither proves the coded allocation size before native/browser decode.
Reject inferring AVIF dimensions from an unbound `ispe` or decoding a grid,
unreviewed metadata, multi-image or animated form first. A small supported
subset preserves all four static codec examples without a new dependency.
Usual JPEG/WebP can contain unrelated metadata; an unsupported format or
variant can be re-encoded to a supported still or sent with a vector caption.

Shared 3 × 2 static swatches verify all four negotiated codec IDs at and
one past a test pixel limit without generating a large input. The bounded
renderer fixture verifies the image is not sent to the backend after an
over-limit admission and retains the independent caption. Full Phase 4
quality still needs device-level native codec isolation and worst-case timing
measurements; passing the admission checks is not proof of decoder security.

**Release notes:** Embedded raster reception now checks source dimensions
and shared image work before sending data to the web image decoder or
Pillow; omitted images retain a crossed placeholder and independent captions.
