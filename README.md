# SCRIBE + QUILL

**Send the instructions, not the image.**

![SCRIBE showcase: mapping, forms, custom art, multimedia, schematics, dimensional drawings, charts, QSL cards, and shared board replay costs](docs/media/readme-v2/front-art/showcase.png)

**The entire showcase is a SCRIBE drawing.** [Download the editable showcase (.sbrd, 19,948 B)](docs/media/readme-v2/front-art/showcase.sbrd?raw=1) · [Full-resolution PNG (4640 × 3040)](docs/media/readme-v2/front-art/showcase-4x.png). The gallery tile labels show the native file sizes of the example documents. The shared board inset counts stream and request bytes in an [offline replay](docs/research/shared-board/README.md), not airtime or on-air performance. The 304 B map tile shows the standalone route card. Its Natural Earth basemap is supplied by the viewer, not included in those bytes. [Map credits](docs/wiki/About.md).

SCRIBE is an open, compact document format for links where bytes matter. Instead of sending every pixel, it can send the instructions to draw a map, recover the values in a form, render a schematic, or replay an animation. QUILL is the companion weak-signal modem, radio mode, and traffic controller. It carries bytes without needing to know what those bytes represent. You can open, edit, save, or pass a `.sbrd` file around without QUILL or a radio.

