# Maps

SCRIBE can carry map content such as waypoints, tracks, route lines, sectors, labels and scale. The recipient’s app draws that content; [ADR 0006](https://github.com/mattdrum/Scribe/blob/main/docs/adr/0006-receiver-side-basemap.md) describes the receiver-side basemap model. The imagery behind it is separate unless a particular document actually contains an image.

1. Open the route or map sample from the [route example](Samples-Gallery#route).
2. Check that both endpoints, the route itself and the legend or scale are visible. A grid locator describes an area, not an exact position; a route drawn between grid centers shows a geographic approximation, not a track someone traveled.
3. Try the plain background or an offline basemap if your viewer offers one. Details such as country borders or satellite imagery depend on the local layer. If tiles are missing, do not mistake that for a missing marker.
4. Keep the native file if the routes and markers need to stay editable. The exported picture is a view, not a transport.

The app handles attribution for the layers it draws. The draft renderer attribution policy places Natural Earth credit in About. When OSM or OpenTopoMap tiles are shown, their attribution belongs in a visible page footer outside the card; an exported page using those tiles needs the credit and file metadata. A credit-free export uses a plain background or Natural Earth. Verify export support in the app you are using. The sent coordinates, route and markers do not contain attribution text. See [About and credits](About) for data sources and [hands-on examples](Hands-On) for an offline exercise.
