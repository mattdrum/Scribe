# Examples

These are the same renders, native files, and measured comparisons as the [repository README](https://github.com/mattdrum/Scribe/blob/main/README.md#gallery). Exchange illustrations show the sequence; the airtime estimate counts its individual messages. The examples are for offline practice.

[Hands-on exercises](Hands-On) · [Card types](Card-Types) · [Exchanges](Exchanges)

## Summary

<!-- wiki-legacy-generated:start -->
<a name="281-overhead-at-a-glance"></a>
<!-- wiki-legacy-generated:end -->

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

SCRIBE byte counts are on disk; airtime excludes the 8-byte file marker per object. Airtime is modeled, not measured on air: QUILL HF compact DATA vs. alternate file bodies at an assumed 100 B/s VARA HF. The alternate is the smallest comparable candidate in each row; the columns do not compare reception at equal SNR. See [methods and limitations](https://github.com/mattdrum/Scribe/blob/main/docs/review/README_COSTS.md).

## Rendered examples and downloads

<!-- wiki-legacy-generated:start -->
<a name="all-samples"></a>
<a name="samples-gallery"></a>
<a name="scribe-sample-gallery"></a>
<!-- wiki-legacy-generated:end -->

<a name="qsl"></a>
### QSL / picture card

<!-- wiki-legacy-generated:start -->
<a name="317-filled-in-cards"></a>
<a name="every-template"></a>
<a name="every-template-with-every-theme"></a>
<a name="every-theme"></a>
<!-- wiki-legacy-generated:end -->

A vector-rendered contact card with the same lettering and artwork used in the image comparisons.

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/qsl.png" alt="QSL / picture card" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/qsl.sbrd?raw=1)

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

<!-- wiki-legacy-generated:start -->
<a name="326-forms-dictionary-4-and-form-records-ext-68"></a>
<a name="field-level"></a>
<a name="ics-forms-the-drawn-gallery-sample-vs-the-same-content-as-a-form-record-ext-68"></a>
<!-- wiki-legacy-generated:end -->

The fields are carried as a revision-1 form record. The viewer draws the form from its installed schema.

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/ics213.png" alt="ICS 213 / structured form" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/ics213.sbrd?raw=1)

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

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/route.png" alt="Map / route and markers" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/route.sbrd?raw=1)

<!-- readme-cost-detail-route:start -->
**304 B SCRIBE on disk (296 B stream) · ≈55.8 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| PNG screenshot | 45,527 B | 7.6 min (VARA HF model); 9.5 min (PACTOR 3 model) | 150× smaller | Same 640×392 map, route and markers. Bundled layers only. |
| APRS position | 55 B | 0.7 s (1200 bit/s AX.25 FM) | different capability | One point only, no route, drawing or map framing; two flags and a 0.30 s key-up assumption. |
<!-- readme-cost-detail-route:end -->

<a name="schematic"></a>
### Schematic / reusable symbols

<!-- wiki-legacy-generated:start -->
<a name="16-schematics-schem-op-library-9"></a>
<!-- wiki-legacy-generated:end -->

Drawn from reusable circuit symbols and wire geometry, with component labels.

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/schematic.png" alt="Schematic / reusable symbols" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/schematic.sbrd?raw=1)

<!-- readme-cost-detail-schematic:start -->
**370 B SCRIBE on disk (362 B stream) · ≈74.5 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| PNG | 24,495 B | 4.1 min (VARA HF model); 5.1 min (PACTOR 3 model) | 66× smaller | Same 715×349 drawing. No editable circuit semantics assumed. |
| SVG | 54,083 B | 9.0 min (VARA HF model); 11.3 min (PACTOR 3 model) | 146× smaller | Same vector view. No editable circuit semantics assumed. |
<!-- readme-cost-detail-schematic:end -->

<a name="dimensions"></a>
### Dimensioned drawing

<!-- wiki-legacy-generated:start -->
<a name="131-dimension-annotations-xop-64-capability-bit-8192"></a>
<a name="dimensioned-models-real-designs"></a>
<a name="dimensioned-models-real-designs-real-sizes"></a>
<!-- wiki-legacy-generated:end -->

A Yagi plan with dimensions calculated from its geometry rather than carried as a screenshot.

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/dimensions.png" alt="Dimensioned drawing" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/dimensions.sbrd?raw=1) · [Full-size render](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/dimensions.png?raw=1)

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

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/model-3d.png" alt="3D satellite model" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/model-3d.sbrd?raw=1) · [Full-size render](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/model-3d.png?raw=1)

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

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/chart.png" alt="Chart / net check-ins" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/chart.sbrd?raw=1) · [Full-size render](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/chart.png?raw=1)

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

<!-- wiki-legacy-generated:start -->
<a name="103-synthesis"></a>
<a name="104-standard-midi-files"></a>
<a name="audio-click-the-picture-to-play-the-mp3"></a>
<a name="listen-click-a-picture-to-play-the-mp3"></a>
<!-- wiki-legacy-generated:end -->

Six note events and an instrument number describe the cue. The receiver synthesizes the audio; there are no audio samples in the SCRIBE file.

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/audio.png" alt="Audio / receiver-synthesized cue" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/audio.sbrd?raw=1) · [Full-size render](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/audio.png?raw=1) · [Listen to the rendered WAV](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/audio.wav?raw=1) · [Download the MIDI score](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/audio.mid?raw=1)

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

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/chat.png" alt="Chat / plain text" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/chat.sbrd?raw=1)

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

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/signed.png" alt="Signed receipt / demonstration key" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/signed.sbrd?raw=1)

<!-- readme-cost-detail-signed:start -->
**294 B SCRIBE on disk (286 B stream) · ≈55.8 s QUILL HF DATA.**

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| PNG + Ed25519 | 17,643 B | 2.9 min (VARA HF model); 3.7 min (PACTOR 3 model) | 60× smaller | Same visible receipt with a real detached 32 B public key and 64 B test signature; no trust claim. |
<!-- readme-cost-detail-signed:end -->

<a name="animation"></a>
### Animated radar / keyframes

<!-- wiki-legacy-generated:start -->
<a name="animation-looping-gifs-rendered-frame-by-frame-by-the-scribe-renderer"></a>
<!-- wiki-legacy-generated:end -->

Each frame is generated from the original SCRIBE timeline, not from a pre-rendered video.

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/animation.gif" alt="Animated radar / keyframes" width="550">

[Download `.sbrd`](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/animation.sbrd?raw=1) · [Static PNG fallback](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/animation.png)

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

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/simplex.png" alt="Simplex QSO" width="550">

[Download the illustrated view](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/simplex-view.sbrd?raw=1) · On-air model inputs in order: [1](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/simplex-01.sbrd?raw=1) · [2](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/simplex-02.sbrd?raw=1) · [3](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/simplex-03.sbrd?raw=1) · [4](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/simplex-04.sbrd?raw=1) · [5](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/simplex-05.sbrd?raw=1).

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

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/net.png" alt="Directed net" width="550">

[Download the illustrated view](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/net-view.sbrd?raw=1) · On-air model inputs in order: [1](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/net-01.sbrd?raw=1) · [2](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/net-02.sbrd?raw=1) · [3](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/net-03.sbrd?raw=1) · [4](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/net-04.sbrd?raw=1) · [5](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/net-05.sbrd?raw=1).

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

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/form-reply.png" alt="Form fill and reply" width="550">

[Download the illustrated view](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/form-reply-view.sbrd?raw=1) · On-air model inputs in order: [1](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/form-reply-01.sbrd?raw=1) · [2](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/form-reply-02.sbrd?raw=1).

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

<!-- wiki-legacy-generated:start -->
<a name="1-a-field-team-marks-up-a-sar-map"></a>
<a name="285-overlay-annotate"></a>
<!-- wiki-legacy-generated:end -->

The same route goes to net control, which sends an acknowledgment.

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/position-report.png" alt="Map and position report" width="550">

[Download the illustrated view](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/position-report-view.sbrd?raw=1) · On-air model inputs in order: [1](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/position-report-01.sbrd?raw=1) · [2](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/position-report-02.sbrd?raw=1).

<!-- readme-cost-detail-position-report:start -->
**430 B SCRIBE on disk (414 B stream) · ≈93.1 s QUILL HF DATA.** All 2 carried objects; 474 B including DATA-frame overhead, before padding and ACKs.

| Alternate | Bytes | Modeled airtime | Size vs. SCRIBE | Match and settings |
|---|---:|---:|---:|---|
| Winlink exchange (raw B2F) | 416 B | 4.2 s (VARA HF upper estimate); 5.2 s (PACTOR 3 model) | 1.03× larger | Uncompressed reference; not what normal Winlink forwards. 2 message legs; does not reproduce live net scheduling. |
| Winlink exchange (Pat gzip) | 375 B | 3.8 s (VARA HF model); 4.7 s (PACTOR 3 model) | 1.15× larger | Pat-to-Pat negotiated gzip extension; core Winlink normally uses LZHUF. 2 message legs; does not reproduce live net scheduling. |
| Winlink exchange (LZHUF) | 363 B | 3.6 s (VARA HF model); 4.5 s (PACTOR 3 model) | 1.18× larger | Offline B2F compression, no session wrapper. 2 message legs; does not reproduce live net scheduling. |
| Voice relay | not a byte stream | 32.0 s (SSB voice model) | different capability | 62 spoken units, 2 turns; 153 B of reference transcript, not sent as bytes. |
<!-- readme-cost-detail-position-report:end -->

<!-- wiki-legacy-generated:start -->
## Legacy section links

<a name="imagery-credits"></a>

Continue at [About: credits](About#credits).

<a name="2-a-three-message-reply-thread"></a>
<a name="3-a-correction-supersedes-a-typod-net-report"></a>
<a name="4-orphans-the-parent-never-arrived"></a>
<a name="5-store-and-forward-over-a-lossy-multi-hop-mesh"></a>
<a name="references-threads-and-store-and-forward"></a>

Continue at [Exchanges: references and delivery](Exchanges#references-and-delivery).
<!-- wiki-legacy-generated:end -->
