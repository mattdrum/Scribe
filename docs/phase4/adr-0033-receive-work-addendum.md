# ADR 0033 implementation addendum: receive work and input caps

Status: implementation checkpoint, not a wire-format decision or alpha freeze.
This supplements ADR 0033's hostile-input requirement. It does not change any
opcode, field encoding, or preserve-mode object identity.

- **Lifetime.** Each independent receive request opens a monotonic ledger.
  Nested request paths and byte readers borrow that ledger rather than
  replenishing it. Independent parsing entry points establish a scope; Rust
  byte cursors fail closed without either an explicit request or the built-in
  asset initialization scope described below. A receipt/identity inspection
  uses its own request scope. Python retains the post-decode remainder for
  each independent render.
- **Charges.** The initial per-request ledger is 16,777,216 implementation
  units. Explicit charges cover admitted reader bytes, some framing and CRC
  work, TABLE widths/rows/cells, interpreter visits and repeat iterations,
  attempted schematic routing, 3D visits, and reserved bounded decompression
  output. These are estimates and can count the same bytes at different stages.
  Existing tighter structural limits still apply. At a charge site, a denied
  operation drains the ledger; completed, independent work may survive and
  the viewer reports a receive-work notice. The TABLE cap is 1,048,576
  structural units shared across chunks. STX1 has a 100,000-symbol per-string
  limit and a 1,048,576-expanded-symbol receive allowance; initialization,
  symbol lookup, output, and renormalization spend work. The renderer shares
  persistent clip chains and budgets the named expansion and serialization
  paths, but not all library-internal work. FIELD and TABLE resolve shared
  field strings; scans charge before traversal and OSM placeholders restore
  a single temporary palette entry. Canvas gradient resolution checks and
  charges the stop count before expansion.
- **Bundled cache initialization.** Cold initialization of the starter template
  archive, the Natural Earth fallback parse, and the land operation cache
  use only immutable compiled-in assets, outside the caller ledger. The land
  cache admits only the exact fully framed asset under strict decode, with
  its CRC and complete operation inventory checked before publication. This scope is temporary
  and does not grant fuel to received data. These caches publish a complete parse or an
  error, never a partially decoded asset. The starter archive has a separate
  historical 512 KiB decoded-body cap and 512-entry cap (the pre-alpha ADR 0009 amendment sets the successor limits at 4 MiB and 4,096 entries); the Natural Earth parser retains
  its 8 MiB input and scale, layer and feature limits. Runtime basemap
  installation is never trusted: it uses the ordinary scope and charges
  input length before parsing; an error leaves the prior installed pack
  intact. Template expansion and map rendering are not cache initialization
  and do not inherit the trusted scope.
- **Allocation caps.** The 4 MiB input host boundary applies before
  reserving the browser document, supplemental template and regional-pack
  buffers, including packaged/Pages file and streamed reads and the
  desktop-radio Base64 handoff. Native inbound files and Python decode/REF
  normalization enforce the applicable byte limit before materialization.
  The browser limits its application buffer but does not meter browser network-engine internals. An oversized
  WASM reservation returns a null pointer that the browser treats as rejection.
  Compressed chunks retain their per-chunk and per-stream output limits;
  a declared content length must fit the current output allowance and a zstd
  window must not exceed 1 MiB before opening the decoder. See
  [raster admission](adr-0033-raster-admission.md) for the separate pixel,
  compressed-image, and ledger limits enforced before browser URLs or Pillow.
- **Transport admission.** QR, PARTS recovery/FEC and Rust FM admit part
  counts, indices and reconstructed bytes before reserving buffers, and
  count bytes before staging. The shared ceiling is 4,096 parts and 4 MiB
  per object, with tighter link/receiver limits. The packaged offline catalog
  instead limits independent files to 4 MiB each and the cache batch to
  8 MiB before storage. These host/transport limits precede document decode
  and do not replace its work ledger; no wire fields change.
- **Signature badges.** Before each distinct Ed25519 call, debit the exact
  signed prefix length plus 4,096 work units. Attempt at most 16 distinct
  verifications per rendered stream. Memoize exact outcomes by public key
  and prefix position within that immutable stream; conflicting signature
  bytes for the same pair do not inherit success. An unverified or unbound
  signature never confers replacement authority.
- **Authoring boundary.** The WASM encode and card APIs admit 4 MiB input
  and output with a separate 33,554,432-unit authoring ledger, capping JSON
  at 128 containers of depth and charging parsing, traversal, operations
  and output work, including the Pages adapter before its JSON parse. It
  does not reset or consume a caller's receive ledger.
  Serialization which is part of expanding received templates remains in
  the receive ledger. `schem::editor` is a trusted, local authoring API;
  do not route unattended received bytes into its edit operations.
