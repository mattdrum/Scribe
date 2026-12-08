# Map markers and station equipment

[49 map marker comparisons](MAPS.md) · [13 px keys including casing](BOXED.md) · [New tubes, RF parts and equipment](NEW.md) · [ADR 0047 visual impact](DEFAULT.md)

Start with the same fire engine on four real terrain backgrounds. Each group shows the issued V1 marker, the #97 line drawing and the filled compound. Within each column, sizes increase from 13 to 26 to 44 px. The light and dark themes each have thin, default and heavy rows.

![Fire engine on contour, light, dark and shaded terrain maps](sheets/marker-547.png)

The map layer uses a semantic face, a two-tone casing and an inner line glyph. A pin registers its painted tip on the coordinate. The other 48 markers register their centres. USE 539 draws the same five-element Yagi master as 129 inside a radio marker. Its waypoint index remains 27, with its original APRS and GPX mappings. The registered bodies and their hashes retain their issued identities. Encoded replacement artwork travels with the drawing under local IDs. [Design conventions](../../design/ICON-SYSTEM.md) · [Proposed library decision](../../adr/proposed-waypoint-marker-library.md) · [Registered identities](../../../spec/appendix-libraries.md)

### Visibility on terrain

We compared each rendered marker to the exact underlying pixels. The measured area is the number of pixels with WCAG relative luminance contrast of at least 3:1 against that same point on the map. Each candidate must match or exceed **both** baselines for every background, theme, size and stroke. Candidate faces use named light/dark semantic values chosen against a sample of the underlying terrain. Glyph and casing roles provide a second contrast boundary. The imagery-like treatment is hillshade computed from actual elevations. [NASA/NGA source crop](../../../scribe/layers/dem/README.md)

- All **3,528** nominal-size comparisons passed. Map size follows the issued library’s 32-unit design envelope. As with an outlined road or a map label, exterior casing can extend past the nominal size.
- All **1,176** fixed-box comparisons passed. Here the entire coloured footprint, including antialiasing, fits in 13 × 13 device pixels. The key uses an opaque knockout behind the class frame. A coarse grid and simplified vehicle details simplify the tiny interiors.
- The 3/8-grid row records below-floor behaviour at 13 px. The supported default is half a grid unit. Pixel area measures detection against the map. The sheets let a reviewer judge feature identification, including whether the aid station reads differently from a hospital. [Nominal measurements](visibility.csv) · [Fixed-box measurements](boxed-visibility.csv)

### Recognition at 13 device pixels

Read the eight numbered keys before opening the answer. Each has the native 13-pixel footprint beside a nearest-neighbour enlargement of those same pixels. The upper and lower rows use the light and dark themes with the supported half-grid stroke.

![Eight numbered fixed-size map keys](sheets/recognition.png)

<details><summary>Answer key and visual findings</summary>

1. Hotel. Both uprights and the H crossbar survive.
2. Yagi. The compact key uses a horizontal boom and three shortening elements. At 26 px the five-element master returns.
3. APRS digipeater. The solid five-point APRS star is visible inside its frame.
4. Repeater. The compact key uses an upright mast and two detached radio arcs. Larger placements retain the full lobes.
5. Fire engine. The face is red on both papers. The cab and wheels read more readily than the ladder rungs.
6. Aid station. The peaked tent is the strongest cue. Its small medical cross loses definition first.
7. Hospital. The roof and central medical mark separate the building from the hotel's H.
8. First aid / red cross. The isolated cross has neither tent nor roof.

Both compact radio keys use contrast-resolved on-face ink, separate from the casing. The registered bodies and default stroke width are unchanged. This is a visual inspection of the rendered keys; use a label if native-size identification matters. Independent operator identification remains a review question.

</details>

### Electrical and site additions

The pack adds **20 electrical parts**, **37 site-equipment drawings**, **five RF hardware pictorials** and **one transmitting-tube pictorial**. The electrical pack distinguishes the centre-tapped 12AX7 base from the shielded 6DJ8 base. The two-terminal RF load exposes its return, complementing the existing one-port dummy load. The 19-inch module faces share a common width, with height set to 1.75 inches per rack unit. Each new drawing has its identifying cue and a technical reference on the equipment page. [New drawings and references](NEW.md)

![Rack and enclosure drawings on both papers](sheets/new-64.png)

Open the [geographic waypoint drawing](waypoints.sbrd), the [electrically connectable SCHEM drawing](parts.sbrd) or the [site and RF equipment drawing](equipment.sbrd) in SCRIBE. The geographic example includes all 49 WPT data records. The electrical parts use §16.4 tag-2 types 1024–1043, declared inside their document. The equipment example assigns local S IDs 64–106. Code that places an equipment icon in another document reuses the body or returns an available local ID. No new permanent format allocation is needed.

The packaged SPICE download test now expects the Modern-ink viewer behavior introduced in #97. This changes the test expectation only.

### Authoring

~~~python
from scribe.builder import Builder
from scribe.maps import MapBuilder
from scribe import mapmarkers, siteicons
from scribe.schematic import schem, siteparts

drawing = Builder(320, 240)
drawing.cur.add("WIDTH", 1)
chart = MapBuilder(drawing)
chart.view(0, 0, 320, 240, bounds=(41.78, -72.83, 41.62, -72.63))
chart.waypoint(41.70, -72.73, sym="yagi", marker_theme="dark", marker_size=13)
mapmarkers.place(drawing, siteicons.marker(72), 28, 28, 13, theme="dark", boxed=True)

circuit = schem.Schematic()
duplexer = siteparts.install(circuit, 1030)
circuit.add(duplexer, 0, 0, key="DUP")
~~~

The coordinates are a fictional exercise around Newington, Connecticut (grid FN31), not a navigational chart.

The optional theme on `MapBuilder.waypoint` emits a geographic placement along with the ordinary WPT record. Use that placement once. Existing MWPT continues to render the stock library from the waypoint index. Lower-level callers can use `Builder.geomark` with a permanent USE ID or `mapmarkers.place` with canvas coordinates. The optional `underlay` argument describes local map colour, and `role` and paint overrides apply to one placement. V1 inherits one fill and one stroke. The author binds the other paints into an ordinary, scoped compound definition. [SYMDEF, USE and GEOMARK](../../../spec/scribe-1.0.md) · [Authoring code](../../../scribe/scribe/mapmarkers.py)

### Byte costs and reproduction

The cost table measures differences between uncompressed SCRIBE files at (0,0), including any new palette, S chunk, chunk framing and checksums. “First” is one definition plus first placement. “Repeat” is a second placement in the same drawing. The baseline for a changed waypoint is its installed USE. For a new SCHEM part the baseline is an empty SCHEM, and for a new equipment drawing it is an empty canvas. SCHEM retains its standard grid body irrespective of output size. The equipment drawings are quantized at their target optical size. [Byte deltas by ID and size](costs.csv)

~~~sh
PYTHONPATH=scribe python tools/render_map_site.py
PYTHONPATH=scribe python tools/measure_icon_default.py /tmp/python-impact.csv
python tools/check_slot_budgets.py
~~~

The sheet builder decodes each encoded specimen and draws it through the reference Cairo interpreter. Pillow composites the resulting alpha with the elevation raster and adds the labels. The script checks both visibility comparisons and detects empty or cropped artwork. It requires the project’s Python rendering dependencies, NumPy, Pillow and DejaVu Sans.
