# Maps

## Map objects and route overlays

<!-- wiki-legacy-generated:start -->
<a name="15-maps-waypoints-routes-tracks-areas-and-map-tools"></a>
<a name="151-records"></a>
<a name="1511-declination-true-grid-and-magnetic-north"></a>
<a name="152-projections-mapview-proj"></a>
<a name="153-drawing-ops"></a>
<a name="157-geodesy"></a>
<a name="158-precision-selector"></a>
<a name="159-datums"></a>
<!-- wiki-legacy-generated:end -->

SCRIBE can carry map content such as waypoints, tracks, route lines, sectors, labels and scale. The recipient’s app draws that content; [ADR 0006](https://github.com/mattdrum/Scribe/blob/main/docs/adr/0006-receiver-side-basemap.md) describes the receiver-side basemap model. The imagery behind it is separate unless a particular document actually contains an image.

1. Open the route or map sample from the [route example](Samples-Gallery#route).
2. Check that both endpoints, the route itself and the legend or scale are visible. A grid locator describes an area, not an exact position; a route drawn between grid centers shows a geographic approximation, not a track someone traveled.
3. Try the plain background or an offline basemap if your viewer offers one. Details such as country borders or satellite imagery depend on the local layer. If tiles are missing, do not mistake that for a missing marker.
4. Keep the native file if the routes and markers need to stay editable. The exported picture is a view, not a transport.

## Receiver-side basemaps and credits

<!-- wiki-legacy-generated:start -->
<a name="1510-layers-basemap-data-stays-at-the-receiver"></a>
<a name="imagery-credits"></a>
<!-- wiki-legacy-generated:end -->

The app handles attribution for the layers it draws. The draft renderer attribution policy places Natural Earth credit in About. When OSM or OpenTopoMap tiles are shown, their attribution belongs in a visible page footer outside the card; an exported page using those tiles needs the credit and file metadata. A credit-free export uses a plain background or Natural Earth. Verify export support in the app you are using. The sent coordinates, route and markers do not contain attribution text. See [About and credits](About) for data sources and [hands-on examples](Hands-On) for an offline exercise.

<!-- wiki-legacy-generated:start -->
## Legacy section links

<a name="155-gpx-and-kml"></a>

Continue at [Editor: saving and exporting](Editor#saving-and-exporting).

<a name="156-conformance-for-maps"></a>

Continue at [Format Reference: measured behavior and vectors](Format-Reference#measured-behavior-and-vectors).

<a name="154-symbol-library-10-map-symbols-v1"></a>

Continue at [Format Reference: shared resources and registries](Format-Reference#shared-resources-and-registries).
<!-- wiki-legacy-generated:end -->