- **Renderer allocation admission.** Cairo pattern/hatch offscreen surfaces
  share a 4,194,304-pixel cumulative allowance and the receive ledger. A
  refused surface leaves the frame and independent draws intact. M3_WIRE
  charges vertices before staging. See the [follow-up allocation sweep](receive-allocation-sweep.md)
  for ingress and staging paths and remaining limits.
- **Degradation.** Schematic and timeline admission runs at decode rather than
  relying on renderer error recovery. A correctly framed chunk that fails
  these checks is omitted and the independent siblings can survive. A global
  work limit can stop processing of later chunks.
- **Open qualification.** Cost coefficients are implementation guards, not
  frozen interoperability constants. Exact cross-runtime exhaustion parity,
  full vector coverage, isolated heap/time limits, and metering inside
  external libraries still need qualification before alpha. The ledger does not
  yet independently meter every clone, allocation, fallback text operation,
  emitted glyph, path segment, or map feature scan. A parser byte charge, a
  renderer dispatch charge, and a structural bound are not interchangeable.
  Do not interpret this checkpoint as a total-work or amplification guarantee.

## Enforcement and checks

The native and WASM builds deny arithmetic side effects and unchecked indexing
across receiver modules, including the wire cursor, signature and text
codecs, dimensions, maps, geometry, encoder, and WASM entry modules.
The core crate also denies arithmetic side effects in the local schematic
editor. That authoring module retains a separate indexing exception. It calls
the checked receive code. Third-party code has its own boundaries.

The Rust, Python and packaged WASM suites share bounded TABLE rejection cases and
an empty compressed body with a valid sibling. The WASM suite also checks all
three input reservation limits and recovery after rejection. Native cold-cache
checks load the entire bundled template archive and basemap with an already
exhausted receive ledger, confirm the ledger remains exhausted, and demonstrate
that it will still reject expenditure on an installation from caller bytes.
These are not substitutes for a complete Phase 4 rejection and resource-qualification matrix.

The Python PARTS partial preview additionally has a separate per-preview
attempt budget: availability scans and CRC passes debit before work, even
if the candidate fails, and exhaustion retains the verified chunks with a
notice. FETCH validates its origin and ID spans before copying. Open FM
and PARTS streams cannot reserve another slot for conflicting geometry
under the same sender and message ID. These are receive implementation
guards, not changes to the wire layout.

XOP 64 conversion prepays the full encoded operand and staging on a visible
cache miss. Parsed programs are shared within the render; lookups, retained
parse data and each presentation are still charged. Hidden draws do not
convert or parse the payload. Python PARTS expires and bounds both receive
dedup histories at 1,024 keys each, and native FM caps pending events at 40
until polled. See the allocation sweep for these implementation limits.

A dimension label may expand to at most 4,096 UTF-8 bytes including any
prefix and reference markers. Rust/WASM and Python check and debit the
expansion before allocation, then debit glyph and stroke work using
font metadata before drawing. Width-only measurement does not stage
strokes. A local label refusal omits the label and reports a notice;
independent content continues unless the shared work budget is exhausted.
This is a receiver presentation limit, not a wire change.

Interpreter and SVG presentation failures degrade at object boundaries
where the host remains usable. ARC/PIE geometry and OSM fallback traversal
are checked before staging or iteration. Font IDs are normalized before
the bounded Python caches. Received T chunks charge their original
logical payload CRC before decoding; F requires the ID and raw CRC.
Only locally created templates can use canonical serialization to
synthesize a CRC. The Python renderer memoizes that local calculation.
None of these implementation guardrails changes the wire layout.

### Transaction and terminal-exhaustion rule

Within a render, a drawing object publishes graphics state and output
only after successful admission and dispatch. On ordinary failure,
discard staged changes and present a scoped omission instead. Cairo
records into a temporary target and composites an admitted bounded
group only on success; SVG discards the failed object's appended
elements and definitions. Rust rolls back pending commands and
interpreter state through a fallible object boundary. Committed
siblings stay visible. An actual fuel refusal is terminal and is
never treated as an ordinary omission: discard the in-flight object,
stop further sender-object dispatch, and present committed output
with a fixed truncation notice. Exactly reaching zero on a successful
debit is not itself a refusal, and rollback never restores spent work.


Skipped-opcode warnings retain a fixed sample and an exact count. Both
banner implementations bound warning presentation, measure word advances
without generating stroke geometry, and debit layout work before it
allocates. Python SVG uses the same admitted layout. Rust emits the fixed
truncation notice only on a denied debit, not on exactly spending the
budget. The per-render sampled-rotation cache is Python-only.

### Reviewed parity checks for issue #68

