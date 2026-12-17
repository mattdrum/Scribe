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
| Python file and response entry points | Bounded local and network reads for document CLI, QR images, packet inputs, dictionary manifests/assets and map caches. The QR CLI checks encoded headers; both public QR image APIs check source and retry dimensions before conversion, border copies or native pixel decode. |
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

## Sender-advertised sizes and counts

| Path | Admission before copying, staging or reserving |
|---|---|
| Python QR scan and merge | Bound scan batches and aggregate scanned data. Normalize QR's one-based index, reject duplicate or out-of-range indices and inconsistent part count/set/header, and bound the retained and exact output bytes before joining. |
| Python PARTS full, FEC, and progressive receive | Share one admission helper across wire parsing, the receiver, direct FEC and partial recovery. Check reconstruction geometry before either partial buffer or padded FEC; debit even overlap in salvaged output. Count stored fragment bytes before insertion. Validate indices against the PARTS data/parity namespace; `k` counts data, not parity. Cap received NACK bitmaps and CLI batch/armor staging. |
| Rust FM bulletin (native and browser/WASM) | Retain the wire's 64 data + 15 parity limit. Check the part index, consistent final count/length and padded geometry before opening a slot or copying. Debit each unique frame, bound the assembled application buffer, and pass the checked slot to FEC without a deep copy. Browser worker-to-WASM inputs are capped before wasm-bindgen. |
| Packaged browser offline catalog | Admit at most 1,024 catalog rows and at most 4,096 distinct files, including the catalog itself. Fetch local relative files sequentially without redirects; enforce 4 MiB per file and 8 MiB total on the streamed bytes before handing each response to Cache Storage. An aborted install discards its cache and leaves the prior installed version available. |

The common reassembly contract is at most 4,096 parts, a zero-based index
inside the valid namespace, and at most 4 MiB assembled bytes; narrower wire
or receiver memory limits still apply. The separate 8 MiB catalog cap is for
a bundle of independent files. These are receiver limits, not new wire
fields. The allocation sweep searched tracked receive source for multipart,
reassembly, fragments, shards, salvage, part/count/index and geometry, then
traced sender-advertised fields to allocation, joining or caching. Browser
QR scans are one-shot; browser FM uses the same Rust assembler as native.
QUILL research simulations are not a deployed multipart receiver. Fixed
packaged assets and the generated Pages shell are not catalog-selected.
FEC scratch/matrix work and internal browser caches are not charged to the
SCRIBE document ledger by these guards.

### Admission ordering follow-up

- **Attempted work:** PARTS progressive recovery uses one 16,777,216-unit
  salvage ledger per preview, distinct from later document decode. Charge the
  candidate framing reads and each in-bounds availability scan and CRC span
  before attempting them, including unsuccessful checks. CRC reads borrowed
  bytes. Exhaustion stops the candidate walk, shows a notice, and retains
  already verified chunks. Explicit library lists in both salvage and the
  Python header reader used by QR must fit the minimum four bytes per entry
  before iteration.
- **Validate complete spans first:** FETCH validates the origin and all
  required IDs before copying either. PARTS parsing borrows bounded packet
  views while checking CRC and relay framing. The QR splitter admits both
  body and trailer before copying the raw chunk once. The other inspected
  PARTS control fields (HAVE, NACK, DONE), native FM extraction, JS worker
  payload and catalog stream already check their respective spans or limits.
- **One geometry per open stream:** FM keys by preamble callsign + message
  ID and refuses changes to mode, data count, parity count or final length
  before opening another slot; each receiver holds at most eight open
  bulletins and evicts the oldest for a distinct new stream. Python PARTS
  now also rejects a conflicting data count for the same open sender +
  message ID, preserving the previous slot and its configured cap. QR
  already rejects differing counts, sets, or headers within one merge.
