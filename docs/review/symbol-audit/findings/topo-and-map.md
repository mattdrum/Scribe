# Topo and map findings

[Return to the Topo and map sheets](../README.md#topo-and-map). The inventory has per-entry anchors, paint, bounds and byte-cost conventions. [Full CSV](../inventory.csv)

## topo-and-map-01

[View this sheet](../sheets/topo-and-map-01.png)

| ID and name | Verdict | Finding |
|---|---|---|
| <code>USE 134</code> house | **good** | The roof and door survive reduction and the base sits level. |
| <code>USE 135</code> tent | **good** | The triangular roof and central opening distinguish the tent from a triangle. |
| <code>USE 136</code> tree | **good** | The crown and straight trunk keep separate profiles at the smallest size. |
| <code>USE 140</code> globe | **fix** | The meridian and parallels crowd the outer ring at legend size. |
| <code>USE 512</code> pin | **good** | The droplet tapers to the registered location and the head stays visibly above it. |
| <code>USE 513</code> flag | **fix** | The dark pole disappears and hue alone separates this flag from flag&#95;blue. |
| <code>USE 514</code> flag&#95;blue | **fix** | The same pennant as flag loses both outline and blue fill against dark paper. |
| <code>USE 515</code> triangle | **good** | Three straight edges keep the triangle distinct from the summit. |
| <code>USE 516</code> square | **fix** | The blue body and black outline lose contrast together on dark paper. |
| <code>USE 517</code> diamond | **good** | The four corners keep the yellow diamond distinct from the circular dot. |
| <code>USE 518</code> star | **good** | The five points stay legible in both themes with a compact waypoint reference. |
| <code>USE 519</code> dot | **good** | The red disk is compact and centred on the waypoint. |
| <code>USE 520</code> x&#95;mark | **good** | Two diagonal strokes cross at the projected point without a seam. |
| <code>USE 521</code> house | **good** | The roofline and doorway distinguish a residence from a generic square. |
| <code>USE 522</code> car | **fix** | The body remains visible on dark paper while the black wheels disappear. |
| <code>USE 523</code> truck | **fix** | The cab and cargo box read on light paper, but the dark wheels merge with dark paper. |
| <code>USE 524</code> bicycle | **fix** | Both wheels and the frame use black and disappear together on dark paper. |
| <code>USE 525</code> boat | **fix** | The sail survives dark paper more clearly than the blue hull. |
| <code>USE 526</code> aircraft | **fix** | The navy airframe disappears on dark paper and the GPX alias describes a facility. |
| <code>USE 532</code> school | **fix** | The house-like roof and door provide little distinction between a school and a residence. |

## topo-and-map-02

[View this sheet](../sheets/topo-and-map-02.png)

| ID and name | Verdict | Finding |
|---|---|---|
| <code>USE 533</code> tent | **good** | The doorway gives the filled triangle a recognizable campground silhouette. |
| <code>USE 535</code> water | **fix** | The blue water drop loses its outline and fill in the dark legend. |
| <code>USE 548</code> hotel | **fix** | The H can indicate either a hospital or lodging without a legend. |
| <code>USE 550</code> summit | **good** | The second peak and contrasting snowcap distinguish a summit from a triangle. |
| <code>USE 551</code> trailhead | **fix** | The two letters crowd the narrow arrowboard at legend size. |
| <code>USE 552</code> parking | **good** | The large P keeps the parking sign legible inside its square. |
| <code>USE 554</code> fuel | **fix** | The pump window survives but the black hose drops out on dark paper. |
| <code>USE 555</code> food | **redraw** | Three equal strokes inside a plate read as III and provide no identifiable utensils. |
| <code>USE 556</code> restroom | **fix** | The two figure silhouettes are too close to separate reliably at legend size. |
| <code>USE 558</code> grid | **fix** | The black grid loses all of its lines on dark paper. |
| <code>USE 559</code> camera | **fix** | The camera body and lens have little separation in the small dark sample. |
| <code>MROUTE numbers</code> route vertex numbers | **fix** | The numbered disks overlap the route at small size and the numerals need the normal view. |
| <code>MTRACK ends</code> track start and end | **fix** | The start disk and end square have useful shape cues, but shrink to similar points at legend size. |
| <code>MTRACK ticks</code> distance ticks | **fix** | The tick and distance numeral collapse into the line in the small legend. |
| <code>MNORTH</code> north arrow | **fix** | The two-tone arrow is recognizable, but its fixed white backing stands out on dark paper. |
| <code>GEOMARK</code> default dot | **good** | The projected dot is compact and symmetric about the input position. |
| <code>MROUTE</code> route direction | **good** | The midpoint arrow separates the direction of travel from the line. |
| <code>MCOORD</code> coordinate crosshair | **fix** | The crosshair and required coordinate string are too fine at legend size. |
| <code>MTEXT</code> text locator dot | **good** | The filled dot gives a compact locator centred on the text position. |
| <code>MLEGEND 0</code> solid line | **fix** | The solid line uses an opaque legend panel and needs the normal view to read independently of that panel. |

## topo-and-map-03

[View this sheet](../sheets/topo-and-map-03.png)

| ID and name | Verdict | Finding |
|---|---|---|
| <code>MLEGEND 1</code> area patch | **fix** | The area patch uses an opaque legend panel and needs the normal view to read independently of that panel. |
| <code>MLEGEND 2</code> point dot | **fix** | The point dot uses an opaque legend panel and needs the normal view to read independently of that panel. |
| <code>MLEGEND 4</code> dashed line | **fix** | The dashed line uses an opaque legend panel and needs the normal view to read independently of that panel. |

## topo-and-map-04

[View this sheet](../sheets/topo-and-map-04.png)

| ID and name | Verdict | Finding |
|---|---|---|
| <code>MSCALE</code> scale bar | **fix** | The end labels collapse on the small scale bar and its opaque panel breaks the dark theme. |
| <code>MDECL</code> declination diagram | **fix** | The close true and magnetic north rays need the larger view to separate. |
