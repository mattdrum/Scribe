# README artwork sources

The README and the repository wiki's Brand and Media page use one shared poster.
The Night Field backdrop and unpriced Lunar Net illustration are kept as native drawing
instructions. Every priced tile depicts the corresponding committed gallery source from
[the manifest](../examples.json). The generator measures the complete standalone
`.sbrd` including its file signature. It preserves native MAPVIEW and its route records,
and renders and recompiles vector paths for the other gallery tiles. No imagery or
map credit is painted into either front-art image. Natural Earth is credited on
[About](../../../wiki/About.md).

The [hero assembly](../../../../samples/hero/hero.asm) carries the three fictional points
from the standalone route. The hero's overlay count is the sum of the framed map-only
drawing chunk and waypoint/route-only record chunk in the hero, excluding the shared
file/header and other contents. It is not the poster's 304 B standalone card number.
The build uses the receiver renderer offline and never contacts a tile provider.

From the repository root with the Python renderer dependencies installed:

```sh
PYTHONPATH=scribe python tools/refresh_showcase_source.py
PYTHONPATH=scribe python tools/build_readme_front_art.py
PYTHONPATH=scribe python tools/refresh_showcase_source.py --check
PYTHONPATH=scribe python tools/build_readme_front_art.py --check
```

The published showcase uses existing plain-zstd chunks and lossless op packing.
[Size breakdown and PNG comparison](../../../review/SHOWCASE_LOSSLESS.md).

The coordinate privacy gate checks the hero's map bounds and both route pins,
in addition to the other authored assets. It reports older sample exceptions
separately by exact file hash; none cover the hero or README artwork.
Run `python tools/check_preview_privacy.py --strict-existing` to audit the
unchanged legacy files slated for the separate sample cleanup.
