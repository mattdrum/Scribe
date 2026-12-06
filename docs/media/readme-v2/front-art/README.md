# README artwork sources

The README poster adapts the locked Night Field artwork from draft #75 at
`cea8145`. It uses the same backdrop, layout, and mark. The map provider line
was removed from the drawing, with the credit kept on [About](../../../wiki/About.md).
The QSL tile is now the same 331-byte example used in the README gallery.
The tile's stated size is the size of that example, not its allocation in the poster.
The 287-byte search-sector example is the vector overlay alone; the poster
includes a Landsat photo for illustration.

The hero source is [hero.asm](../../../../samples/hero/hero.asm).
It uses fictional calls except W1AW, and the fictional FN42 route uses an illustrative vector backdrop without downloaded tiles. From the repository root, with the Python
renderer dependencies installed, regenerate both native files and all PNGs:

```sh
PYTHONPATH=scribe python tools/build_readme_front_art.py
PYTHONPATH=scribe python tools/build_readme_front_art.py --check
```

The coordinate privacy gate checks the hero's map bounds and both route pins,
in addition to the other authored assets. It reports older sample exceptions
separately by exact file hash; none cover the hero or README artwork.
Run `python tools/check_preview_privacy.py --strict-existing` to audit the
unchanged legacy files slated for the separate sample cleanup.
