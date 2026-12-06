# README comparison method

The README figures come from [the example manifest](../media/readme-v2/examples.json)
and [the cost generator](../../tools/readme_costs.py). They are payload and
airtime estimates, not radio measurements or claims of equal robustness. No
transmitter, gateway, or Winlink mailbox is contacted.

## Reproduce the figures

Use Python 3.12 and the pinned Pillow, CairoSVG, zstandard and cryptography
dependencies in [the alpha constraints](../../scribe/constraints-alpha.txt).
The gallery builder needs SCRIBE's normal renderer dependencies plus ffmpeg
with libx264 (the measured MP4 used ffmpeg 7.1.5); platform codec changes can
affect byte counts. For the same figures as the README, also enable the B2F
LZHUF baseline as described below.

```sh
python tools/build_readme_gallery.py --mp4
python tools/readme_costs.py --lzhuf /path/to/lzhuf-b2f --check-readme README.md
python tools/readme_costs.py --lzhuf /path/to/lzhuf-b2f --baseline-dir /tmp/scribe-readme-baselines --json
```

Replace `--check-readme` with `--write-readme` to refresh the generated
Markdown blocks, or use `--summary` / `--detail` to preview their content.
The MP4 is generated locally, not required as a committed binary. Baseline
assets are generated locally on request. Without `--lzhuf` the generator
still measures raw B2F and a gzip-compressed alternative, but its Winlink
rows will not match the full checked-in comparison.

