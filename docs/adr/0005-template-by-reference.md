# 0005. Template-by-reference (ext 67)

**Status:** accepted. **Spec:** §31.

**Context.** A QSL card or ICS form drawn from scratch costs hundreds of bytes. Most of that is the
same layout every time.

**Decision.** The starter pack (26 templates, 14 themes, drop-in blocks) is a versioned, hashed
file that every receiver can hold. An `x` chunk with extension id 67 names a template id, an
optional theme id and palette overrides, and carries typed slot values. A receiver that has the pack
expands it to the same pixels as the filled-in card; a receiver that does not shows the slot values
as `label: value` lines and a notice naming the pack to install. Ext 67 is ancillary and its
capability bit (131072) is advisory.

**Consequences.** A by-reference card is a few tens of bytes. A sender who cannot be sure the
receiver has the pack sends the filled-in form, which always renders. By-reference text is drawn at
the template's nominal sizes, so the sender checks the fit. The pack is a dictionary (id 7) and
follows ADR 0004.
