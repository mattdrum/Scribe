# F03: GPX application completeness fixture

The original external report described a four-point route, Gate → Pond →
Grove → Finish. Its sample ZIP was not available. This fictional reconstruction
pins the described order and adds a shared waypoint, an inline point, a
standalone waypoint and a two-segment track. Coordinates are synthetic.
Run `PYTHONPATH=scribe python3 conformance/app/make_route_fixture.py` to regenerate.

The Python CLI and native Rust tests use the same wire document and assert
coordinates, names, waypoint comment/elevation, route point order and track
segment boundaries using a separate XML parser. The Playwright test validates
the actual GPX downloaded from the packaged browser, not a WASM buffer returned
by a test hook. In CI the downloaded file is also validated using TopoGrafix's
[GPX 1.1 schema](https://www.topografix.com/GPX/1/1/gpx.xsd), pinned by SHA-256.

The packaged button is explicitly labeled **GPX geometry only**. It exports
geographic waypoints, routes and track segments with available names, waypoint
comments and elevation. It does not export timestamps, symbol selections,
closed-route flags or other SCRIBE objects. It cannot export a partial delivery
or ambiguous, incomplete or unsupported geography (e.g. a missing waypoint
reference or non-WGS84 coordinates); the UI disables that download.