To reproduce the CRC-prefixed, on-file LZHUF baseline with a previously
reviewed local checkout of
[the offline compressor](https://github.com/ham-radio-software/lzhuf/tree/c66e843ce20bc7c2ce25d0b872c9f6ba0b7954a3),
use the pinned commit and scope the build to its file encoder/decoder:

```sh
# Run in the pinned compressor source checkout on a little-endian platform.
# The stock CLI passes b2f=0; the benchmark needs the B2F file CRC prefix.
sed 's/, huf, 0)/, huf, 1)/g' main.c > b2f-main.c
cc -O2 -DLZHUF -DB2F lzhuf.c b2f-main.c -o lzhuf-b2f
```

The cost generator accepts `lzhuf e source destination` and `lzhuf d
source destination`, checks the length field after the CRC, and rejects
a result that does not decompress to the original message. It does not
download, install, or distribute the compressor.

## How to read the comparisons

- **SCRIBE bytes.** Count each complete, committed file including its magic
  and chunk framing. SCRIBE's 8-byte file marker is not carried in its
  stream, so strip it from every object before modeling QUILL bursts. For
  exchanges, count every carried file once, not the receiver-only storyboard
  used for the README picture.
- **QUILL.** The [compact 250-baud DATA research profile](../../quill/PAYLOAD.md)
  carries up to 112 stream bytes per fixed-size burst. The table uses one lane
  and `18.616 × sum(ceil(stream bytes / 112))` seconds of keyed DATA time. Short
  messages still occupy a complete burst. The displayed DATA-frame bytes
  add 12 bytes per fragment before padding, FEC and ACKs. Estimates sum all
  listed message legs: they exclude transition guards, ACKs, grants, beacons,
  channel access, loss/retry and processing. They are not end-to-end delivery
  times. Published research profiles and receiver qualifications differ.
- **Alternate digital airtime.** VARA HF at an assumed sustained 100 B/s and
  PACTOR 3 at 80 B/s are two illustrative pre-connected goodputs, not nominal
  maximum rates, guarantees, or an equal-SNR comparison. For each alternate
  the model divides the measured byte count by the corresponding assumed
  rate. No connection setup or resends. Raw B2F rows are sizes before normal
  compression; other files are timed as generated, without assuming more
  compression. Actual goodput can change substantially with conditions and
  gear: see the [published Winlink simulator study](https://winlink.org/content/new_study_compares_winlink_digital_modes_performance).
- **What wins.** The summary chooses the smallest byte-bearing, comparable
  alternate per row, not the fastest mode of any kind. SSTV, APRS position
  and spoken voice are shown but not treated as equivalent byte-for-byte
  formats. A smaller file can still take longer over a slower link. For
  example, the typical text alternatives do not need SCRIBE's graphics and
  structure, and efficient voice can complete a short exchange much faster.
  Compactness is not a claim that any particular link will connect.

## Baseline generation

| Example | Alternate and scope |
|---|---|
| QSL / image | JPEG quality 82, 4:4:4, optimized Huffman; WebP quality 80, method 4. Both start from the same full-size PNG, in RGB. The same composition is fitted without cropping to Robot 36's 320×240 and Martin M1's 320×256 frames. [Nominal mode times](https://github.com/bucknova/Open-SSTV/blob/main/SSTV_App_User_Guide.md#9-sstv-modes-reference) are approximately 36 and 114 seconds, not JPEG bytes or a matched-resolution digital transfer. |
| ICS 213 | A representative Winlink Express-style XML attachment from the exact exercise field values, with the receiving template assumed cached. This is not a captured Express message or an interoperability claim. The full offline B2F message counts the plain fallback body and XML attachment, consistent with [Winlink's form workflow](https://winlink.org/WinlinkExpressForms) and [public B2F envelope rules](https://winlink.org/B2F). The vector PDF comes from the same native form drawing, rendered as SVG paths and converted through CairoSVG. |
| Map / position | PNG of the same map with the same route and markers (no online raster tiles). APRS uses one of those points in a [standard uncompressed APRS position](https://www.aprs.org/doc/APRS101.PDF), with the AX.25 UI addresses, control/PID, FCS and two flags counted. The 1200 bit/s model counts HDLC zero stuffing and adds 0.30 seconds to key up; it does not paint a map or convey the route. |
| Schematic / symbols | Renderer-produced PNG and same-source stroke-path SVG, with component labels but no assumption that either preserves the semantic netlist. |
| Dimensioned drawing | Same PNG and camera-view SVG from the committed Yagi model/dimension sample. Both alternatives bake the visible dimension labels and lose the underlying measurement rules. |
| 3D model | Same PNG and SVG of the committed satellite model with its animation track removed. They match the fixed preview camera but do not preserve the model or permit different views. |
| Chart | PNG and SVG of the same chart. CSV is generated from the decoded dataset and is shown separately as a data-only alternative: it provides no chart or layout. |
| Synthesized audio | The standard MIDI file carries the same note events and program, and the WAV contains the exact same rendered cue as 16-bit mono PCM. Neither has the native card art. MIDI is smaller and a better choice if only the score is needed. |
| Chat | Exact ASCII from the manifest, no mail envelope. gzip is level 6 with empty filename and fixed mtime; zstd level 3, no dictionary or checksum. Neither requires a receiver render. |
| Signed receipt | The same rendered PNG with a separate Ed25519 signature and raw public key, generated and verified with a published **test** seed. The package counts a 32-byte key and 64-byte signature; it is not an authorization or identity claim. |
| Animation | The same native timeline produces the static frame, GIF and MP4. GIF uses a shared 48-color palette and preserves unchanged pixels between frame deltas; H.264 uses CRF 23, yuv420p and one thread from the same RGB frames. Neither has audio. See the [gallery generator](../../tools/build_readme_gallery.py) for frame count, duration and exact encoder arguments. |
| Exchanges | Every spoken/mail turn starts from the same checked-in transcript. For Winlink, every leg gets its own B2F address/size headers and ASCII body; the two form legs carry separate initial/reply XML. The figures show raw B2F and the measured LZHUF output, plus the negotiated [Pat gzip extension](https://github.com/la5nta/wl2k-go#gzip-experiment) as a distinct alternative. Neither asynchronous Winlink mail nor the recorded transcript recreates a live net's scheduling. Voice is a best-case relay at 120 word/character units per minute (numbers and calls are spoken character by character), with one second between turns, no repetitions/readbacks. ASCII transcript bytes are provided as a size reference only. |
