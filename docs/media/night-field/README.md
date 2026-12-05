# Night Field media pack

Project artwork and editable documents. These assets are not wired into the apps.

| Surface | Files |
| --- | --- |
| README / website | [Full-resolution showcase PNG (4640 × 3040)](showcase/scribe-showcase-4x.png) · [README preview](showcase/scribe-readme.png) · [SVG render](showcase/scribe-readme.svg) · [Download SCRIBE source](showcase/scribe-readme.sbrd?raw=1) |
| Social, wide | [PNG (1200 × 630)](showcase/scribe-social-wide.png) · [SVG render](showcase/scribe-social-wide.svg) · [Download SCRIBE source](showcase/scribe-social-wide.sbrd?raw=1) |
| Social, portrait | [PNG](showcase/scribe-social-portrait.png) · [SVG render](showcase/scribe-social-portrait.svg) · [Download SCRIBE source](showcase/scribe-social-portrait.sbrd?raw=1) |
| SCRIBE identity | [Mark](identity/scribe-mark/) · [Icon sizes](identity/scribe-icon/) |
| QUILL identity | [Mark](identity/quill-mark/) · [Icon sizes](identity/quill-icon/) |
| Joint identity | [SCRIBE + QUILL lockup](identity/scribe-quill-lockup/) |
| Startup artwork | SCRIBE: [desktop](splash/scribe-startup-desktop/), [phone](splash/scribe-startup-phone/). QUILL: [desktop](splash/quill-startup-desktop/), [phone](splash/quill-startup-phone/). |

Night Field keeps one mark per project: mint SCRIBE and amber QUILL on the dark tile. The shortened feather and nib replace the long barrels. QUILL has a soft ring and two radio arcs. At 16, 24 and 32 px only the letter and nib remain. The quiet startup artwork uses one product name and one descriptive line; it has no demos, credits, animation, audio, network dependency or intended wait.

## Platform exports

The [before-and-after contact sheet](identity/icon-contact-sheet.png) compares native icon frames at 16, 24, 32, 48, 192 and 512 px and shows simulated Android and iOS crops. The contact sheet composites these exports; it is not itself a SCRIBE drawing.

| Export | SCRIBE | QUILL |
| --- | --- | --- |
| Full native icon | [.sbrd](identity/scribe-icon/scribe-icon.sbrd?raw=1) | [.sbrd](identity/quill-icon/quill-icon.sbrd?raw=1) |
| Size-hinted native icon (16/24/32) | [.sbrd](identity/scribe-icon/icon-small.sbrd?raw=1) | [.sbrd](identity/quill-icon/icon-small.sbrd?raw=1) |
| Favicon / multi-frame ICO | [.ico](identity/scribe-icon/favicon.ico?raw=1) | [.ico](identity/quill-icon/favicon.ico?raw=1) |
| Android adaptive foreground | [SVG](identity/scribe-icon/android-foreground.svg) · [PNG](identity/scribe-icon/android-foreground.png) | [SVG](identity/quill-icon/android-foreground.svg) · [PNG](identity/quill-icon/android-foreground.png) |
| Android 13 monochrome foreground | [SVG](identity/scribe-icon/android-monochrome.svg) · [PNG](identity/scribe-icon/android-monochrome.png) | [SVG](identity/quill-icon/android-monochrome.svg) · [PNG](identity/quill-icon/android-monochrome.png) |
| Android round fallback | [192 px PNG](identity/scribe-icon/android-round-192.png) | [192 px PNG](identity/quill-icon/android-round-192.png) |
| iOS square, opaque RGB | [1024 px PNG](identity/scribe-icon/ios-1024.png) | [1024 px PNG](identity/quill-icon/ios-1024.png) |

Use the 108 dp foreground art with a solid `#19262B` adaptive background. Both foreground layers keep all nontransparent pixels inside the central 66 dp circle. Masks were checked against the exports, not on physical launchers. Keep the iOS source square; the OS applies its own crop. Optional HF/FM badges are not included.

To regenerate the identity exports, startup renders, manifest and contact sheet, run `PYTHONPATH=scribe python docs/media/night-field/rebuild_identity.py` from the repository root (SCRIBE Python dependencies plus CairoSVG). This uses [Android’s adaptive-icon guidance](https://developer.android.com/develop/ui/compose/system/icon_design_adaptive) and checks the ICO pixels and the alpha bounds. The existing showcase/social exports are unchanged.

**The entire showcase is a SCRIBE drawing.** Each layout is one editable .sbrd; the PNG and SVG exports come from that file. The layout, lettering, and exhibit drawings are vectors. The poster embeds one raster, the Landsat backdrop. It is not part of the separate 287-byte search overlay. Vector lines sharpen at high resolution; the embedded photograph does not gain new detail.

Native .sbrd documents and editable .scribe-asm sources sit alongside the PNG and SVG exports. Download a full poster or any individual example. The poster draws the exhibits as vectors; the individual examples also retain their own native records, animation or drawing structure. See the [render-to-source index](RENDERS.md) for a matching download beside every export.

## Open the examples in SCRIBE

| Example | Encoded document |
| --- | --- |
| Search-sector overlay | [287 B](examples/search-sector.sbrd) |
| Fictional ICS-213 form | [646 B](examples/ics213.sbrd) |
| Lunar Net frog, custom design | [630 B](examples/custom-design.sbrd) |
| Multimedia tile, 3D model still | [202 B](examples/model.sbrd) |
| Circuit schematic | [345 B](examples/schematic.sbrd) |
| Dimensional drawing (antenna plan) | [556 B](examples/antenna.sbrd) |
| Graph/chart | [125 B](examples/sparkline.sbrd) |
| QSL | [781 B](examples/qsl.sbrd) |
| Training log | [447 B](examples/training-log.sbrd) |
| Self-referencing signal study | [192 B](examples/faint-card.sbrd) |

**Send the instructions, not the image.** The 287-byte map file encodes the search sector, markers, range rings and scale. The satellite photo is a separate backdrop for this preview, not part of the file. The overlay still draws without it. All sizes exclude raster exports and QUILL framing, error correction and retries. The multimedia label describes the 3D model only. The exhibit shows a still from the model animation. The file contains no MIDI audio and the showcase does not play media.

**Suggested public caption:** Rich documents. Hundreds of bytes. A search-sector overlay in 287 bytes, an ICS-213 form in 646, and a QSL card in 781. SCRIBE is for radio, field teams, and technical work. Satellite imagery is separate.

## Sources and verification

Example operator and exercise data are fictional. The map is an illustration, not operational guidance. Its satellite underlay uses the [Landsat WELD annual true-color layer via NASA GIBS](https://nasa-gibs.github.io/gibs-api-docs/access-basics/), from USGS Landsat data. Crop: Web Mercator z12, 2000-12-01 imagery, extent 105.68° W to 105.52° W and 38.84° N to 38.94° N. See [USGS citation guidance](https://www.usgs.gov/centers/eros/data-citation). The photo is embedded in the native poster files and in the isolated illustrated map preview, not in the 287-byte map document.

The [asset manifest](manifest.json) lists exact sizes and SHA-256 hashes of the native sources and rendered files. The design.svg files preserve the authored identity/startup vectors; .scribe-asm is the editable native source.