- **Scope:** the grep pass followed CRC/availability work, slicing/copies,
  and slot lookups across QR, PARTS/FEC/relay, native and browser FM, and
  catalog staging. Fixed packaging, sender-side splitting, QUILL
  simulations and host codec internals were not changed. No wire fields
  or accepted format definitions changed.

### Dimension reuse and receive history

- **XOP 64 dimensions (native and WASM):** hidden draws bypass conversion
  and parsing. Visible draws debit the complete encoded payload and staging
  before the first conversion. Within one render, identical immutable
  payloads, including uses in pattern tiles, share a parsed program by
  reference. Lookup and rendering still debit the ledger. Cap the memo at
  4,096 programs and 8 MiB of encoded keys; admitted item, row and gap
  storage also debits the receive ledger. The memo does not outlive a render.
- **Python PARTS:** completed-multipart and SINGLE histories each retain at
  most 1,024 keys, never payloads. Evict least recently used at capacity and
  oldest deliveries as they expire. A duplicate refreshes recency but does
  not extend the delivery TTL. Both indexes stay bounded and expiry pops
  entries incrementally rather than rebuilding tables.
- **Rust/JS sweep:** native FM had an uncapped pending-event queue when the
  UI stopped polling. Keep its newest 40 events in a deque, dropping the
  oldest before enqueue; polling drains it. The FM assembler still holds
  at most eight open slots and no completed receive history. Browser FM
  retains one latest bulletin; the packaged desktop webview already caps
  each log at 40 rows. No additional JS receiver history needed a cap.
