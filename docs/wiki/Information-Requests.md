# Public information requests

An offline station can ask an internet-connected SCRIBE station for a forecast, weather map, propagation outlook or headlines. Agree on the gateway callsign and radio channel first. Both ends use the existing FM bulletin transport.

## Request a bulletin

1. Open the SCRIBE desktop or Android app and enter your callsign in the FM panel. Open **Information requests and automatic replies**.
2. Choose a product and enter the gateway callsign, including its suffix if it uses one. A local forecast or map also needs a five-digit U.S. ZIP code. Keep any leading zero.
3. Choose **Send request and listen**. The app starts the receiver and sends the request. Leave it listening. The arriving reply opens as a SCRIBE document and can be saved.
4. On the website, **Information requests → Request a radio bulletin → Save request** creates the same file. Transfer it to the FM app, open it, choose **Listen**, then **Send bulletin**. A loaded website or a locally served copy can open the returned file offline.

## Run the gateway

Connect the radio’s receive and transmit audio and set its VOX so the reply audio keys the transmitter and the radio returns to receive afterward. Use the FM panel’s level test to check the path. In the FM app, set your station callsign and audio path, enable **Answer information requests while listening**, and choose **Listen**. The app answers complete requests addressed to that exact callsign. To offer local or regional headlines, enter a public HTTPS RSS or Atom URL in **Gateway news feed**. The station selects the feed and receives titles and dates from it. Use a feed you can redistribute that allows cross-origin reading by the app. Each requester supplies only a product, destination and, when needed, ZIP. Stop listening or clear the checkbox to stop answering new requests.

| ID | Product | Reply contains | Cache fallback |
|---:|---|---|---|
| 1 | Weekly forecast | Up to 14 remaining NWS day and night periods, temperatures, units and short forecasts for the point at the ZIP’s representative coordinates | Up to 12 hours, within the first returned period |
| 2 | Local weather map | Vector map of up to six reporting stations near the ZIP, with temperatures in °F, observation times in UTC, a north arrow and scale | Each observation must still be under 3 hours old |
| 3 | HF propagation outlook | NOAA’s three-day space-weather outlook, including geomagnetic activity and solar radiation and radio-blackout outlooks | 12 hours |
| 4 | NASA news headlines | Up to six dated NASA news release headlines from RSS | 24 hours |
| 5 | Significant earthquakes | Up to six dated events from the USGS weekly significant-earthquake Atom feed | 6 hours |
| 6 | Gateway news headlines | Up to six headlines from the gateway operator’s configured RSS or Atom feed, identified by feed title and host | 12 hours |

The gateway checks online first. A fallback reply says **Cached copy fetched** and retains the original retrieval time. When neither source is usable, it returns a short **Source unavailable** reply linked to the request. The weather map plots measured station temperatures. A ZIP identifies an approximate location, and the number of stations depends on recent observations. The HF product describes space-weather conditions affecting radio paths.

[ZIP coordinates](https://api.zippopotam.us/) · [NWS API](https://www.weather.gov/documentation/services-web-api) · [NOAA three-day forecast](https://services.swpc.noaa.gov/text/3-day-forecast.txt) · [NASA RSS](https://www.nasa.gov/news-release/feed/) · [USGS Atom feed](https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_week.atom)

## Recorded example

A gateway lookup for ZIP 10001 on December 3, 2026 returned 14 forecast periods. The 21-byte forecast request fit in one 85-byte-mode FM data frame. The local map reply placed six measured temperatures at their stations’ coordinates. The example map request and reply share the same message reference. Open either file offline. [Map request](../../samples/info/weather-map-request-10001.sbrd) · [Map reply](../../samples/info/weather-map-10001.sbrd) · [Rendered map](../review/editor/weather-map-reply.png)

## Wire format, version 1

Requests use the canonical v1 stream header (capabilities 0, library set 1) and a single uncompressed ancillary `x` chunk, extension 69. The file form adds the usual eight-byte magic. The extension payload contains one version byte (1), one product ID, four random nonce bytes, the optional ZIP, then the uppercase destination callsign as ASCII to the end of the chunk. IDs 1 and 2 have a three-byte big-endian integer ZIP in 0–99999, displayed as five digits. The destination has 1–9 alphanumeric characters plus an optional slash and 1–15 alphanumeric suffix characters. Receivers verify the frame CRC and accept only the defined product and exact layout. Each new request gets a fresh nonce. Repeated reception of the same request from the same sender in a gateway session is suppressed for up to 30 minutes (512 retained entries).

For ZIP `02108`, gateway `W1GW` and nonce `00010203`, the complete forecast request stream is 21 bytes:

```
010001780e4501010001020300083c573147570be0
```

Its eight-byte SCRIBE ID is `7a19d081b19ca869`. A gateway replying to `K1ABC` puts `1c7a19d081b19ca869054b31414243` in the normal `p` chunk (reply relation, eight-byte parent ID and origin). The radio preamble and suffix supply the requester callsign. Replies render independently using the standard text, map and marker encodings. They carry the source, time and returned values. A receiver with the parent can associate them through §28. The standalone viewer identifies the parent above the title. Replies carry no request extension, so receiving a reply cannot trigger another automatic reply.