The viewer workflow runs `bash tools/check-reviewed-parity.sh` on Linux.
The test compares strict and best-effort summaries from Python and Rust on
12 fixed fictional cases covering acceptance, refusal and recovery of
independent chunks. The script limits the test and reference process to
1 GiB of virtual memory and 20 CPU seconds each, under a 30-second wall
clock timeout. Compilation runs separately. No core dumps are retained.

Both parity tests use a [bounded pipe reader](../../app/core/tests/support/reviewed_python.rs)
for the Python summaries. The file-size limit applies to regular files.
For each pipe, the reader accepts up to 64 KiB of JSON, checks one more
byte for overflow and rejects the whole result on excess or read failure.
It discards diagnostics, stops a failed writer and waits for the child
before returning. The two reviewed summaries used 4,669 and 572 bytes
in a local run. This bound applies only to the parity harness.

The browser suite checks the three input reservation functions at the
declared byte limit, one byte beyond it and again after refusal.
The limited test also replays the same ordinary TABLE and nested REPEAT
message in Python and Rust under both policies. Each reader measures its
own cost. Spending exactly that amount retains both drawings. With one
unit less, both readers retain the header and first drawing, report one
work-limit warning and stop. The unfinished chunk is never classified
as corrupt. This compares recovery outcomes for one message and leaves
the cost of individual operations in each implementation independent.

### Native render and dependency measurements

The Linux viewer job uses six valid fictional drawings from
`conformance/valid`. Run the same check with the viewer's Python
dependencies, CairoSVG, GNU timeout and util-linux installed.

```sh
cargo build --locked --manifest-path app/core/Cargo.toml --example render_cli
python3 conformance/security/check_render_resources.py
```

Each drawing goes through three separate processes. The debug Rust CLI
writes SVG, CairoSVG rasterizes that file, and the Python reference draws
the same card directly with Cairo. The check compares both PNG header
dimensions with the checked-in image. Existing tests cover pixel parity.
The input cap for this set is 1 KiB. Each stage gets 1 GiB of virtual
memory, 20 seconds of CPU time, a 30-second wall timeout with two seconds
to terminate, and a 1 MiB limit per output file. Core dumps are disabled.
Temporary outputs are removed after each comparison. CI logs only the
fixture name, stage, file length, peak resident memory and elapsed time.

| Stage | Largest output, bytes | Peak RSS, KiB | Longest elapsed, seconds |
| --- | ---: | ---: | ---: |
| Rust SVG | 153,206 | 13,064 | 0.129 |
| CairoSVG PNG | 126,719 | 27,616 | 0.524 |
| Python Cairo PNG | 126,803 | 50,112 | 0.612 |

These are independent maxima from one local Linux run. Timing includes
startup and file I/O. Linux `wait4` reports the largest process RSS in
the completed run, so the values cannot be added to obtain concurrent
memory demand. The caps apply to these test processes only. The check
leaves total host cost, browser isolation and device qualification open.

### Browser output with library warnings

The [symbol test](../../web/smoke/v1-symbol-art.spec.js) uses the eight
[fictional v1 drawings and 24 fallback cases](../../conformance/app/v1-symbols.md).
It measures the bytes returned to the host by the packaged decoder
(`scribe_doc`), export renderer (`scribe_view`) and interactive renderer
(`scribe_app_view`). Each result includes the four-byte length and UTF-8
JSON body. The interactive renderer draws the local basemap. The test
checks its tile plan and GPX waypoints against the original and requires
the original SVG to return after each series of warnings.

| Warnings | Cases | Largest document | Largest export response | Largest interactive response | Largest SVG in interactive response |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 8 | 1,188 | 18,258 | 146,938 | 143,904 |
| 1 | 16 | 1,280 | 30,235 | 158,915 | 155,763 |
| 2 | 8 | 1,360 | 40,966 | 169,646 | 166,401 |

These are observed byte counts from one local run. The last column
measures the decoded SVG in UTF-8. The response already contains the
escaped SVG. Pages returned 1,152,000 bytes of RGBA per 900 × 320 frame
in Chromium. These measurements exclude JavaScript heap, graphics
allocations and additional copies. They establish no general IPC limit.

### Browser document renderers

The packaged viewer and Pages preview each link with a 512 MiB WebAssembly
linear memory maximum. This allows room for the Pages 32 MiB SVG admission
limit, 64 MiB RGBA surfaces, intermediate renderer storage and copies. A
large document can still exhaust the instance. After a synchronous WASM
trap, the host refuses further top-level calls to that instance and asks
the user to reload. Normal document errors allow a retry. The guard does
not wrap methods on previously returned frame or writer objects.

After building Pages, run `node conformance/security/check_render_memory.mjs`.
The test renders the six published examples and three chart cards in
sequence. It reports the packaged app's SVG byte length, the Pages RGBA
byte length, file preview transfer size and both linear memory sizes after
each card. A local run without wasm-opt reached 43,057,152 bytes in the
viewer and 120,717,312 bytes in Pages, both on the hero example. The
largest combined file preview was 627,867 bytes on the ham example.
These are observed sizes for that order and build.
The linear memory counts include reserved allocator space. CI then grows
each finished test instance to 8,192 pages and requires the next 64 KiB
page to fail.