- **Browser follow-up [#68](https://github.com/mattdrum/Scribe/issues/68).**
  The audio worklet fills one 1,440-sample block and may have four more in
  transit through the main thread and worker. During a stall it discards
  whole new blocks and may lose a transmission. Stopping disconnects the
  worklet and closes its port. Camera tests cover closing before permission
  and overlapping opens. Both galleries and the offline installer check
  the 1,024-row limit before constructing categories or cards.
- **Local threads.** The Python store keeps up to 1,024 accepted messages
  and 16 MiB of stream bytes in insertion order. Decoded objects cost
  additional memory. Duplicate receipts are validated again without
  consuming another slot. A separate 1,024-entry index remembers retired
  digests and capability conflicts. A matching retired prefix prevents
  automatic resolution. On index overflow the store cannot prove
  uniqueness and leaves references unresolved until a fresh import.
  Correction proposals never replace the parent automatically.
  The CLI checks up to 4,096 directory entries and the file count and
  total size before reading a batch. It loads regular .sbrd files only,
  in filename order, bounded by their preflight size and the file limit.

### Per-object degradation and dimension label staging

- **Axis fallback:** Python now uses the Rust YZ-plane default for an
  unsupported radial axis, with a deduplicated notice. A recognized
  dimension does not abort the document or its siblings.
- **Render error sweep:** checked receive-side renderer failure sites
  (indices, unwraps, degenerate extents, transforms, Cairo calls, and
  missing references). Python omits missing/stale form templates and
  avoids sticky Cairo errors from invalid image/text transforms and
  all-zero dash patterns (solid fallback). Both renderers skip unusable
  map extents before installing a map clip. Missing document canvas,
  physical/backend failure, and corpus-wide verification are not treated
  as isolated object errors. The source sweep is not an exhaustive proof.
- **Dimension label admission (Rust/WASM and Python):** the 4,096-byte UTF-8
  cap is on the expanded label, including prefixes and reference markers.
  Measure the substitution size and debit before making the expanded
  string. Omit the individual over-limit label with a notice, not its
  geometry or independent siblings. Charge glyph and stroke geometry
  from font metrics before allocating it; width-only measurement does
  not build strokes. CHAIN charges each label, and NOTE and PARAM text
  also pass label admission.
- **Separate follow-ups:** browser FM PCM backpressure and the live example
  catalog row cap are recorded in issue #68; no code for them here.

### Object backstops and bounded presentation work

- **Object boundaries:** Python isolates draw ops, receive record/chunk
  dispatch and extension presentation; a local failure gives a bounded
  omission notice and continues. An incomplete failing path is discarded.
  Rebuild a failed Cairo context on the existing surface. Python SVG
  stages output per element and rolls back that element and its new defs
  on error. Native/WASM Rust uses local Results or preflight for invalid
  geometry; each SVG path, pattern path, raster or text is validated
  independently before emission, with a notice for an omitted element.
  Neither runtime promises recovery from global exhaustion, allocator
  failure, or a failed output surface.
- **Named causes:** mesh indices are checked before face staging; empty lathe
  profiles and empty closed-spline results no longer index empty lists.
  Invalid map dates degrade with a local notice rather than interrupting
  the document. Python SVG uses a flat pattern fallback without asking
  for a Cairo tile and normalizes native font/alignment before indexing.
- **ARC/PIE and OSM:** cap at 64 arc subdivisions, debit geometry before
  building each ARC or PIE in both runtimes. Python caps OSM fallback
  placeholders at the shared tile ceiling (40), admits the loop before
  entering, and exits both loops immediately on fuel/command exhaustion.
- **Hershey history:** canonicalize unsupported font IDs to font 0 before
  either Python cache lookup. Font LRU holds only the 20 frozen fonts.
  The layout LRU holds up to 128 short strings (128 characters or less);
  longer layouts are not retained across renders.
- **Form references:** locally authored Python templates prepay a bounded
  operand walk, serialization staging and the CRC scan; memoize per
  installed template. The received-template path uses the original
  payload checksum (below), never a re-encoding.

### Transactional dispatch and terminal fuel

- **OSM and animation:** return before either tile loop on an empty range,
  debit each visited column, and stop on budget refusal. Python 3D
  interpolation borrows the decoded tracks, charges admitted scans, and
  caches sampled rotations for up to 4,096 objects per render. Rust does
  not implement that sampled-rotation cache.
- **Object transactions:** stage graphics state and append-only output
  before committing. Roll back the map, clipping, transform and style
  state, pen/path checkpoint, and affected style/symbol entries when an
  object fails. Rust stages commands and metadata in memory. Python SVG
  rolls back appended nodes, definitions and gradient memo entries;
  element failure within an object aborts that object's transaction.
  Python Cairo records drawing without touching the live pixels; a
  successful outer recording is composited through a clipped
  push_group/pop_group. The group is bounded and admitted before
  allocating. Nested Cairo work remains staged in its parent recording.
- **Terminal exhaustion:** denied fuel is sticky, distinct from exactly
  spending the last unit. It unwinds the failed transaction and stops
  subsequent object and structural dispatch instead of becoming a
  local omission. The renderer presents committed output with a
  truncation notice. Budget counters are never rewound on rollback.
  Canvas initialization and this controlled final presentation are
  separate from sender drawing transactions.
- **Limits:** these checks do not promise recovery from allocation
  failure, a broken output device, or resource failure inside third-party
  libraries. No wire changes or RF/hardware tests in this pass.


### Template receipt, QR integrity, and warning presentation

- **Received T payloads:** Python and Rust retain the CRC of the original
  decompressed T payload bytes before operand normalization, and bind
  F execution to template ID and checksum together. A missing or stale
  match yields an explicit notice and cannot draw the mismatched form.
  Shared conformance vectors distinguish raw and normalized varints
  and check a stale template with the same ID.
- **Multipart QR:** validate received frame trailers and the part marker
  before using index, count or set ID. Require a consistent header,
  count, set ID and canvas; reject duplicate or missing indices.
  Current native/browser QR paths do not assemble multiple scans.
- **Warning work:** keep a 12-opcode sample plus total for skipped
  instructions. Bound ordinary banner text and rows, measure each word
  once from glyph advances without geometry, and debit stroke work
  before staging it. The fixed truncation diagnostic remains available
  after refusal. On Rust, an exactly spent budget alone does not mark
  output truncated; only sticky denial does.