**Pre-alpha.** The apps and file modem are for local use, replay, and interoperability testing. The V1 format is not frozen; the QUILL PHY, real-time behavior, and deployment are not qualified. See the [roadmap](ROADMAP.md) and [current protocol draft](https://github.com/mattdrum/Scribe/pull/64).

[QUILL HF250 receiver and station guide](docs/wiki/QUILL.md) covers the signal, worked frame, interoperability vectors and conducted bench procedure.

### One card, many kinds of data

![SCRIBE hero QSL card with an exercise route, crystal-radio schematic, chart, and contact table](samples/hero/hero.png)

**1,014 bytes** for the [editable hero card (.sbrd)](samples/hero/hero.sbrd?raw=1), including **155 B for the map overlay** (framed drawing and waypoint/route records). The map isn’t transmitted. Only the overlay (markers, routes, labels and the map view) goes over the air; the receiving editor draws the basemap from its local cache, or online if available. This example uses offline Natural Earth data and the gallery’s fictional exercise route. [Assembly source](samples/hero/hero.asm) · [Map credits](docs/wiki/About.md).

Real-world images redrawn as SCRIBE cards are in the [conversions gallery](samples/conversions/).

## How much data?

<!-- readme-cost-summary:start -->
| Example | SCRIBE bytes | Smallest comparable alternate | Size ratio | Modeled airtime saved |
|---|---:|---:|---:|---:|
| [QSL / picture card](#qsl) | 331 B | 14,972 B (WebP) | 45× smaller | 93.9 s saved |
| [ICS 213 / structured form](#ics213) | 205 B | 516 B (Winlink ICS-213 (Pat gzip)) | 2.52× smaller | 32.1 s slower |
| [Map / route and markers](#route) | 304 B | 45,527 B (PNG screenshot) | 150× smaller | 6.7 min saved |
| [Schematic / reusable symbols](#schematic) | 370 B | 24,495 B (PNG) | 66× smaller | 2.8 min saved |
| [Dimensioned Yagi drawing](#dimensions) | 571 B | 31,679 B (PNG) | 55× smaller | 3.4 min saved |
| [3D satellite model](#model-3d) | 175 B | 9,886 B (PNG) | 56× smaller | 61.6 s saved |
| [Chart / check-ins by hour](#chart) | 212 B | 11,030 B (PNG) | 52× smaller | 73.1 s saved |
| [Audio / receiver-synthesized cue](#audio) | 278 B | 96 B (Standard MIDI file) | 2.9× larger | 54.9 s slower |
| [Chat / plain text](#chat) | 134 B | 42 B (Plain ASCII) | 3.19× larger | 36.8 s slower |
| [Signed receipt / demonstration key](#signed) | 294 B | 17,643 B (PNG + Ed25519) | 60× smaller | 2.0 min saved |
| [Animated radar / keyframes](#animation) | 261 B | 34,062 B (MP4) | 131× smaller | 4.7 min saved |
| [Simplex QSO](#simplex) | 837 B | 808 B (Winlink exchange (LZHUF)) | 1.04× larger | 3.0 min slower |
| [Directed net](#net) | 659 B | 781 B (Winlink exchange (LZHUF)) | 1.19× smaller | 3.0 min slower |
| [Form fill and reply](#form-reply) | 400 B | 952 B (Winlink exchange (Pat gzip)) | 2.38× smaller | 64.9 s slower |
| [Map and position report](#position-report) | 430 B | 363 B (Winlink exchange (LZHUF)) | 1.18× larger | 89.5 s slower |

SCRIBE byte counts are on disk; airtime excludes the 8-byte file marker per object. Airtime is modeled, not measured on air: QUILL HF compact DATA vs. alternate file bodies at an assumed 100 B/s VARA HF. The alternate is the smallest comparable candidate in each row; the columns do not compare reception at equal SNR. See [methods and limitations](docs/review/README_COSTS.md).
<!-- readme-cost-summary:end -->

The figures compare actual generated files, not theoretical compression ratios. Airtime is a model, not a field result. The smallest comparable baseline is not necessarily the one that airs fastest. [Settings, rates, and exclusions](docs/review/README_COSTS.md).

## <img src="docs/media/readme-v2/branding/scribe.png" width="30" height="30" alt="SCRIBE"> SCRIBE

**The document format and the apps.** A SCRIBE file can combine editable text, shapes, typed records, vector symbols, map features, charts, diagrams, 3D objects, or animation and audio instructions. It suits a pocket-size contact card or a composite report with a route, a table, and a schematic. The ham-radio use case drove the size constraints, but the file does not assume an amateur band, a specific radio, or even an RF link.

### Where it earns its bytes

- **Field operations and drills:** send a route, markers, and a form whose values a receiver can read and, where supported, edit. A receiver can draw a route over its offline basemap without receiving the map imagery.
- **Amateur radio:** confirm a QSO, preserve log fields, share an antenna sketch, or pass a compact station bulletin. If a contact card only needs a few fields, an existing template can do the layout work.
- **Engineering and education:** describe a schematic, carry the labels on a dimensioned drawing, or share a model or animated demonstration without locking the content to one screenshot.
- **Infrastructure-light links:** keep content and the link independent. Send the same file over a local file share, an existing data transport, or a future QUILL profile.

### Design principles

1. **Preserve meaning.** A vector path, route, table, or field value is not just a screenshot. An app must say what it can preserve, display, edit, export, and transmit independently. A preview or export that omits something must not look complete.
2. **Pay only for what's new.** Reuse a known symbol, font, or template when both ends have it. Nonlocal semantic resources need an exact match; older or offline receivers need an honest fallback. Receiver-side map tiles are separate from the message.
3. **Expect damage and unfamiliar features.** Chunk CRCs detect corruption, and receive limits bound work. Readable independent content should survive a bad chunk or unsupported region where boundaries permit. Signature validity is separate from trust or authority; it does not encrypt content.
4. **Keep the format separate from app conveniences.** Saving a wire document does not send local notes, download map tiles, or key a radio. Operations still under review are marked as such.

The [format reference](docs/wiki/Format-Reference.md) points to the [baseline wire spec](spec/scribe-1.0.md), [allocation registry](spec/registry.md), and [ADRs](docs/adr/README.md). The 8-byte file magic is included in displayed file sizes but is not sent in the modeled QUILL stream. [Download the SCRIBE icon source](docs/media/readme-v2/branding/scribe.sbrd?raw=1).

<!-- readme-templates:start -->
## Templates

A template is a reusable card layout with its own artwork, labels and space for your details. If both stations have the matching Starter Pack, you send a reference and the filled-in values, not the drawing or its pixels. Send the filled file when the other station doesn’t have the layout.

| | |
|---|---|
| <img src="docs/media/readme-templates/holiday-l.png" width="420" alt="Holiday"><br><strong>Holiday</strong> · Seasonal artwork and a personal greeting.<br>[**118 B stream**](docs/media/readme-templates/holiday-l.ref.sbrd?raw=1) · [984 B filled file](docs/media/readme-templates/holiday-l.sbrd?raw=1) | <img src="docs/media/readme-templates/classic-l.png" width="420" alt="Classic QSL"><br><strong>Classic QSL</strong> · Parchment, a station profile and the contact details.<br>[**243 B stream**](docs/media/readme-templates/classic-l.ref.sbrd?raw=1) · [838 B filled file](docs/media/readme-templates/classic-l.sbrd?raw=1) |
| <img src="docs/media/readme-templates/pota-l.png" width="420" alt="Parks on the Air"><br><strong>Parks on the Air</strong> · A park reference and badge frame the contact.<br>[**262 B stream**](docs/media/readme-templates/pota-l.ref.sbrd?raw=1) · [1,322 B filled file](docs/media/readme-templates/pota-l.sbrd?raw=1) | <img src="docs/media/readme-templates/dx-l.png" width="420" alt="DX contact"><br><strong>DX contact</strong> · Entity, grid and QSL route alongside the signal report.<br>[**258 B stream**](docs/media/readme-templates/dx-l.ref.sbrd?raw=1) · [1,359 B filled file](docs/media/readme-templates/dx-l.sbrd?raw=1) |
| <img src="docs/media/readme-templates/sat-l.png" width="420" alt="Satellite"><br><strong>Satellite</strong> · Uplink, downlink and the pass details in one card.<br>[**160 B stream**](docs/media/readme-templates/sat-l.ref.sbrd?raw=1) · [964 B filled file](docs/media/readme-templates/sat-l.sbrd?raw=1) | <img src="docs/media/readme-templates/contest-l.png" width="420" alt="Contest"><br><strong>Contest</strong> · An exchange and a compact contact table.<br>[**250 B stream**](docs/media/readme-templates/contest-l.ref.sbrd?raw=1) · [843 B filled file](docs/media/readme-templates/contest-l.sbrd?raw=1) |
| <img src="docs/media/readme-templates/eyeball-l.png" width="420" alt="Eyeball QSO"><br><strong>Eyeball QSO</strong> · A convention keepsake from Newington, CT.<br>[**185 B stream**](docs/media/readme-templates/eyeball-l.ref.sbrd?raw=1) · [831 B filled file](docs/media/readme-templates/eyeball-l.sbrd?raw=1) | <img src="docs/media/readme-templates/ft8-l.png" width="420" alt="FT8"><br><strong>FT8</strong> · A digital contact log with frequency and reports.<br>[**212 B stream**](docs/media/readme-templates/ft8-l.ref.sbrd?raw=1) · [851 B filled file](docs/media/readme-templates/ft8-l.sbrd?raw=1) |

Stream sizes are measured SCRIBE payloads, excluding the eight-byte file signature and radio overhead. The reference downloads include the file signature so they open as .sbrd files.

### Same template, your style

All six cards below use the same Classic QSL layout and contact. Only the theme or accent changes.

| | | |
|---|---|---|
| <img src="docs/media/readme-templates/classic-l.png" width="280" alt="Parchment"><br><strong>Parchment</strong><br>[243 B stream](docs/media/readme-templates/classic-l.ref.sbrd?raw=1) (+0 B)<br>[Filled .sbrd](docs/media/readme-templates/classic-l.sbrd?raw=1) | <img src="docs/media/readme-templates/classic-l-nautical.png" width="280" alt="Nautical"><br><strong>Nautical</strong><br>[244 B stream](docs/media/readme-templates/classic-l-nautical.ref.sbrd?raw=1) (+1 B)<br>[Filled .sbrd](docs/media/readme-templates/classic-l-nautical.sbrd?raw=1) | <img src="docs/media/readme-templates/classic-l-christmas.png" width="280" alt="Christmas"><br><strong>Christmas</strong><br>[244 B stream](docs/media/readme-templates/classic-l-christmas.ref.sbrd?raw=1) (+1 B)<br>[Filled .sbrd](docs/media/readme-templates/classic-l-christmas.sbrd?raw=1) |
| <img src="docs/media/readme-templates/classic-l-park.png" width="280" alt="Park"><br><strong>Park</strong><br>[244 B stream](docs/media/readme-templates/classic-l-park.ref.sbrd?raw=1) (+1 B)<br>[Filled .sbrd](docs/media/readme-templates/classic-l-park.sbrd?raw=1) | <img src="docs/media/readme-templates/classic-l-dark.png" width="280" alt="Dark"><br><strong>Dark</strong><br>[244 B stream](docs/media/readme-templates/classic-l-dark.ref.sbrd?raw=1) (+1 B)<br>[Filled .sbrd](docs/media/readme-templates/classic-l-dark.sbrd?raw=1) | <img src="docs/media/readme-templates/classic-l-accent.png" width="280" alt="Parchment + accent"><br><strong>Parchment + accent</strong><br>[248 B stream](docs/media/readme-templates/classic-l-accent.ref.sbrd?raw=1) (+5 B)<br>[Filled .sbrd](docs/media/readme-templates/classic-l-accent.sbrd?raw=1) |

A whole theme is +1 B today (+0 B for the default). Independent border, font and logo switches and the logo slot (ADR 0013 style ID, switch block and slot 171) aren’t on the wire yet. Night Field is the app’s look, not a card theme.

### Make your own

Draw a layout, add numbered fields and share the exact layout with the other station. The [step-by-step guide](docs/media/readme-templates/README.md) shows how to build, share and fill it with the current tools.

| Custom template | Filled file | Stream with shared layout |
|---|---:|---:|
| <img src="docs/media/readme-templates/field-day-log.png" width="288" alt="Field Day contact log"><br>[Field Day contact log](docs/media/readme-templates/field-day-log.sbrd?raw=1) · [Layout](docs/media/readme-templates/field-day-log.template.sbrd?raw=1) · [Values](docs/media/readme-templates/field-day-log.values.sbrd?raw=1) | 373 B | 44 B |
| <img src="docs/media/readme-templates/weather-report.png" width="288" alt="Weather spotter report"><br>[Weather spotter report](docs/media/readme-templates/weather-report.sbrd?raw=1) · [Layout](docs/media/readme-templates/weather-report.template.sbrd?raw=1) · [Values](docs/media/readme-templates/weather-report.values.sbrd?raw=1) | 369 B | 48 B |
| <img src="docs/media/readme-templates/net-check-in.png" width="288" alt="Net check-in sheet"><br>[Net check-in sheet](docs/media/readme-templates/net-check-in.sbrd?raw=1) · [Layout](docs/media/readme-templates/net-check-in.template.sbrd?raw=1) · [Values](docs/media/readme-templates/net-check-in.values.sbrd?raw=1) | 373 B | 41 B |

The custom layouts use local IDs, not new built-in template IDs. The stream figures omit the one-time layout delivery.
<!-- readme-templates:end -->

## <img src="docs/media/readme-v2/branding/quill.png" width="30" height="30" alt="QUILL"> QUILL

**The modem, mode, and traffic controller.** QUILL moves application bytes and handles link concerns: turning bits into a waveform, acquiring and recovering a frame, sharing the channel, and deciding whose turn comes next. It does not render SCRIBE or choose which form fields to send.

There are two intended HF use patterns: shared net traffic, with a chair, hand-raises, and a schedule; and open-dial peer traffic, with bandwidth negotiated for the link. The offline modem can replay WAV/IQ data and exercise framing and recovery, but that is not evidence of real-time or on-air performance. The airtime illustrations use the [compact DATA model](quill/PAYLOAD.md) rather than extrapolating the [F4 waveform experiments](quill/REPORT.md). [File-modem evidence](quill/modem/M2.md), [net design notes](quill/research/NET_DESIGN.md), and the [protocol guide](docs/wiki/QUILL.md) separate measured work from proposals. VHF remains unqualified, and the existing FM/Rattlegram path is separate from QUILL.

The exchanges below are readable application examples, not serialized modem control traffic or an operating procedure. They don't claim to implement the beacon/hand-raise state machine or count unmeasured ACK, scheduling, link setup, or retry delays. [Download the QUILL icon source](docs/media/readme-v2/branding/quill.sbrd?raw=1).

## Gallery

Each illustration is rendered from a committed SCRIBE document. In exchanges, the illustration is a separate review view; the cost counts the individual messages, not that view. All operational identities below are fictional except the public reference station W1AW.

<!-- readme-v2:gallery:start -->

<a name="qsl"></a>
### QSL / picture card

A vector-rendered contact card with the same lettering and artwork used in the image comparisons.

<img src="docs/media/readme-v2/qsl.png" alt="QSL / picture card" width="550">

[Download `.sbrd`](docs/media/readme-v2/qsl.sbrd?raw=1)

<!-- readme-cost-detail-qsl:start -->
**331 B SCRIBE on disk (323 B stream) · ≈55.8 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| JPEG | 35,745 B | 6.0 min (VARA HF model); 7.4 min (PACTOR 3 model) | 108× smaller | 640×360, quality 82, 4:4:4. |
| WebP | 14,972 B | 2.5 min (VARA HF model); 3.1 min (PACTOR 3 model) | 45× smaller | 640×360, quality 80, method 4. |
| Robot 36 | not a byte stream | 36.0 s (analog SSTV) | different capability | Same composition fitted to 320×240; lower resolution, not a byte stream. |
| Martin M1 | not a byte stream | 114.0 s (analog SSTV) | different capability | Same composition fitted to 320×256; lower resolution, not a byte stream. |
<!-- readme-cost-detail-qsl:end -->

<a name="ics213"></a>
### ICS 213 / structured form

The fields are carried as a revision-1 form record. The viewer draws the form from its installed schema.

<img src="docs/media/readme-v2/ics213.png" alt="ICS 213 / structured form" width="550">

[Download `.sbrd`](docs/media/readme-v2/ics213.sbrd?raw=1)

<!-- readme-cost-detail-ics213:start -->
**205 B SCRIBE on disk (197 B stream) · ≈37.2 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| ICS-213 XML fields | 614 B | 6.1 s (VARA HF model); 7.7 s (PACTOR 3 model) | 3× smaller | Same fields; cached Winlink template assumed. Full message also shown below. |
| Winlink ICS-213 (raw B2F) | 987 B | 9.9 s (VARA HF upper estimate); 12.3 s (PACTOR 3 model) | 4.81× smaller | Uncompressed reference; not what normal Winlink forwards.  |
| Winlink ICS-213 (Pat gzip) | 516 B | 5.2 s (VARA HF model); 6.5 s (PACTOR 3 model) | 2.52× smaller | Pat-to-Pat negotiated gzip extension; core Winlink normally uses LZHUF.  |
| Winlink ICS-213 (LZHUF) | 538 B | 5.4 s (VARA HF model); 6.7 s (PACTOR 3 model) | 2.62× smaller | Offline B2F compression, no session wrapper.  |
| PDF | 16,173 B | 2.7 min (VARA HF model); 3.4 min (PACTOR 3 model) | 79× smaller | Same-form vector pdf, matching layout and values. |
<!-- readme-cost-detail-ics213:end -->

<a name="route"></a>
### Map / route and markers

A route, three waypoints, a grid and a scale. The Natural Earth basemap is local to the receiver.

<img src="docs/media/readme-v2/route.png" alt="Map / route and markers" width="550">

[Download `.sbrd`](docs/media/readme-v2/route.sbrd?raw=1)

<!-- readme-cost-detail-route:start -->
**304 B SCRIBE on disk (296 B stream) · ≈55.8 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| PNG screenshot | 45,527 B | 7.6 min (VARA HF model); 9.5 min (PACTOR 3 model) | 150× smaller | Same 640×392 map, route and markers. Bundled layers only. |
| APRS position | 55 B | 0.7 s (1200 bit/s AX.25 FM) | different capability | One point only, no route, drawing or map framing; two flags and a 0.30 s key-up assumption. |
<!-- readme-cost-detail-route:end -->

<a name="schematic"></a>
### Schematic / reusable symbols

Drawn from reusable circuit symbols and wire geometry, with component labels.

<img src="docs/media/readme-v2/schematic.png" alt="Schematic / reusable symbols" width="550">

[Download `.sbrd`](docs/media/readme-v2/schematic.sbrd?raw=1)

<!-- readme-cost-detail-schematic:start -->
**370 B SCRIBE on disk (362 B stream) · ≈74.5 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| PNG | 24,495 B | 4.1 min (VARA HF model); 5.1 min (PACTOR 3 model) | 66× smaller | Same 715×349 drawing. No editable circuit semantics assumed. |
| SVG | 54,083 B | 9.0 min (VARA HF model); 11.3 min (PACTOR 3 model) | 146× smaller | Same vector view. No editable circuit semantics assumed. |
<!-- readme-cost-detail-schematic:end -->

<a name="dimensions"></a>
### Dimensioned drawing

A Yagi plan with dimensions calculated from its geometry rather than carried as a screenshot.

<img src="docs/media/readme-v2/dimensions.png" alt="Dimensioned drawing" width="550">

[Download `.sbrd`](docs/media/readme-v2/dimensions.sbrd?raw=1) · [Full-size render](docs/media/readme-v2/dimensions.png?raw=1)

<!-- readme-cost-detail-dimensions:start -->
**571 B SCRIBE on disk (563 B stream) · ≈111.7 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| PNG | 31,679 B | 5.3 min (VARA HF model); 6.6 min (PACTOR 3 model) | 55× smaller | Same 860×640 drawing. Dimensions are baked labels, not recomputed from geometry. |
| SVG | 79,176 B | 13.2 min (VARA HF model); 16.5 min (PACTOR 3 model) | 139× smaller | Same vector view. Dimensions are baked labels, not recomputed from geometry. |
<!-- readme-cost-detail-dimensions:end -->

<a name="model-3d"></a>
### 3D satellite model

SCRIBE carries the model and camera settings. The viewer renders the shaded projection shown here.

<img src="docs/media/readme-v2/model-3d.png" alt="3D satellite model" width="550">

[Download `.sbrd`](docs/media/readme-v2/model-3d.sbrd?raw=1) · [Full-size render](docs/media/readme-v2/model-3d.png?raw=1)

<!-- readme-cost-detail-model-3d:start -->
**175 B SCRIBE on disk (167 B stream) · ≈37.2 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| PNG | 9,886 B | 98.9 s (VARA HF model); 2.1 min (PACTOR 3 model) | 56× smaller | Same 320×280 drawing. The same camera view, not editable 3D geometry. |
| SVG | 10,103 B | 101.0 s (VARA HF model); 2.1 min (PACTOR 3 model) | 58× smaller | Same vector view. The same camera view, not editable 3D geometry. |
<!-- readme-cost-detail-model-3d:end -->

<a name="chart"></a>
### Chart / net check-ins

Check-ins by hour plotted from a dataset carried inside the card. A receiver can recover the underlying values.

<img src="docs/media/readme-v2/chart.png" alt="Chart / net check-ins" width="550">

[Download `.sbrd`](docs/media/readme-v2/chart.sbrd?raw=1) · [Full-size render](docs/media/readme-v2/chart.png?raw=1)

<!-- readme-cost-detail-chart:start -->
**212 B SCRIBE on disk (204 B stream) · ≈37.2 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| PNG | 11,030 B | 110.3 s (VARA HF model); 2.3 min (PACTOR 3 model) | 52× smaller | Same 560×320 drawing. The same chart view, not the underlying structured dataset. |
| SVG | 13,364 B | 2.2 min (VARA HF model); 2.8 min (PACTOR 3 model) | 63× smaller | Same vector view. The same chart view, not the underlying structured dataset. |
| CSV values only | 49 B | 0.5 s (VARA HF model); 0.6 s (PACTOR 3 model) | different capability | Same numbers and labels; requires a separate chart tool and style. |
<!-- readme-cost-detail-chart:end -->

<a name="audio"></a>
### Audio / receiver-synthesized cue

Six note events and an instrument number describe the cue. The receiver synthesizes the audio; there are no audio samples in the SCRIBE file.

<img src="docs/media/readme-v2/audio.png" alt="Audio / receiver-synthesized cue" width="550">

[Download `.sbrd`](docs/media/readme-v2/audio.sbrd?raw=1) · [Full-size render](docs/media/readme-v2/audio.png?raw=1) · [Listen to the rendered WAV](docs/media/readme-v2/audio.wav?raw=1) · [Download the MIDI score](docs/media/readme-v2/audio.mid?raw=1)

<!-- readme-cost-detail-audio:start -->
**278 B SCRIBE on disk (270 B stream) · ≈55.8 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| WAV audio | 119,116 B | 19.9 min (VARA HF model); 24.8 min (PACTOR 3 model) | 428× smaller | Exact receiver-synthesized cue (2.70 s, 22050 Hz, mono 16-bit PCM); no accompanying card art. |
| Standard MIDI file | 96 B | 1.0 s (VARA HF model); 1.2 s (PACTOR 3 model) | 2.9× larger | Same score and program; sound depends on synth and there is no card art. |
<!-- readme-cost-detail-audio:end -->

<a name="chat"></a>
### Chat / plain text

The full text is only one line. Plain ASCII is more compact if you do not need a card.

<img src="docs/media/readme-v2/chat.png" alt="Chat / plain text" width="550">

[Download `.sbrd`](docs/media/readme-v2/chat.sbrd?raw=1)

<!-- readme-cost-detail-chat:start -->
**134 B SCRIBE on disk (126 B stream) · ≈37.2 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| Plain ASCII | 42 B | 0.4 s (VARA HF model); 0.5 s (PACTOR 3 model) | 3.19× larger | Same message text; no card layout or message structure. |
| gzip ASCII | 62 B | 0.6 s (VARA HF model); 0.8 s (PACTOR 3 model) | 2.16× larger | gzip level 6, no filename or timestamp. |
| zstd ASCII | 51 B | 0.5 s (VARA HF model); 0.6 s (PACTOR 3 model) | 2.63× larger | zstd level 3, no dictionary. |
<!-- readme-cost-detail-chat:end -->

<a name="signed"></a>
### Signed receipt / demonstration key

An offline fixture signed with the published test key. A signature is neither encryption nor authority.

<img src="docs/media/readme-v2/signed.png" alt="Signed receipt / demonstration key" width="550">

[Download `.sbrd`](docs/media/readme-v2/signed.sbrd?raw=1)

<!-- readme-cost-detail-signed:start -->
**294 B SCRIBE on disk (286 B stream) · ≈55.8 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| PNG + Ed25519 | 17,643 B | 2.9 min (VARA HF model); 3.7 min (PACTOR 3 model) | 60× smaller | Same visible receipt with a real detached 32 B public key and 64 B test signature; no trust claim. |
<!-- readme-cost-detail-signed:end -->

<a name="animation"></a>
### Animated radar / keyframes

Each frame is generated from the original SCRIBE timeline, not from a pre-rendered video.

<img src="docs/media/readme-v2/animation.gif" alt="Animated radar / keyframes" width="550">

[Download `.sbrd`](docs/media/readme-v2/animation.sbrd?raw=1) · [Static PNG fallback](docs/media/readme-v2/animation.png)

<!-- readme-cost-detail-animation:start -->
**261 B SCRIBE on disk (253 B stream) · ≈55.8 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| GIF | 52,477 B | 8.7 min (VARA HF model); 10.9 min (PACTOR 3 model) | 201× smaller | Same 640×360 native frames, 8 fps nominal, 4 s; Shared 48-color palette, frame deltas, no audio. |
| MP4 | 34,062 B | 5.7 min (VARA HF model); 7.1 min (PACTOR 3 model) | 131× smaller | Same 640×360, 8 fps, 4 s; H.264 CRF 23, 4:2:0, no audio. |
<!-- readme-cost-detail-animation:end -->

<a name="simplex"></a>
### Simplex QSO

A short CQ, reply, signal report, QSL and 73.

<img src="docs/media/readme-v2/simplex.png" alt="Simplex QSO" width="550">

[Download the illustrated view](docs/media/readme-v2/simplex-view.sbrd?raw=1) · On-air model inputs in order: [1](docs/media/readme-v2/simplex-01.sbrd?raw=1) · [2](docs/media/readme-v2/simplex-02.sbrd?raw=1) · [3](docs/media/readme-v2/simplex-03.sbrd?raw=1) · [4](docs/media/readme-v2/simplex-04.sbrd?raw=1) · [5](docs/media/readme-v2/simplex-05.sbrd?raw=1).

<!-- readme-cost-detail-simplex:start -->
**837 B SCRIBE on disk (797 B stream) · ≈3.1 min QUILL HF DATA.** All 5 carried objects; 917 B including DATA-frame overhead, before padding and ACKs.

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| Winlink exchange (raw B2F) | 908 B | 9.1 s (VARA HF upper estimate); 11.3 s (PACTOR 3 model) | 1.08× smaller | Uncompressed reference; not what normal Winlink forwards. 5 message legs; does not reproduce live net scheduling. |
| Winlink exchange (Pat gzip) | 852 B | 8.5 s (VARA HF model); 10.7 s (PACTOR 3 model) | 1.02× smaller | Pat-to-Pat negotiated gzip extension; core Winlink normally uses LZHUF. 5 message legs; does not reproduce live net scheduling. |
| Winlink exchange (LZHUF) | 808 B | 8.1 s (VARA HF model); 10.1 s (PACTOR 3 model) | 1.04× larger | Offline B2F compression, no session wrapper. 5 message legs; does not reproduce live net scheduling. |
| Voice relay | not a byte stream | 52.0 s (SSB voice model) | different capability | 96 spoken units, 5 turns; 265 B of reference transcript, not sent as bytes. |
<!-- readme-cost-detail-simplex:end -->

<a name="net"></a>
### Directed net

A chair opens the net, accepts a hand-raise, requests the report, and acknowledges it.

<img src="docs/media/readme-v2/net.png" alt="Directed net" width="550">

[Download the illustrated view](docs/media/readme-v2/net-view.sbrd?raw=1) · On-air model inputs in order: [1](docs/media/readme-v2/net-01.sbrd?raw=1) · [2](docs/media/readme-v2/net-02.sbrd?raw=1) · [3](docs/media/readme-v2/net-03.sbrd?raw=1) · [4](docs/media/readme-v2/net-04.sbrd?raw=1) · [5](docs/media/readme-v2/net-05.sbrd?raw=1).

<!-- readme-cost-detail-net:start -->
**659 B SCRIBE on disk (619 B stream) · ≈3.1 min QUILL HF DATA.** All 5 carried objects; 739 B including DATA-frame overhead, before padding and ACKs.

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| Winlink exchange (raw B2F) | 869 B | 8.7 s (VARA HF upper estimate); 10.9 s (PACTOR 3 model) | 1.32× smaller | Uncompressed reference; not what normal Winlink forwards. 5 message legs; does not reproduce live net scheduling. |
| Winlink exchange (Pat gzip) | 824 B | 8.2 s (VARA HF model); 10.3 s (PACTOR 3 model) | 1.25× smaller | Pat-to-Pat negotiated gzip extension; core Winlink normally uses LZHUF. 5 message legs; does not reproduce live net scheduling. |
| Winlink exchange (LZHUF) | 781 B | 7.8 s (VARA HF model); 9.8 s (PACTOR 3 model) | 1.19× smaller | Offline B2F compression, no session wrapper. 5 message legs; does not reproduce live net scheduling. |
| Voice relay | not a byte stream | 34.5 s (SSB voice model) | different capability | 61 spoken units, 5 turns; 217 B of reference transcript, not sent as bytes. |
<!-- readme-cost-detail-net:end -->

<a name="form-reply"></a>
### Form fill and reply

An ICS 213 request and the reply record that refers to it, shown together in a separate review card.

<img src="docs/media/readme-v2/form-reply.png" alt="Form fill and reply" width="550">

[Download the illustrated view](docs/media/readme-v2/form-reply-view.sbrd?raw=1) · On-air model inputs in order: [1](docs/media/readme-v2/form-reply-01.sbrd?raw=1) · [2](docs/media/readme-v2/form-reply-02.sbrd?raw=1).

<!-- readme-cost-detail-form-reply:start -->
**400 B SCRIBE on disk (384 B stream) · ≈74.5 s QUILL HF DATA.** All 2 carried objects; 432 B including DATA-frame overhead, before padding and ACKs.

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| Winlink exchange (raw B2F) | 1,742 B | 17.4 s (VARA HF upper estimate); 21.8 s (PACTOR 3 model) | 4.36× smaller | Uncompressed reference; not what normal Winlink forwards. 2 message legs; does not reproduce live net scheduling. |
| Winlink exchange (Pat gzip) | 952 B | 9.5 s (VARA HF model); 11.9 s (PACTOR 3 model) | 2.38× smaller | Pat-to-Pat negotiated gzip extension; core Winlink normally uses LZHUF. 2 message legs; does not reproduce live net scheduling. |
| Winlink exchange (LZHUF) | 987 B | 9.9 s (VARA HF model); 12.3 s (PACTOR 3 model) | 2.47× smaller | Offline B2F compression, no session wrapper. 2 message legs; does not reproduce live net scheduling. |
| Voice relay | not a byte stream | 48.0 s (SSB voice model) | different capability | 94 spoken units, 2 turns; 322 B of reference transcript, not sent as bytes. |
<!-- readme-cost-detail-form-reply:end -->

<a name="position-report"></a>
### Map and position report

The same route goes to net control, which sends an acknowledgment.

<img src="docs/media/readme-v2/position-report.png" alt="Map and position report" width="550">

[Download the illustrated view](docs/media/readme-v2/position-report-view.sbrd?raw=1) · On-air model inputs in order: [1](docs/media/readme-v2/position-report-01.sbrd?raw=1) · [2](docs/media/readme-v2/position-report-02.sbrd?raw=1).

<!-- readme-cost-detail-position-report:start -->
**430 B SCRIBE on disk (414 B stream) · ≈93.1 s QUILL HF DATA.** All 2 carried objects; 474 B including DATA-frame overhead, before padding and ACKs.

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| Winlink exchange (raw B2F) | 416 B | 4.2 s (VARA HF upper estimate); 5.2 s (PACTOR 3 model) | 1.03× larger | Uncompressed reference; not what normal Winlink forwards. 2 message legs; does not reproduce live net scheduling. |
| Winlink exchange (Pat gzip) | 375 B | 3.8 s (VARA HF model); 4.7 s (PACTOR 3 model) | 1.15× larger | Pat-to-Pat negotiated gzip extension; core Winlink normally uses LZHUF. 2 message legs; does not reproduce live net scheduling. |
| Winlink exchange (LZHUF) | 363 B | 3.6 s (VARA HF model); 4.5 s (PACTOR 3 model) | 1.18× larger | Offline B2F compression, no session wrapper. 2 message legs; does not reproduce live net scheduling. |
| Voice relay | not a byte stream | 32.0 s (SSB voice model) | different capability | 62 spoken units, 2 turns; 153 B of reference transcript, not sent as bytes. |
<!-- readme-cost-detail-position-report:end -->
<!-- readme-v2:gallery:end -->

## Try it

- [Build or check an interoperable HF250 receiver](docs/wiki/QUILL.md).

- [Open the browser viewer](https://mattdrum.github.io/Scribe/) and open one of the gallery downloads. The receiver does not need a radio to render the file.
- [Install a pre-alpha Android or desktop test build](app/README.md#installing-the-pre-alpha-test-builds). These are not releases. Check the signer before upgrading an install that holds saved work.
- [Build and run from source](docs/wiki/Getting-Started.md). The [Python CLI](scribe/README.md), [Rust viewer and apps](app/README.md), and [QUILL offline modem](quill/README.md) are separate entry points.

Operational details and compatibility notes are in the [wiki](docs/wiki/Home.md). Start there for app workflows, maps, offline operation, and the file format. [Gallery generation and comparison instructions](docs/review/README_COSTS.md) document the exact reproducible artifacts above.

## Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

**Status:** SCRIBE has not applied to SignPath Foundation yet. Until it is accepted and the signing secrets are configured, the Windows installers are unsigned.

Team roles:

- Authors (trusted to change the source without an additional review): Matthew Drummonds (K4MBD, [@mattdrum](https://github.com/mattdrum))
- Reviewers (review every change proposed by anyone who is not an author): Matthew Drummonds (K4MBD, [@mattdrum](https://github.com/mattdrum))
- Approvers (approve each signing request): Matthew Drummonds (K4MBD, [@mattdrum](https://github.com/mattdrum))

Privacy policy: This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it. Optional online map detail and dictionary update checks contact the chosen map tile host or the project's GitHub repository only when the user asks for them.

## Contributing

Work forward from `main` in a draft PR. Call out what is measured, what is simulated, and what is still a design decision. Wire changes require an ADR, conformance vectors, and a release-notes entry. The unchanged 1,281-case template and input gate protects the alpha byte budget. [Contributing guide](docs/wiki/Contributing.md) · [Roadmap and checkpoints](ROADMAP.md).

[Apache License 2.0](LICENSE) · [About and credits](docs/wiki/About.md)
