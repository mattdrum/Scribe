# Getting started

## Open a SCRIBE file

1. Download the [646-byte practice form](https://raw.githubusercontent.com/mattdrum/Scribe/f7cd078401c9cc46a5484fb607f38d3c476b2f09/docs/media/night-field/examples/ics213.sbrd) or the [556-byte antenna drawing](https://raw.githubusercontent.com/mattdrum/Scribe/f7cd078401c9cc46a5484fb607f38d3c476b2f09/docs/media/night-field/examples/antenna.sbrd). Both files contain demonstration data.
2. From the repository root, run:

   ```sh
   python3 -m http.server 4173 -d app/web
   ```

3. Open [localhost:4173](http://127.0.0.1:4173), select **Open**, and choose the downloaded file. Look at the viewer notices before treating the display as complete. You don't need an account, audio input, or a radio for this.

To try animation, open the [synthetic radar sweep](../../samples/gallery/anim_radar/anim_radar.sbrd). See the [editor guide](Editor.md) for saving and exporting.

## Render from the command line

Use Python 3.12+ from a checkout. The [reference implementation guide](../../scribe/README.md) lists the platform prerequisites, including Cairo.

```sh
python -m pip install .
scribe info samples/gallery/anim_radar/anim_radar.sbrd
scribe render samples/gallery/anim_radar/anim_radar.sbrd radar.png
```

The PNG is a still. The original .sbrd is the editable document.

## Test builds

See the [application build guide](../../app/README.md) and choose a named artifact for the exact commit you mean to test. No build on a separate draft branch is the current release. On Android, compare the new build's application ID and signing certificate before attempting an in-place update. CI pre-alpha APKs can use a different test key on each run. If there's a mismatch, don't uninstall an existing copy with saved work; use a spare device or a separately identified test build.

[Home](Home.md) · [Examples](Samples-Gallery.md) · [Hands-on examples](Hands-On.md) · [Format reference](Format-Reference.md)
