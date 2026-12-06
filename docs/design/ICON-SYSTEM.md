# SCRIBE field icons

A field icon must identify its subject in a 13 px map legend. Design and inspect its centreline first. A radio operator should be able to count elements, find a feedpoint or identify a control without reading a caption. These are authoring conventions for the pilot. The wire contract is in [§3, §4 and §5](../../spec/scribe-1.0.md), [Appendix B](../../spec/appendix-libraries.md) and [Appendix C](../../spec/appendix-schematics.md).

## Line glyphs and map markers

Schematics, equipment diagrams, inline symbols and UI use the layer-1 centreline. On a map the feature occupies a second layer. A layer-2 marker carries its semantic frame, an opaque colour face, contrasting casing, the layer-1 glyph and its anchor. Use a diamond for a hazard, a rounded rectangle for infrastructure or a deployable resource, and a circle for a fixed incident resource. A geometric waypoint keeps its named shape. Preserve the flag colour when red or blue is part of its identity. The pin registers at the tip including its casing. Other waypoints register at the centre. This borrows the frame/fill/icon division from MIL-STD-2525 without assigning military affiliation, readiness or hostility to a civil feature. [NAPSG incident guideline](https://www.napsgfoundation.org/wp-content/uploads/2015/10/IncidentSymbol_Guideline_20160830_v2.0_PDF.pdf) · [MIL-STD-2525](https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=114934)

V1 already carries both layers. A compound SYMDEF scopes its casing with PUSH/POP and calls its line glyph through USE. At placement the author resolves a named face, glyph, halo and edge from the theme and optional underlying map colour. FILL and STROKE pass to USE; the two casing paints bind to palette references when the compound is defined. Casing changes can reuse the same inner geometry. GEOMARK accepts the resulting nonzero local ID and projects the anchor. Use the original library-10 index in the WPT data record so its GPX and APRS identity survives. MWPT looks up the issued library by index. The authoring helper can emit the record and a compound GEOMARK together. [V1 §§4–5 and §15](../../spec/scribe-1.0.md) · [Map authoring and proofs](../review/map-site/README.md)

### Map face roles

The following pairs belong to the marker face. They are separate from the line-glyph ink roles below. The ratios compare each face with the reference light or dark paper. Over a mixed map, supply a local underlay colour at placement. The keyline, exterior casing and on-face ink are independent paints. In a boxed legend the additional neutral on-face inks must reach 3.5:1 against the selected face. [Resolution code](../../scribe/scribe/mapmarkers.py)

| Marker face role | Light face on light paper | Dark face on dark paper |
|---|---:|---:|
| waypoint | #252746 · 14.41:1 | #d9d8fd · 12.92:1 |
| flag-red | #79132e · 10.79:1 | #ffb3bf · 10.59:1 |
| flag-blue | #153977 · 11.15:1 | #a9cbff · 10.78:1 |
| terrain | #163a1d · 12.67:1 | #a9df99 · 11.66:1 |
| transport | #203853 · 11.99:1 | #b2d4ea · 11.48:1 |
| water | #084361 · 10.58:1 | #8ee3ef · 12.24:1 |
| service | #101e40 · 16.38:1 | #b8d6ff · 12.00:1 |
| radio | #461853 · 13.85:1 | #edb7fd · 10.88:1 |
| medical | #521023 · 14.41:1 | #ffafbc · 10.30:1 |
| hazard | #4a3000 · 12.25:1 | #ffda70 · 13.20:1 |
| fire | #501207 · 14.68:1 | #ffb49a · 10.42:1 |
| command | #301c54 · 14.79:1 | #d9bdff · 10.78:1 |

## Size, stroke and registration

| Decision | Convention |
|---|---|
| Master geometry | Draw in a 24 × 24 design square centred at (12,12), with y increasing downward. Guide shapes are a 20-unit square, 22-unit circle, 22 × 16 equipment face and 16 × 22 vertical body. Long antennas may reach unit 1 or 23. |
| Optical size | Centre the main mass. Round tips may overshoot a comparable flat edge by one master unit. A terminal, mast foot or projecting control can sit outside the mass. Check the optical centre against a neighbour of the same function at actual size. |
| Anchor | General and service icons register at their centre. The stock map pin registers at its tip. Circuit pins remain on the library 9 eight-unit grid. Layout badges occupy a box and align their caption to its centre. Preserve facility coordinates and circuit pin positions across revisions. |
| Curves and corners | Use a round caller cap and join for field pictograms (CAPJOIN 5). Leave true electrical corners, frames and antenna bends in the centreline. A pictorial housing may use a 1–2-unit corner radius. Keep curves tangent across joins. |
| Negative space | At 13 px, reserve a pixel of open paper between adjacent strokes in the heavy proof except at real junctions. Seven elements require the full horizontal keyline. Remove decorative detail before moving or hiding functional nodes. |
| Proof sizes | Always inspect at 13, 26 and 44 device pixels on light and dark paper. Judge identification at native display size. Zoom to diagnose the failure. At 1:1, 0.5 grid is the supported 13 px minimum and 1 grid is the heavy proof. The 0.375-grid row is a below-floor diagnostic. They are independent of the selected body. |
| Use-time state | The caller selects STROKE, WIDTH and CAPJOIN. Pure field bodies contain centreline path operations ending in stroke-only P_END. Genuine solid regions, such as a junction or an active status dot, may use the same ink as the line plus a separate shape cue. Keep substitute double contours out of stroke geometry. |

The specified fresh D width is operand **1** (0.5 grid unit). Explicit operand **2** is one grid unit. ADR 0047 approves the half-grid default and leaves receiver migration pending. On the pilot base, Python `DEFAULT_STATE` and Rust `St::fresh` both still use 2. A proof emits `WIDTH 1` so it can be reproduced on either receiver. The default-width cells on every sheet use the specification value. Legacy symbol bodies, badge drawers and circuit expansion can override it. [ADR 0047 at its decision commit](https://github.com/mattdrum/Scribe/blob/1e2b4accf9cc8b011d291c6f93190ae5f9991d33/docs/adr/0047-v1-default-stroke-width.md) · [Python initial state](../../scribe/scribe/format.py) · [Rust initial state](../../app/core/src/view.rs)

The `USE` scale transforms the stroke along with the artwork. To set optical size independently, the authoring helper quantizes the master to the requested size when defining it, then emits a unit-scale `USE`. Repeated placements reuse the same definition. The thin proof places the same centreline on a four-times-finer design grid and renders it to the same viewport. WIDTH 3 on that grid produces a three-eighths-unit stroke. A smaller scale inside USE would hit the reference backend’s half-unit minimum. The 13 px HAM sheets flag each thin specimen whose darkest or lightest pixel falls below 3:1 against the paper. At a quarter-unit stress weight, 161 of 228 specimens miss that threshold. On a one-pixel-density legend use the half-grid default as the starting hint. Confirm recognition from the actual glyph at the target size. [Encoding and transforms](../../spec/scribe-1.0.md) · [Pilot helper](../../scribe/scribe/fieldicons.py)

## Ink, paper and semantic colour

Use the document’s `ink` role. On the modern paper it is `#1b2733` and on dark paper it is `#e6edf3`. An author applies the selected paint outside the symbol. Starter badges use paper, ink and accent for the field, silhouette and secondary cue. A bare schematic receives document ink from the caller or the higher-contrast of the two ink roles against the current paper. A custom schematic body keeps its explicit paints. [Starter roles](../../scribe/scribe/themes.py)

| Authoring role | Light / contrast on #ffffff | Dark / contrast on #111820 | When it carries meaning |
|---|---|---|---|
| medical | #9c2540 / 7.63:1 | #ff9da9 / 9.06:1 | Legacy first aid and aid-station markers. Preserve the cross or tent cue. |
| hazard | #795400 / 6.82:1 | #ffcf5a / 12.19:1 | A caution cue on a marked hazard; use an explicit modifier for an assessed severity. |
| status-open | #14633d / 7.29:1 | #81d6a2 / 10.27:1 | Open or low severity, green family. |
| status-alert | #215e94 / 6.79:1 | #83baf0 / 8.72:1 | Low-to-medium severity or alert, blue family. |
| status-moderate | #795400 / 6.82:1 | #ffcf5a / 12.19:1 | Medium severity or moderate damage, yellow family. |
| status-watch | #984100 / 6.79:1 | #ffab68 / 9.59:1 | Medium-to-high severity or watch, orange family. |
| status-closed | #a32938 / 7.16:1 | #ff9a9e / 8.82:1 | High severity or closed, red family. |
| status-extreme | #7c278e / 8.27:1 | #e6a3ef / 9.23:1 | Extreme severity, purple family. |

These are named pilot colours measured by WCAG relative luminance. A station must carry its chosen paint in the document. For an incident-specific status, verify the owning agency’s NAPSG crosswalk before assigning a colour. The pilot does not manufacture status from a legacy feature ID. The six optional status roles follow the NAPSG hue sequence with contrast-adjusted local values. Preserve the source code and published swatch when an agency requires exact interchange. On the map, use a diamond for an emergency hazard and a triangle for an issued public warning. Rounded rectangular frames distinguish fixed infrastructure or deployable resources by their interior pictogram. A circle can mark a relatively fixed incident resource. The ICP keeps its established diagonally divided rectangle. An H identifies a hospital, a standalone cross identifies first aid and a cross inside a tent identifies a field aid station. Labels and geometry distinguish all three in monochrome. [NAPSG incident symbol guideline](https://www.napsgfoundation.org/wp-content/uploads/2015/10/IncidentSymbol_Guideline_20160830_v2.0_PDF.pdf)

## Ham accuracy

- Count the parasitic elements on a Yagi. Draw one longest reflector, an interrupted driven element and progressively shorter directors, all supported by a boom. Preserve the feed split at legend size. A log-periodic has a tapered array with a feed structure along its length.
- Show the ends, feed and support of a wire antenna. A centre-fed dipole has symmetric arms and end insulators. An OCF dipole moves the feed off centre. The original Windom has a single-wire tap. An EFHW has an end matching unit. Preserve the closed return on a folded dipole, tuning gap on a magnetic loop, and open ends on a Moxon.
- Ground-plane verticals show radials. Mast, tripod, crank-up, hinged and guyed supports need different load paths. Place the remote anchors away from the foot of a guyed mast. A dish feed faces its reflector and has support struts.
- Separate electrical diagrams from installation drawings. Use established IEC/ARRL topology where it applies. For a mechanical item without a standard circuit glyph, show the load path, feed path or functional arrangement. A pictorial should identify the physical item from its front, profile or mounting. Keep manufacturer marks and model-specific styling out of the geometry.
- Manual tuners have adjustment knobs, automatic tuners have a tune control and status display, and an SWR/power meter has a scale and pointers. A rotator drive mounts in line with a mast. Its controller has a bearing indicator and direction controls. Show the port symmetry of a balun and the common return of an unun. These cues must survive before fine panel detail is added.

Each drawing’s cue and source subject appear on the [equipment sheets](../review/icon-pilot/HAM.md). The drawings are original interpretations. The circuit references guide function and terminal arrangement. An enclosure drawing does not imply compliance with an IEC glyph number. [ARRL Antenna Book, subject index](https://www.arrl.org/arrl-antenna-book) · [Antenna Book technical references](https://www.arrl.org/arrl-antenna-book-reference) · [ARRL Handbook contents](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf) · [IEC 60617](https://webstore.iec.ch/en/publication/2723)

## Identity and compatibility

The editor’s symbol review illustrates a real placement failure: a missing-symbol box appeared where the intended geometry should render. Verify every candidate through an encoded and decoded S definition plus D use. Preserve the distinction between placement IDs, waypoint indices, APRS/GPX aliases, font addresses and schematic type indices. The two ham varieties share one authoring name. Permanent registration and alias handling require a decision before a library revision. [Editor before](../review/editor-symbols/before.png) · [Editor after](../review/editor-symbols/after.png) · [Proposed ADR](../adr/proposed-field-icon-families.md)

## Place a pilot icon

This uses the current document’s paper and ink. The geometry helper leaves both paints and stroke widths under the author’s control. The second placement reuses the first definition.

~~~python
from scribe import fieldicons, themes
from scribe.builder import Builder

theme = themes.get("dark")
drawing = Builder(100, 48, bg=theme["colors"]["paper"])
drawing.style(stroke=fieldicons.paint_for(129, theme), width=0.5, capjoin=5)
fieldicons.place(drawing, 129, 24, 24, size=26, variety="stylized")
fieldicons.place(drawing, 539, 72, 24, size=26, variety="stylized")
~~~

The Python builder accepts widths in grid units and historically elides a one-grid setting. For an unambiguous explicit wire operand in a proof or compatibility-sensitive stream, use the raw WIDTH operation as the proof generator does.
