# App-bundled art library

The unsigned, app-bundled art library holds drawings the editor can drop into a
card as ordinary ops. It is not the V1 symbol table and not dictionary 7 (the
starter pack). Artwork can change in a later app release without a format
change. Alpha apps do not download or import a replacement art library.

The Night Field [SCRIBE](../../../docs/media/readme-v2/branding/scribe.sbrd) and
[QUILL](../../../docs/media/readme-v2/branding/quill.sbrd) marks are the first
entries. Each library card keeps its `COLOR` ops in the drawing chunk, remapped
onto overlay palette slots 48+ (SPEC 31.5), so a drop-in keeps the brand
colours and does not overwrite a template theme's role slots.

Insert them from the editor's Art panel, the same way starter blocks are
inserted: the drawing ops are copied into the open card. A card spends 633 B
for the SCRIBE logo and 849 B for the QUILL logo (the standalone `.sbrd` files
are 653 B and 869 B including the file header).

Rebuild the library cards from the official branding drawings with:

```sh
PYTHONPATH=scribe python -c "from pathlib import Path; from scribe.brand_logos import card_bytes, BRAND
for name in BRAND:
    Path('spec/library/art', name + '.sbrd').write_bytes(card_bytes(name))"
```
