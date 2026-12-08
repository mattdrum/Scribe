# Outline font table v1 (provisional)

Pinned, open-licensed outline fonts for FONT ids 20–39. Proposed in
[`docs/adr/proposed-outline-fonts.md`](../../../docs/adr/proposed-outline-fonts.md).
Not allocated in the registry until that ADR is accepted.

Each `.ttf` is a static Latin+symbols subset instantiated from a Noto or
Dancing Script variable source. The SHA-256 of every shipped file, and of
the variable source it came from, is in `manifest.json`. The Python loader
refuses a face that does not match its pin.

Rebuild (requires the Google Fonts variable sources used by
`tools/build_outline_fonts.py`):

```
python tools/build_outline_fonts.py
```

Licences (SIL Open Font License 1.1) are in `licenses/`. Credits belong in
the app, not on the card (ADR 0012).