This ceiling applies per instance. JavaScript buffers, browser graphics,
other instances and native code have separate costs.

### Incoming drawing previews in the Pages editor

The [editor](../../web/app.js) uses a [disposable worker](../../web/file-preview-worker.mjs)
for file selection, drops, native file handoff, QR scans and opening a
received FM bulletin. The worker decodes the drawing, checks edit admission,
renders the initial page and computes the inspection table. For a design
bundle it first unpacks the archive and applies the same station cleanup as
Share. The editor keeps the current session until the result passes host
checks. A newer open, a replacement document or an edit cancels pending
work. A timeout or worker error leaves the current drawing available and
the next open starts a fresh worker.

The [transfer checks](../../web/file-preview.mjs) allow one copy of the
selected input range up to 4 MiB for a drawing or 35 MiB for a bundle.
The [archive reader](../../app/web/card-bundle.mjs) allows up to eight
members of at most 4 MiB each after decompression. The UTF-8 document,
view and inspection JSON share a 64 MiB response limit. For a bundle the
cleaned card and filtered metadata (library fields and `shared_by`) also
count towards this total, with a 4 MiB limit each. The worker keeps the
original archive and thumbnail out of the response.

The response budget allows room for the existing 32 MiB SVG limit plus
JSON escaping and metadata. The worker checks each string before encoding
it. The editor rechecks the total before parsing any buffer. A larger result
is refused even if the drawing met its input limits. The worker also
returns a boolean admission flag or a fixed error code.

The 30-second timer covers worker startup through response delivery.
The editor checks elapsed time on delivery in case the timer ran late.
The host terminates the worker on success, error, cancellation or timeout.
Browser scheduling can delay termination. The worker instantiates the
editor’s compiled WASM module with separate memory. Where the browser
cannot clone the module, the worker loads the bundled binary under the
same deadline. The 512 MiB linear memory limit applies to each instance.
It does not cover the JavaScript heap, the sum of both instances or
browser graphics. Output strings are already materialized inside the
worker before transfer checks.

The [browser checks](../../web/smoke/file-preview.spec.js) cover the exact
transfer limit and one excess byte, a stalled worker, a superseded open,
retry, and agreement with the existing renderer on a signed drawing and
a chart. The [QR test](../../web/smoke/send-choices.spec.js) exercises
capture with a simulated stream. The
[bundle tests](../../web/smoke/card-bundle.spec.js) check station cleanup,
attribution, failed imports and desktop handoff. The
[FM test](../../web/smoke/to-me.spec.js) checks that opening a bulletin
preserves its single history entry. The memory check above reports the
combined transfer size for each ordinary example. The [Android WebView
check](../../web/smoke/android-card-controls.mjs) opens a small bundle in
the installed debug APK and logs elapsed time including UI assertions.
The 15-minute CI step limit includes emulator startup and all WebView tests.

The timer starts after input reading or capture. FM assembly and initial
receipt validation, host JSON parsing, session construction, reference
checks, DOM painting and later renders still use the UI thread. Other
receipt paths and the separate app/web viewer need independent qualification.
The editor shares its code with Tauri. Device memory and timer behaviour
still need measurement on each target.

### Browser FM worker

The [browser modem](../../app/fm-browser/README.md) has an 8 MiB linear
memory maximum. The viewer workflow runs
`node conformance/security/check_listen_activity.mjs` on the packaged binary.
It measures memory after a simulated bulletin with two modem instances in
one module, then checks that a fresh module permits growth to the cap and
refuses the next 64 KiB page. Each listening worker uses one modem.

The audio worklet holds one partial block and permits four transferred
blocks. Each owns exactly 1,440 mono 16-bit samples. That bounds the four
blocks in transit to 11,520 bytes and the five audio buffers together to
14,400 bytes. For each block the worker can send up to 64 observations,
one decoded frame of up to 170 payload bytes and one returned buffer.
The main thread checks the buffer size and available credit on both legs.

The browser tests cover a stalled receiver, recovery of a credit, startup
and audio timeouts, disconnection and retry. The watchdog starts after
microphone access, allows 30 seconds for startup and renews a 15-second
deadline only on a returned audio block. Timer delivery depends on the
browser event loop. These limits do not bound JavaScript heap usage,
Web Audio internals, the main-thread card renderer or native receivers.

Remaining qualification includes dedicated isolated cargo-fuzz and
Atheris jobs, cross-runtime measurements of dependency and output work,
and per-host memory, watchdog and IPC evidence. Keep the release gate
open until those results and maintainer review are recorded.
