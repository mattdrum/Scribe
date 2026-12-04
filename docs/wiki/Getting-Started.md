# Getting started

## Open a file in the browser

From the repository root:

```sh
python3 -m http.server 4173 -d app/web
```

Open [localhost:4173](http://127.0.0.1:4173). Save [this 163-byte synthetic radar animation](../../samples/gallery/anim_radar/anim_radar.sbrd) locally, open it in the viewer, and use playback. The sample depicts no real station, radar returns, or incident.

## Use the reference CLI

Create a virtual environment from the root of the checkout and install the dependencies. The reference renderer may also need system Cairo libraries; see the [test workflow](../../.github/workflows/test.yml) for the Linux setup used in CI.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -c scribe/constraints-alpha.txt -r scribe/requirements.txt
python scribe/scribe.py info samples/gallery/anim_radar/anim_radar.sbrd
python scribe/scribe.py render samples/gallery/anim_radar/anim_radar.sbrd radar.png
```

On Windows, activate with `.venv\\Scripts\\Activate.ps1`. The PNG is a still; use the browser viewer for playback. The [viewer build guide](../../app/README.md) covers rebuilding WASM and desktop/mobile development.

Next: [Concepts](Concepts.md) or [Editor](Editor.md).
