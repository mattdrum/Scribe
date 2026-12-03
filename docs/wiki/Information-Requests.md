# Public information requests

SCRIBE defines the compact request and the reply document. QUILL owns automatic replies, delivery to the requesting station, and the modem. The QUILL reference gateway in this repository can exchange complete documents with a link adapter or a local file pipeline. Its HF/VHF waveform is still experimental.

## Make a request or preview a chart

1. On the website, open **Information requests → Request a radio bulletin**. In the desktop or Android editor, open **Information request templates**.
2. Choose a product and enter the gateway callsign. For local or regional weather, enter the five-digit U.S. ZIP, keeping any leading zero.
3. **Save request** creates a small `.sbrd` file for QUILL. A link adapter supplies the sender callsign to the gateway. Open the returned document in SCRIBE to read it offline.
4. With internet access, the website’s **Preview reply online** looks up the product and opens an example addressed to **PREVIEW**. You can leave the gateway callsign blank for a preview. You can save it using the editor’s usual download control.

## Available products

| ID | Product | Reply contains | Cache fallback |
|---:|---|---|---|
| 1 | Weekly forecast | Up to 14 remaining NWS day and night periods, temperatures, units and short forecasts for the point at the ZIP’s representative coordinates | Up to 12 hours, within the first returned period |
| 2 | Local weather map | Vector map of up to six reporting stations near the ZIP, with temperatures in °F, observation times in UTC, a north arrow and scale | Each observation must still be under 3 hours old |
| 3 | HF propagation outlook | NOAA’s three-day space-weather outlook, including geomagnetic activity and solar radiation and radio-blackout outlooks | 12 hours |
| 4 | NASA news headlines | Up to six dated NASA news release headlines from RSS | 24 hours |
| 5 | Significant earthquakes | Up to six dated events from the USGS weekly significant-earthquake Atom feed | 6 hours |
| 6 | Gateway news headlines | Up to six headlines from the gateway operator’s configured RSS or Atom feed, identified by feed title and host | 12 hours |
| 7 | Regional surface analysis | WPC analyzed fronts, troughs, highs and lows with central pressure in hPa. Recent station reports supply interpolated 4 hPa isobars when coverage permits | 3 hours maximum, constrained by observation and analysis validity |
| 8 | Regional temperature isotherms | Labeled 5 °F contours interpolated from recent surface observations | Each contributing observation must still be under 3 hours old |
| 9–11 | Regional forecast, days 1–3 | Choose a day to see WPC polygons for rain, showers or thunderstorms, snow, mixed precipitation and possible freezing rain. The legend lists the types present | 12 hours maximum, within the forecast’s valid period |
| 12 | Active NWS alerts | Actual watches, warnings, advisories and statements for the U.S. ZIP reference point. Each alert shows its issuing office, severity, issue and expiry times in UTC, affected area, and a boundary map when available | Positive snapshots only, under 5 minutes and before the earliest alert expiry or event end |

The gateway checks online first. A fallback reply says **Cached copy fetched** and retains the original retrieval time. When neither source is usable, it returns a short **Source unavailable** reply linked to the request. The local station map plots measured temperatures. The regional charts cover the contiguous United States, centered on the requested ZIP. WPC supplies analyzed fronts and forecast area boundaries. SCRIBE derives isotherms and isobars on a regional grid using recent stations in and around the chart. Shared grid edges connect each contour into a path or a closed loop. Hatching on the temperature chart identifies areas outside the station network or with fewer than three nearby reports. Observed and forecast charts report their own source times. A ZIP identifies an approximate location, and the number of stations depends on recent observations. The HF product describes space-weather conditions affecting radio paths.

