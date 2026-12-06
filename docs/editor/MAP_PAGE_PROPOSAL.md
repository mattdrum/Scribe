# Map page for web and Android

**Proposed for review.** The Map page is a persistent receive log with a geographic view. After a restart, the operator can still see what was received, where, when and from whom.

## Map and receive log

Plot every successfully decoded message with a usable position as it arrives. A marker contributes a point, a track its ordered vertices, and an area its boundary. A QUILL header grid square contributes a cell footprint at the transmitted precision. Keep a station’s grid distinct from an incident position in its payload. A message without a position remains in the log, without a guessed pin.

Store received originals, source IDs, geometry and receipt times on the device. Each delivery keeps its time and known relay even when a map feature already exists. The time slider and UTC **From / To** filter apply to the map and the log together. **Live** follows new arrivals. While reviewing an earlier window, keep logging and preserve the operator’s position in time. The map and log select each other.

| Layer | What the operator sees |
|---|---|
| **SAR** | Incident markers, ordered tracks and search segments or areas. Show the age of the latest report. Fade stale geometry and label it “Stale” so it remains identifiable and selectable. |
| **Stations** | Distinguish **Heard locally** from **Spotted by** another station. Show call, SNR, band and observation time when available. |
| **QSOs** | Show worked contacts separately from heard-only stations. Local ADIF import/export applies to QSO records. Imported contacts use their logged contact time and position or grid when supplied. Hearing a station alone creates no QSO. |

The web app and Android package both keep Natural Earth available offline by default. Opening, panning, zooming, filtering and following a stored source work offline. Users may select previously cached OpenStreetMap (OSM) or OpenTopoMap (OTM) tiles. Outside cached coverage, fall back to Natural Earth. While provider tiles are visible, show their linked attribution in the page’s bottom corner, outside the map and the card. OTM includes its map-style and underlying data credits. On Natural Earth alone the corner stays empty. [Receiver-side basemap decision](../adr/0006-receiver-side-basemap.md) · [Attribution draft #104](https://github.com/mattdrum/Scribe/pull/104)

## Provenance and sharing

Every feature identifies the **original** station, the **relay** when known, or the **compiler** of a summary. A compiled object can also have a relay. Mark unknown calls explicitly. Open a feature’s thread to see the original, subsequent updates or annotations, and who relayed each receipt. Keep verification with the object it covers. The Exchanges session owns the proposed identity and threading rules. [Exchanges draft #102](https://github.com/mattdrum/Scribe/pull/102)

| Selection action | Result |
|---|---|
| **Forward** | Relay each distinct selected original object once, byte for byte, preserving its originator, ID and signatures. Preview the whole objects being forwarded, including any unselected features they contain. |
| **Send summary** | Compile just the selected points, tracks and areas into **one new multi-point object** under the user’s call, with its own ID. Preserve track order and area boundaries. Each compiled entry carries its source ID or IDs. A source signature stays with its original. |

Selecting a compiled point links back to the matching received object. When the reference identifies a feature in it, the link opens that feature. If several sources contributed, list each link. For a missing source, show its ID and **Source not received**. Resolve it locally when it arrives. An ambiguous ID stays unresolved. The specific encoding of per-entry source associations is a question for wire review. [V1 reference rules, §28](../../spec/scribe-1.0.md#28-references-threads-and-store-and-forward)

Local file export is the default. Reception, ADIF import and map viewing upload nothing. APRS-IS, PSKReporter and any other reporting service start off and require explicit opt-in per service. Switching one off stops further uploads. **Forward** and **Send summary** are explicit sends of the reviewed selection through the chosen transport.

## Wireframes

The desktop view keeps layers, the receive log and the selected feature’s thread visible together. Cached OTM attribution sits in the page footer.

![Web wireframe with SAR, station and QSO layers, a UTC range slider, map selection and a provenance thread](map-wireframes/web-map.png)

On Android, the log and source details use sheets. The first screen uses offline Natural Earth. The second shows a compiled point, its thread and two source states.

| Map and receive log | Selection and sources |
|---|---|
| ![Android Map page with time filter, grid footprint and local receive log](map-wireframes/android-map.png) | ![Android source sheet with compiled and relayed calls, source links, Forward and Send summary](map-wireframes/android-sources.png) |

**Review exercise.** W1QTH sends a signed object containing a point and a track. WA4XAB sends an area. K2XYZ selects all three. **Forward** delivers two byte-identical originals. **Send summary** delivers one object credited to K2XYZ. On a receiver holding only W1QTH’s original, its point and track links open immediately. The area still draws, and its link becomes available when WA4XAB’s original arrives.
