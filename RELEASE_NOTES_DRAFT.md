# SCRIBE alpha 1: release notes (draft)

SCRIBE is a compact binary format for pictures, forms, maps and drawings that fits on QR codes, mesh
radio, Winlink/VARA and any other slow link. Ham radio is the first use; the format is general.

## What you get

- The viewer/editor app: Android APK, desktop, and web.
- A format that renders the same on the Python reference and the Rust core. 51 conformance vectors
  (valid, invalid, truncated) check both.
- Templates and themes (QSL cards, ICS forms), maps with a built-in basemap, schematics, charts, 3D
  and animation.

## Safer by default

A damaged or hostile file cannot crash the app, hang it, or use unbounded memory. Both decoders were
fuzzed; every finding is a regression test. Limits (decompression ratio, chunk count, allocation,
render budgets) are now part of the spec.

## Changes visible to implementers

- SPEC §21: the decompression cap is now a MUST, with a 16 384-chunk limit.
- `spec/registry.md`: namespaces reserved for local/experimental and third-party extension ids and
  dictionaries; receipt over the air never confers canonical authority.
- Rust decoder: warns about unknown optional capability bits, as the Python decoder did.
- Docs: `ROADMAP.md`, `docs/adr/`, `conformance/README.md`.

## Alpha caveats

Experimental sections may change between alphas (see `ROADMAP.md`). The FM modem, QUILL and
dictionary/regional-pack expansion are not in this release. Desktop installers are built in CI but not
yet attached to the release.
