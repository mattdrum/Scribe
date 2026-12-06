# Lossless compression of the shared showcase

Baseline: [#118 at `03d4776`](https://github.com/mattdrum/Scribe/pull/118). #97 re-rendered the schematic tile with Modern ink and packed the board-free version to 19,747 B. This update keeps that artwork and adds the six-label shared-board inset from the merged replay fixtures. The native download is **19,948 B**, down from 60,325 B (66.9%, with 52 B left under the 20,000 B cap). Both PNGs are byte-identical to freshly rendered uncompressed exports of this same six-label source. The README and repository wiki use one shared poster.

## Exact bytes on disk, including framing and CRCs

| Chunk | Before | After |
|---|---:|---:|
| File magic and version/header prelude | 11 | 11 |
| H: canvas dimensions and palette | 1,240 | 748 |
| D: the composed drawing | 58,992 | 19,107 |
| r: waypoint and route records | 82 | 82 |
| **Total** | **60,325** | **19,948** |

H and D use existing independent plain-zstd chunks (mode 1). The four geographic records stay raw. No external dictionary, viewer change, operator permission, wire addition, gallery edits or changed map credit is needed.

## Exact uncompressed drawing bytes by element

These are continuous-pen encoder charges in the logical D payload, not estimates from stand-alone re-encoding. Zstd shares matches across elements, so its compressed bytes can be attributed exactly to D as a whole, not honestly partitioned among tiles.

| Drawing element | Before | After |
|---|---:|---:|
| Backdrop, accent linework and mark | 10,458 | 1,088 |
| Title and outlined lettering | 3,919 | 5,148 |
| Tile frames, titles, prices, footer and board inset | 765 | 732 |
| Map route tile | 223 | 205 |
| ICS-213 form tile | 8,060 | 11,128 |
| 3D model tile | 1,469 | 1,560 |
| Schematic tile | 9,119 | 12,298 |
| Dimensional drawing tile | 12,615 | 18,037 |
| Chart tile | 2,645 | 3,650 |
| QSL tile | 4,979 | 6,089 |
| Audio tile | 3,281 | 3,852 |
| Custom Designs / Lunar Net | 1,452 | 1,484 |
| **D ops (excludes pass and framing)** | **58,985** | **65,271** |
| Hero in the showcase | 0 | 0 |

The separate hero stays at 1,014 B. The eight standalone gallery files total 2,446 B; they are not the encoded size of their visual treatment on the poster. Their on-image labels did not change.

## Accepted and rejected

- The regular backdrop dots use nested existing REPEAT instructions rather than 1,344 literal pairs. The script checks the exact original lattice before replacing it.
- Remove unreferenced palette entries and repeated state writes. Remap allocated colors without changing values and write selected path chains as the same ordered segments; the more regular op stream compresses better even though its inflated D payload is larger.
- Kept the outlines where native TEXT would change the approved render. The all-native TEXT trial was about 13.3 kB but changed 10,127 of the 881,600 standard-render pixels and 95,513 high-resolution pixels. No visual change from that trial is included.
- TPLREF resolves a known template; existing SCRIBE does not import arbitrary external `.sbrd` files as drawable tiles. The source generator still reads the actual samples at build time. The published showcase keeps its drawing self-contained without new cache requirements.

## Reproduce

Using the repository's pinned Python dependencies (including zstandard 0.25.0):

```sh
PYTHONPATH=scribe python tools/slim_readme_showcase.py --measure
PYTHONPATH=scribe python tools/refresh_showcase_source.py --check
PYTHONPATH=scribe python tools/build_readme_front_art.py --check
PYTHONPATH=scribe python -m pytest -q scribe/tests/test_showcase_lossless.py
node app/tools/wasm_smoke.mjs app/web/scribe_core.wasm docs/media/readme-v2/front-art/showcase.sbrd
```

The test renders raw and packed inputs at both sizes and compares the entire PNG byte strings. With the #97 schematic ink and six-label board inset, the poster hashes are:

- `showcase.png`: SHA-256 `751e07fcea9cba13c08214ca32787a6c0ab7c3b3a9fba06fbb7a432de932edda`
- `showcase-4x.png`: SHA-256 `1a3eac804190f88946b2cdf9c3892d9fb427ef7408f2c8c055fec7f4d1aaf1a7`
