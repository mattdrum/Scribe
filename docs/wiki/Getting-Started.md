# Getting started

## Open a SCRIBE file

1. Download a native .sbrd from [examples](Samples-Gallery). A safe first file is the [synthetic radar animation](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/animation.sbrd?raw=1).
2. In the [hosted browser viewer](https://mattdrum.github.io/Scribe/), select **Open** and choose the file. Read any notices before treating the display or export as complete. No account, audio input, or radio is needed to open a local file.
3. Alternatively, start a local HTTP server from the root of a checkout. Then open [localhost:4173](http://127.0.0.1:4173) and choose the file. Use HTTP rather than opening `index.html` directly.

   ```sh
   python3 -m http.server 4173 -d app/web
   ```

## Render from the command line

<!-- wiki-legacy-generated:start -->
<a name="11-assembly-language-scribe-asm"></a>
<a name="20-assembly-grammar"></a>
<!-- wiki-legacy-generated:end -->

Use Python 3.12+ from a checkout. The [reference implementation guide](https://github.com/mattdrum/Scribe/blob/main/scribe/README.md) lists prerequisites, including Cairo.

```sh
python -m pip install .
scribe info docs/media/readme-v2/animation.sbrd
scribe render docs/media/readme-v2/animation.sbrd radar.png
```

The PNG is a still. Keep the editable .sbrd.

## Test builds

Use the [application build guide](https://github.com/mattdrum/Scribe/blob/main/app/README.md) to choose an artifact for an exact commit. A draft build is not a release. On Android, verify the application ID and signing certificate before attempting an in-place update. If they differ, don't uninstall a copy that contains saved work just to test another APK.

[Hands-on examples](Hands-On) · [Viewer and editor](Editor) · [Format reference](Format-Reference)

<!-- wiki-legacy-generated:start -->
## Legacy section links

<a name="1-design-principles"></a>

Continue at [Concepts: a document not a screenshot](Concepts#a-document-not-a-screenshot).

<a name="14-conformance"></a>

Continue at [Format Reference: measured behavior and vectors](Format-Reference#measured-behavior-and-vectors).

<a name="18-conformance-profiles"></a>

Continue at [Profiles and Compatibility: profiles and compatibility](Profiles-and-Compatibility#profiles-and-compatibility).
<!-- wiki-legacy-generated:end -->