[ZIP coordinates](https://api.zippopotam.us/) · [NWS API](https://www.weather.gov/documentation/services-web-api) · [NOAA three-day forecast](https://services.swpc.noaa.gov/text/3-day-forecast.txt) · [NASA RSS](https://www.nasa.gov/news-release/feed/) · [USGS Atom feed](https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_week.atom)

[WPC coded surface analyses](https://api.weather.gov/products/types/COD) · [NOAA surface observations](https://mapservices.weather.noaa.gov/vector/rest/services/obs/surface_obs/MapServer/50) · [WPC forecast areas](https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/natl_fcst_wx_chart/MapServer)

## Read the map

Dots mark cities and towns. Heavier lines and uppercase names identify states. Fine lines show counties, parishes, boroughs and other county equivalents. A warning’s colored outline and fill show the area identified in the legend. On the Louisiana example, Blanchard lies inside the warning and Shreveport is just beyond its southern boundary. The ZIP marker locates the point used for the request.

The receiver selects places that fit the view. Regional charts favor larger cities. Local charts have room for smaller towns. The shared Census library supplies those locations and names offline. Every weather map encodes its standard type in the existing map frame. That type selects the outlines and labels, including when the file is reopened offline. A text-only map reply carries its type in ancillary extension 70. [Map library and sources](Maps.md#us-reference-geography)

## Severe weather alert boundaries

Select **Active NWS alerts**, enter a ZIP code, and preview or save the request. NWS tests the ZIP’s representative point. Locations elsewhere in the same ZIP can have different alerts. Each mapped alert has its own shaded area, outline, expiration time, and the NWS protective instruction when supplied.

Storm-based alerts use the issued polygon, including separate areas and interior holes. When NWS supplies a list of affected counties or zones instead, SCRIBE retrieves those official boundaries and simplifies them for display. For an alert listing more than 32 zone URLs, it requests the affected zones containing the ZIP point. A partial map reports how many listed zones it shows. If the boundary service fails, the text and expiry remain readable. [NWS alert documentation](https://www.weather.gov/documentation/services-web-alerts)

The reply records what NWS reported when fetched. A cached alert can have been updated or cancelled since then. An online query with zero active alerts includes its timestamp. A failed lookup can return a recent positive snapshot or a source-unavailable message.

## QUILL gateway

A QUILL link adapter delivers complete messages to the gateway. The gateway checks the destination callsign, suppresses duplicate receptions, obtains the requested bulletin and queues its reply for the original sender. Opening a SCRIBE document or previewing a chart leaves the radio idle. The existing manual FM bulletin tool is independent of this service.

To run the gateway locally, use Node 22 or newer and install its XML feed parser with `npm ci --prefix quill/gateway`. Each line of standard input contains a JSON object with `sender` and a base64 SCRIBE `document`. Each output line contains a `destination` and a base64 reply `document`. An optional `--feed` sets the operator’s public HTTPS RSS/Atom source, and `--cache` saves complete products across restarts. The following example submits the recorded request as K1ABC to gateway W1GW and saves its fresh reply:

```sh
node -e 'const b=require("node:fs").readFileSync("samples/info/weather-map-request-10001.sbrd"); console.log(JSON.stringify({sender:"K1ABC",document:b.toString("base64")}))' |
  node quill/gateway/run.mjs --callsign W1GW --cache weather-cache.json |
  node -e 'let s=""; process.stdin.on("data",c=>s+=c).on("end",()=>require("node:fs").writeFileSync("reply.sbrd",Buffer.from(JSON.parse(s).document,"base64")))'
```

The in-process adapter exposes `attachInformationGateway({link,station,encode,lookup})`. The link subscribes to complete documents with `onDocument(callback)` and accepts addressed replies with `sendDocument({destination,document})`. Detaching the gateway cancels queued replies. The link implementation controls transmission timing and modem hardware. [QUILL gateway adapter](../../quill/information-gateway.mjs)

## Recorded examples

A gateway lookup for ZIP 10001 on December 3, 2026 returned 14 forecast periods. The forecast request occupied 21 bytes in stream form. The local map reply placed six measured temperatures at their stations’ coordinates. The example map request and reply share the same message reference. Open either file offline. [Map request](../../samples/info/weather-map-request-10001.sbrd) · [Map reply](../../samples/info/weather-map-10001.sbrd) · [Rendered map](../review/editor/weather-map-reply.png)

The regional samples show the same Iowa ZIP as a [surface analysis](../review/editor/regional-surface.png), [temperature chart](../review/editor/regional-isotherms.png), and [day-one forecast](../review/editor/regional-forecast.png). All three are available as SCRIBE documents in the website’s Samples menu. The saved 5 °F chart uses 536 regional station reports. Decoding its 13 contour paths gives eight curves with both ends on the map boundary and five closed loops.

The recorded Louisiana flash flood warning uses the NWS storm polygon. The Alaska wind advisory uses a named forecast zone. [Warning map](../review/editor/flash-flood-warning.png) · [Download warning](../../samples/info/flash-flood-warning-71009.sbrd) · [Advisory map](../review/editor/wind-advisory-zone.png) · [Download zone advisory](../../samples/info/wind-advisory-99689.sbrd)

## Wire format, version 1

Requests use the canonical v1 stream header (capabilities 0, library set 1) and a single uncompressed ancillary `x` chunk, extension 69. The file form adds the usual eight-byte magic. The extension payload contains one version byte (1), one product ID, four random nonce bytes, the optional ZIP, then the uppercase destination callsign as ASCII to the end of the chunk. IDs 1, 2 and 7–12 have a three-byte big-endian integer ZIP in 0–99999, displayed as five digits. The destination has 1–9 alphanumeric characters plus an optional slash and 1–15 alphanumeric suffix characters. Receivers verify the frame CRC and accept only the defined product and exact layout. Each new request gets a fresh nonce. Repeated reception of the same request from the same sender in a gateway session is suppressed for up to 30 minutes (512 retained entries).

For ZIP `02108`, gateway `W1GW` and nonce `00010203`, the complete forecast request stream is 21 bytes:

```
010001780e4501010001020300083c573147570be0
```

Its eight-byte SCRIBE ID is `7a19d081b19ca869`. A gateway replying to `K1ABC` puts `1c7a19d081b19ca869054b31414243` in the normal `p` chunk (reply relation, eight-byte parent ID and origin). The transport supplies the requester callsign. Replies render independently using the standard text, map and marker encodings. They carry the source, time and returned values. A receiver with the parent can associate them through §28. The standalone viewer identifies the parent above the title. Replies carry no request extension, so receiving a reply cannot trigger another automatic reply.
