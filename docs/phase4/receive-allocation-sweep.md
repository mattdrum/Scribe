# Phase 4 receive allocation sweep

Scope: first-party reference decoder, packaged web viewer, Pages adapter, and
Python receive and rendering entry points. These are defensive work limits,
not new wire assignments or evidence of a heap or deadline guarantee.

## Four initial fixes

| Finding | Admission moved to |
|---|---|
| Pages imported a complete file/response and cloned it before decode; wrapper JSON was parsed before the authoring scope | Shared bounded browser reads and typed input admission before copying; Rust Pages authoring enters the separate ledger before parsing argument JSON |
| Python file normalization stripped magic or converted buffers before size admission | Buffer byte length (including non-byte views) before conversion in decode, frame/capability, REF and identity paths |
| M3_WIRE cloned line lists and built a staging vertex array before charging | Borrow the decoded lists, count and debit work and vertices before conversion, then construct the admitted final mesh |
| Cairo pattern and hatch work was limited per surface only | 4,194,304 aggregate offscreen pixels shared with the render ledger, before each allocation; refusal retains the existing frame |

## Follow-up hits fixed in the sweep

| Path | Change |
|---|---|
| Rust framing, nested operations, text, and slot decoders | Borrow chunk/codec payloads and compressed slices; debit UTF-8, hex and normalized slot bytes before copying. Start variable record/table collections empty rather than reserving on sender counts. |
| Rust REF and starter replay | Charge inherited origins, REF display/JSON materialization, sender slots and copied templates/CRC before staging. Report work refusal separately from malformed references. |
| Rust render and 3D paths | Meter retained record clones, supplemental template membership and merging, schematic metadata, path subdivision, marker walks, text-on-path, 3D profiles, projected segments, animation key lookups and banner trials. Borrow source lists or move final geometry where possible. |
| Pages output adapter | Hold one receive scope through render and debit admitted SVG bytes and RGBA pixel work before resvg parsing and pixmap allocation. Browser checks dimensions and RGBA length before canvas and ImageData allocation. |
| Browser audio and export | Limit scheduled events, work and duration before creating WebAudio nodes; throttle visual playback and cap image/video export buffers before staging. |
| Browser QR, FM, catalog and map tiles | Bound capture dimensions, framed byte copies and loads before decoder entry. Read tiles under a byte cap, check static dimensions before image decode, and bound concurrent/count work. |
| Python file and response entry points | Bounded local and network reads for document CLI, QR images, packet inputs, dictionary manifests/assets and map caches. Check input or source pixel dimensions before a full copy or native pixel decode. |
| Python starter archive and transport | Limit archive expansion and complete entry count before admission; older Brotli bindings may open only the exact hash-pinned bundled archive. Check packet caps before parsing/armor conversion and reassembly sizes before FEC padding. Reject nested relay envelopes without recursive copies. |
| Python map tiles | Cap tile bytes and source dimensions before Pillow; admit projected vectors, mosaic size and resampling work before constructing NumPy/Pillow buffers. |
| Python audio and thread outputs | Bound scheduled events, duration and samples before mixing; bound thread traversal and image staging/composition before output allocation. |

Source sweep used grep across receive entry points and callees for reads,
normalization, typed arrays, JSON parsing, Rust clone/to_vec/with_capacity,
Python byte conversions, and pixel/audio/buffer constructors. Tests use
ordinary small inputs with injected limits. The previous wire conformance
and slots-only budget gates still apply. The failing Pages map SVG golden
compared raw bytes after clip deduplication. The ordinary fixture has the same
elements, geometry and attributes after resolving clip references; it now
emits one identical clip definition instead of three. The updated golden pins
the new serialization while retaining native/WASM equality.

## Boundaries and remaining qualification

Admission of inputs and charged units does not prove peak process memory or
worst-case time. Host JSON/SVG serialization and allocator internals are not
fully charged per output byte. Compression, native image codecs, WebAudio,
SVG engines and browser/GPU/OS allocations have their own work after these
guards; bench/device isolation remains open. User-saved tiles do not have a
durable aggregate cache quota. Compiled-in asset initialization, packaging,
and explicitly invoked local authoring have separate trust boundaries.
