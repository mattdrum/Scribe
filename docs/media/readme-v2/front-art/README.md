# README artwork sources

The README poster adapts the locked Night Field artwork from draft #75 at
`cea8145`. It uses the same backdrop, layout, and mark. The map provider line
was removed from the drawing, with the credit kept on [About](../../../wiki/About.md).
The QSL tile is now the same 331-byte example used in the README gallery.
The tile's stated size is the size of that example, not its allocation in the poster.
The 287-byte search-sector example is the vector overlay alone; the poster
includes a Landsat photo for illustration.

The hero source is [hero.asm](../../../../samples/hero/hero.asm).
It uses fictional calls except W1AW, and the preview uses the bundled elevation
layer without downloaded tiles. From the repository root, with the Python
renderer dependencies installed, regenerate both native files and all PNGs:

```sh
PYTHONPATH=scribe python tools/build_readme_front_art.py
PYTHONPATH=scribe python tools/build_readme_front_art.py --check
```
