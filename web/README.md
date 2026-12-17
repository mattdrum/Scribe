# SCRIBE alpha preview

One page is the viewer and the Designer. No server. The Rust core in `app/core` is compiled to WebAssembly by `scribe-wasm/`, with the pinned Natural Earth pack and U.S. Census state, county, and place data included. After installation the labeled basemap works offline on the first map you open. Online, the apps add USGS topo tiles by default. Choose **Save this area’s detail offline** to store the current USGS tiles, or **Built-in map only** to use the bundled vectors. These display choices live on the device.

Choose **New card** to pick a template, style and theme from thumbnails, then enter the callsigns and signal reports. **Change look** in the Template library reopens the picker and keeps what you typed. **Place symbol** lets you tap a deployed radio symbol onto the preview. **Save** keeps the base as a compact starter-pack reference. Reopen the card to edit its fields, or choose **Customize** for an editable drawing.

```
rustup target add wasm32-unknown-unknown
# wasm-bindgen 0.2.100 on PATH, matching the crate
# optional: wasm-opt from binaryen
node web/build.mjs --parity
python3 -m http.server 4173 -d web/dist
```

Open `http://127.0.0.1:4173`. `--parity` checks that four samples rasterise to the same pixels as the native renderer.

GitHub Pages publishes `web/dist` from `.github/workflows/pages.yml` on pushes to `main`. In the repository settings, set **Pages → Build and deployment → Source** to **GitHub Actions**. The workflow does not change that setting.

For a two-device bench or handheld test, open **Handheld radio** and follow the [pre-alpha FM test steps](../app/fm-browser/README.md). The radio controls send the current SCRIBE file and offer a received bulletin for opening.

## Add audio in Designer

Choose **Insert → Audio or CW clip…**. Select **Library tune** to search by title, category or occasion and adjust the tempo. Select **Tone** to set frequency, duration, volume and waveform. **Listen** previews the selected clip locally. **Insert** adds a separate clip to the card. Clips start together and mix during playback. Undo removes the last insertion.

The [100-entry catalog](tune-catalog.mjs) includes the source and license for each entry. It uses the [starter catalog and score data](https://github.com/mattdrum/Scribe/tree/1a0f14b6116ca7c92ee204b731fc1f81aab294d9/proposals/tunes-0.2/library) from the tunes proposal. Cards carry the existing audio events so current receivers can play them without installing a library. This uses more bytes than the proposed tune IDs. Check applicable radio rules before sending music.
