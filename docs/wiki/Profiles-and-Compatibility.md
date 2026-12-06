# Profiles and compatibility

<!-- wiki-legacy-generated:start -->
<a name="166-receivers-without-schem-normative"></a>
<a name="18-conformance-profiles"></a>
<a name="19-mismatch-algorithm"></a>
<a name="23-versioning-and-extension-policy"></a>
<a name="2810-compatibility-and-the-mismatch-policy"></a>
<a name="294-receiver-behaviour-normative"></a>
<a name="304-receiver-behaviour-normative"></a>
<a name="31-stream-header-versions-and-capabilities"></a>
<a name="311-capability-classes-the-position-of-a-bit-decides"></a>
<a name="316-capability-bit-and-receiver-behaviour-normative"></a>
<a name="6-progressive-render"></a>
<a name="9-other-commands-and-what-is-core-vs-extension"></a>
<a name="capability-bits"></a>
<a name="capability-bits-the-position-decides-the-class"></a>
<!-- wiki-legacy-generated:end -->

**Core, Standard, and Full are proposed presentation levels**, not new wire versions or a guarantee that an app with one label supports every feature. See the [V1 spec review](https://github.com/mattdrum/Scribe/pull/64) for its exact proposal and open qualification gates.

- **Core** is the usable baseline: standard drawing instructions and readable fallbacks or notices for content it cannot display.
- **Standard** adds richer display for supported features. A Core viewer should still be able to see a meaningful fallback where the document provides one.
- **Full** adds broader presentation support. It is not a blanket promise that a viewer can edit, export, or transmit everything it opens.

For each feature, check five things independently: **preserve**, **display**, **edit**, **export**, and **transmit**. An app can preserve content it cannot display. A screenshot can omit fields or pages that survive in the original. A visible preview is not proof the app can export complete data. Keeping the original is wise when a notice marks any part incomplete.

Missing cosmetic assets and unsupported required semantics are different. Where an applicable fallback and its boundaries are known, it can render without pretending the unsupported part succeeded. Independent content can survive a localized failure. See the [format reference](Format-Reference) rather than treating this summary as a decoder rule.
