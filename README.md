# SCRIBE

[![tests](https://github.com/mattdrum/Scribe/actions/workflows/test.yml/badge.svg)](https://github.com/mattdrum/Scribe/actions/workflows/test.yml)
[![pages](https://github.com/mattdrum/Scribe/actions/workflows/pages.yml/badge.svg)](https://github.com/mattdrum/Scribe/actions/workflows/pages.yml)

**Pre-alpha.** The browser viewer, the Python reference, and the Rust core are for trying examples and checking interoperability. Passing a sample or a signed test installer is not a release, and the V1 compatibility freeze has not been declared. Owners, checkpoints, and freeze gates are in the [roadmap](ROADMAP.md).

SCRIBE is an open, ultra-compact binary format for multimedia a receiver can draw: maps, forms, schematics, charts, and other structured documents. It sends parameters, not pictures. QUILL (Quiet Universal Instruction Link Layer) is the weak-signal radio mode designed to carry those bytes. Amateur radio is the first intended use. A `.sbrd` file does not require QUILL, or a radio, to be opened.

[![SCRIBE and QUILL Night Field lockup](docs/media/night-field/identity/scribe-quill-lockup/scribe-quill-lockup.png)](docs/media/night-field/README.md)

The lockup is `docs/media/night-field/identity/scribe-quill-lockup/scribe-quill-lockup.png` (1080×500) in the Night Field media pack ([#75](https://github.com/mattdrum/Scribe/pull/75)). That pack is not on this branch yet; the path is the one that resolves when the pack lands.

## Night Field

[![Night Field showcase: search map, form, custom art, 3D model, schematic, dimensioned antenna plan, chart and QSL](docs/media/night-field/showcase/scribe-readme.png)](docs/media/night-field/showcase/scribe-showcase-4x.png)

**Send the instructions, not the image.** The 287-byte map file (`docs/media/night-field/examples/search-sector.sbrd` in the media pack) carries the search sector, markers, range rings, and scale. The satellite photo is shown for context, not sent; the overlay still draws without it. Labels show encoded SCRIBE file sizes, not airtime.

[Open the full-resolution showcase (4640×3040 PNG)](docs/media/night-field/showcase/scribe-showcase-4x.png). **The entire showcase is a SCRIBE drawing.** [Download its `.sbrd` source](docs/media/night-field/showcase/scribe-readme.sbrd?raw=1). The poster bundles the satellite photo; the 287-byte overlay does not.

[Media pack, logos, startup artwork, and original SCRIBE documents](docs/media/night-field/README.md).

Examples in this repository are fictional. The privacy draft ([#81](https://github.com/mattdrum/Scribe/pull/81)) standardizes sample station data on the call **N0SIM** and grid **FN42** (the Night Field card also uses **N1SIM**). Do not copy a personal call, name, or grid into a sample.

## Quick start

**Web.** Open the viewer at <https://mattdrum.github.io/Scribe/>. After the first load the page can work offline. `?example=qsl_card` opens that gallery item when you run the same page locally.

**Android.** Download the arm64 APK from a completed [SCRIBE viewer](https://github.com/mattdrum/Scribe/actions/workflows/viewer.yml) workflow. It is signed with a disposable CI test key. The first install of a later build signed with the stable key needs a one-time uninstall of that test-key copy. Do not uninstall an install that holds saved forms just to move between two disposable CI keys; use a spare device for that case. Check the package id, version, and certificate before an in-place update. Details: [installing the pre-alpha test builds](app/README.md#installing-the-pre-alpha-test-builds).

**Desktop.** Windows, Linux, and macOS test installers are artifacts of the same SCRIBE viewer workflow, each with `SHA256SUMS`. They are for testing, not a release.

**From source.** Python 3.12 or newer. On Debian or Ubuntu the reference renderer needs Cairo headers:

```sh
sudo apt-get install libcairo2-dev pkg-config python3-dev
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r scribe/requirements.txt
python -m pip install .
scribe render samples/hero/hero.sbrd hero.png
python -m pytest -q scribe/tests scribe/scribe/transport/tests
python tools/check_slot_budgets.py
```

The web core is the Rust crate in `app/core`, then the page in `app/web`:

```sh
cd app/core
cargo test
rustup target add wasm32-unknown-unknown
cargo build --release --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/scribe_core.wasm ../web/scribe_core.wasm
python3 -m http.server 4173 -d app/web
```

Open `http://127.0.0.1:4173`. A desktop bundle, after that wasm copy, is `cargo install tauri-cli --version "^2.1" --locked` and then `cd app && cargo tauri build`. An Android debug APK, with the Android SDK installed, is `cd app && cargo tauri android init` once, then `cargo tauri android build --debug --apk`. Linux desktop builds need `libwebkit2gtk-4.1-dev`. iOS is configured only; signing is not set up in this repo.

## QUILL

QUILL is the companion mode: a waveform, a modem, and traffic control for opaque application bytes. It does not interpret a drawing or a form. SCRIBE does not depend on it. Any digital mode that can carry the bytes may carry a SCRIBE stream. The accepted FM bulletin (ADR 0007, baseline spec §33, Rattlegram audio) is a separate path, not QUILL-VHF.

**Design goals**, from the feasibility study [`spec/quill.md`](spec/quill.md). That document is a design study, not a waveform to put on the air and not a conformance test. Nothing in it has been measured on the air. "Recommended" there means the target the study would build next. Message-error figures are simulation outputs, not minimum requirements.

- One SCRIBE message goes out as one codeword, with a full-block interleaver, on HF.
- Robust level **H2**: 16-GFSK at 6.25 baud, 100 Hz wide, 16 sub-channels on a 156.25 Hz grid inside one 2.7 kHz SSB channel.
- Robust rate r = 1/3: **7.6 bit/s** net. Simulated 10% message error at **−20.2 dB** SNR in 2500 Hz on AWGN, or **−18.6 dB** on a 2-path Rayleigh channel (1 Hz Doppler, 2 ms delay), genie sync. The study says to budget about 0.5 dB more for real sync.
- Fast rate r = 1/2: **11.5 bit/s**, **−18.9 dB** on AWGN in the same study.
- Fast level **F3**: 4 carriers × 80 baud coherent QPSK with pilots, 400 Hz, r = 1/4, **140 bit/s**. Simulated 10% message error at **−10.3 dB** AWGN and about **−8.2 to −8.8 dB** on 2-path fading. The study says it needs linear transmission (PAPR about 7 dB) and precise frequency lock.
- Per-message overhead in that study: **12 bytes** (8-byte header plus CRC-32). The study's hard payload cap is **1044 bytes** after that overhead. Airtime target: at most 10 minutes per transmission.
- FEC named as the design choice: 5G NR LDPC (3GPP TS 38.212). The study codec actually simulated is an IRA LDPC, not those exact base graphs.

**V1 structural draft** ([#64](https://github.com/mattdrum/Scribe/pull/64), `QUILL_SPEC_V1.md`) is not an operational profile. PHY, waveform, FEC, acquisition, RF channel plan, scheduling, and radio operation are marked **unqualified**. Decided structure there: QUILL delivers opaque bytes; a shared HF net and an open-dial peer profile are both in scope; VHF stays reserved with no actionable grant; a future 9-byte unreserved discriminator is reserved with **no body**; a 12-byte tagged echo stays disabled until it is measured on hardware. Profile registry values, bootstrap version, occupied bandwidth, spectral mask, and turn timing for the wide profile are **not yet specified**. ADR 0026 (QUILL reservations, tagged echo, opaque transport) is a decision draft in [#63](https://github.com/mattdrum/Scribe/pull/63), not an accepted allocation.

**What is implemented.** The alpha list marks QUILL paused. This tree has an offline file modem (`quill/modem/`): M1 replays one 0–112 byte payload through a 250-baud GMSK encoder, IRA decoding, and a frame CRC into a stereo I/Q WAV; M2 adds nine-lane replay and selective repeat. Those checkpoints are file replay, not real-time reception and not on-air qualification. Physical timing is not done.

**Where it lives.** Study: [`spec/quill.md`](spec/quill.md), [`quill/README.md`](quill/README.md). Offline framing evidence: [`quill/PAYLOAD.md`](quill/PAYLOAD.md), [`quill/modem/M2.md`](quill/modem/M2.md). Draft consolidation: [#64](https://github.com/mattdrum/Scribe/pull/64). Draft decisions: [#63](https://github.com/mattdrum/Scribe/pull/63). Accepted records that are not QUILL: [ADR index](docs/adr/README.md).

**Operating note.** This is pre-alpha. There is no on-air transmit procedure in this repository, and none of the QUILL results authorize transmission. Operators are responsible for their own band plans, identification, and control rules. The V1 draft points at 47 CFR §§97.101, 97.113, and 97.307 as the review list for a future US profile; that citation is not permission to transmit.

## SCRIBE

A SCRIBE file is drawing and data instructions. The receiver renders them from resources it already has: fonts, symbols, templates, dictionaries, and, for maps, its own basemap. The baseline implementation spec is [`spec/scribe-1.0.md`](spec/scribe-1.0.md) (itself titled a 1.0 draft). The allocation list is [`spec/registry.md`](spec/registry.md). The V1 consolidation ([#64](https://github.com/mattdrum/Scribe/pull/64), `SPEC_V1.md`) is under review and is not a freeze.

**File and chunks.** The file form is an 8-byte magic (`89 53 43 52 42 0D 0A 1A`) plus a stream. On the air the stream header is 3 bytes (version, capability bits, library set); a transport does not send the magic. Each chunk is a type, a length, a payload, and a CRC-16 (CCITT-FALSE). A lost chunk loses that chunk. Version byte `01` is the interchange version in both the baseline spec and the V1 draft. The V1 draft's layer names are responsibilities, not new sections: L0 framing and identity, L1 geometry, L2 typed meaning, L3 immutable resources. Core, Standard, and Full in that draft are presentation levels, not new header bytes.

**Opcodes and registries.** Drawing opcodes, chunk classes, and extension numbers are assigned in the registry and the baseline spec. Unknown raw opcodes do not have a length an old reader can skip; the V1 draft's answer for new features is a framed carrier with a readable fallback, and several of those carriers are still **not yet specified**. Do not treat a research note as an assignment.

**Templates, styles, and forms.** Template-by-reference is extension 67 (ADR 0013): a card can send the template id and the field values. Typed form records are extension 68. The starter pack on this branch has 26 templates. The QSL style catalog, the template catalog, and the style-and-forms work plan are drafts in [#84](https://github.com/mattdrum/Scribe/pull/84): `docs/research/QSL_STYLE_CATALOG_V1.md`, `docs/research/TEMPLATE_CATALOG_V1.md`, and `docs/research/STYLE_FORMS_WORKPLAN_R2.md`. They are not on this branch.

**Size examples** measured on this branch (complete `.sbrd` files, not airtime and not PNG size). The 8-byte magic is included.

| File | Bytes | What it is |
|---|---:|---|
| `scribe/samples/qsl_fields.sbrd` | 51 | Field-only QSL; the same 51 bytes are `conformance/valid/fields_only.sbrd` |
| `samples/gallery/chart_spark/chart_spark.sbrd` | 125 | Sparkline |
| `samples/gallery/anim_radar/anim_radar.sbrd` | 163 | Radar animation |
| `scribe/samples/schematic/qrp_tx_schem_netlist.sbrd` | 313 | QRP transmitter schematic |
| `scribe/samples/anim.sbrd` | 416 | Short animation |
| `conformance/valid/template.sbrd` | 462 | Template document |
| `samples/gallery/model_yagi/model_yagi.sbrd` | 535 | Dimensioned Yagi |
| `scribe/samples/ics213.sbrd` | 794 | ICS-213 practice form |
| `scribe/samples/xmas.sbrd` | 1,462 | Tree animation with embedded audio |
| `samples/hero/hero.sbrd` | 1,011 | Reference hero (schematic, map, chart, table) |

The Night Field search overlay is **287 bytes** in the media pack, not in this commit. [#81](https://github.com/mattdrum/Scribe/pull/81) regenerates station-bearing samples; its README captions for those regenerated files are a 1,007-byte hero (999 bytes without the magic), a 496-byte QSL, a 2,420-byte SAR map, and a 456-byte ham map. Those files on this branch are still the pre-regeneration bytes, so this table does not use the new counts. The lexicon note #81 keeps, with a fictional name, is that `Cameron Callahan` is 8 bytes of payload.

## Repository map

| Path | What it is |
|---|---|
| [docs/wiki/Home.md](docs/wiki/Home.md) | Project guide, hands-on notes, and the rest of the tracked wiki |
| [docs/adr/README.md](docs/adr/README.md) | ADR index. Accepted records 0001–0013; Phase 4 notes 0040–0046 |
| [spec/scribe-1.0.md](spec/scribe-1.0.md), [spec/registry.md](spec/registry.md), [spec/quill.md](spec/quill.md) | Baseline format, allocations, and the QUILL design study |
| [conformance/](conformance/README.md) | Vectors both decoders are checked against |
| [scribe/](scribe/README.md) | Python reference and CLI |
| [app/](app/README.md) | Rust core and the web, desktop, and Android viewer |
| [quill/](quill/README.md) | QUILL study and the offline file modem |
| [samples/](samples/gallery/README.md) | Gallery and starter examples |
| [ROADMAP.md](ROADMAP.md) | V1 status record |

Drafts that are not merged: [Phase 2 decisions #63](https://github.com/mattdrum/Scribe/pull/63), [V1 spec #64](https://github.com/mattdrum/Scribe/pull/64), [style and forms catalogs #84](https://github.com/mattdrum/Scribe/pull/84), [Night Field media #75](https://github.com/mattdrum/Scribe/pull/75).

## Contributing

Branch from `main` and open a draft pull request. Update the branch by merging `main` forward. A format addition needs an ADR, conformance vectors, and a release-notes line, and slots-only template bytes must stay inside the alpha budget (`python tools/check_slot_budgets.py`, 1,281 cases). Use fictional calls and places in new samples. No on-air or wired transmission without separate authorization. The short version is [Contributing](docs/wiki/Contributing.md); the working rules are at the top of the [roadmap](ROADMAP.md).

## License

[Apache License 2.0](LICENSE). Credits and third-party attributions are on the [About page](docs/wiki/About.md), not in this file.

<!-- hero:start (generated by samples/gallery/build.py) -->
<!-- Legacy baseline for the existing file-size check: **1,011 bytes**. #81 regenerated hero caption: **1,007 bytes**. This asset is not the public showcase. -->
<!-- hero:end -->

<!-- sizes-pics:start (generated by samples/thumbs/build.py) -->
<!-- Compatibility inventory for the existing gallery-size regression check (not displayed).
src="samples/thumbs/qsl.png" render="scribe/samples/qsl_640x496.png" file="scribe/samples/qsl.sbrd" size="497 B"
src="samples/thumbs/ics213.png" render="scribe/samples/ics213_640x800.png" file="scribe/samples/ics213.sbrd" size="794 B"
src="samples/thumbs/qsl_fields.png" render="scribe/samples/qsl_from_template.png" file="scribe/samples/qsl_fields.sbrd" size="51 B"
src="samples/thumbs/anim.png" render="scribe/samples/anim.png" file="scribe/samples/anim.sbrd" size="416 B"
src="samples/thumbs/qrp_tx.png" render="scribe/samples/schematic/qrp_tx_autoroute.png" file="scribe/samples/schematic/qrp_tx_schem_netlist.sbrd" size="313 B"
src="samples/thumbs/sar.png" render="scribe/samples/p3/sar.png" file="scribe/samples/p3/sar.sbrd" size="2,386 B"
src="samples/thumbs/ham.png" render="scribe/samples/p3/ham.png" file="scribe/samples/p3/ham.sbrd" size="458 B"
src="samples/thumbs/xmas.png" render="scribe/samples/xmas.png" file="scribe/samples/xmas.sbrd" size="1,462 B"
#81 regenerated captions for the same paths, not the bytes on this branch: qsl 496 B; sar 2,420 B; ham 456 B.
-->
<!-- sizes-pics:end -->
