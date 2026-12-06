# Live GitHub wiki publish readiness

**Reviewed December 6, 2026.** [Repository candidate](https://github.com/mattdrum/Scribe/tree/9ef4413bca808c34c389fc3c4f336c56b3a37be5/docs/wiki) at `9ef4413bca808c34c389fc3c4f336c56b3a37be5`; [live wiki](https://github.com/mattdrum/Scribe/wiki) Git HEAD `9d570f381f8af4af7df0fa432b7c2bfffa33e31d`. Report only; nothing was published.

**Ready for Matthew’s separate publication decision after review and green CI.** The original audit found 201 missing legacy fragments across 24 pages. This draft restores all 201 at their original URLs, with links to the corresponding current topics. The rewritten candidate already removes the 25 wrong Home links, legacy external 404 and stale labels; the updated checker guards those fixes. The live wiki has not been changed. The reopened checklist now resolves **201/201** recorded fragments in the proposed pages.

## Every changed page and navigation file

The live wiki has 27 content pages and two special files. The candidate has 39 content pages and the same two special files. `Page-Map` is absent from both publish trees.

| Disposition | Exact wiki slugs or special file names |
|---|---|
| Add (12) | `About`, `Brand-and-Media`, `Card-Types`, `Concepts`, `Contributing`, `Editor`, `Exchanges`, `Format-Reference`, `Hands-On`, `Licensing-and-Amateur-Rules`, `Profiles-and-Compatibility`, `QUILL` |
| Change (29) | `3D`, `Animation`, `Audio`, `Dictionaries`, `Equipment-Dictionary`, `FAQ`, `FM-Bulletin`, `File-Format`, `Getting-Started`, `Glossary`, `Home`, `Lexicon`, `Libraries`, `Maps`, `Mismatch-Policy`, `Opcodes`, `QUILL-HF`, `QUILL-V`, `Records`, `References-and-Threads`, `Registry`, `Samples-Gallery`, `Schematics`, `Scribe`, `Security`, `Starter-Pack`, `Transport`, `_Footer`, `_Sidebar` |
| Remove (0) | None |
| Unchanged (0) | None |

## Broken links and stale paths

- **25 live pages** label a link “Home” but point to the nonexistent `/wiki/SCRIBE-1.0-draft` slug (line 3). GitHub renders it as `internal absent`, then redirects to Home over HTTP so status code alone misses the broken named destination. Affected: `3D.md`, `Animation.md`, `Audio.md`, `Dictionaries.md`, `Equipment-Dictionary.md`, `FAQ.md`, `FM-Bulletin.md`, `File-Format.md`, `Getting-Started.md`, `Glossary.md`, `Lexicon.md`, `Libraries.md`, `Maps.md`, `Mismatch-Policy.md`, `Opcodes.md`, `QUILL-HF.md`, `QUILL-V.md`, `Records.md`, `References-and-Threads.md`, `Registry.md`, `Samples-Gallery.md`, `Schematics.md`, `Security.md`, `Starter-Pack.md`, `Transport.md`.
- Live `QUILL-V.md:37`: the [legacy Federal Register URL](https://www.federalregister.gov/documents/2026/08/14/2026-16615/) returned **404**. At line 36, the [legacy FCC PDF](https://docs.fcc.gov/public/attachments/FCC-23-93A1.pdf) returned **403** from this environment, not a confirmed dead link. The other ten distinct third-party links in rendered live content returned 200 or redirected successfully. These old citations are not carried into the candidate.
- Text-only stale paths, not clickable 404s: `File-Format.md:209,214,345,367,370` cites old `samples/p2/` and `samples/qr/` paths; `Security.md:25` names `SPEC.md`; `Schematics.md:104` names `samples/schematic/catalog_ieee.png`, now `scribe/samples/schematic/catalog_ieee.png`. These old passages are not carried forward.
- **Candidate:** `tools/check_readme_links.py --base HEAD` passed **248 wiki/main links and 101 README URLs**, with zero failures. It checks built-in fragment resolution, native download claims, and the shared gallery generated from README. An anonymous GET also resolved all eleven non-local destinations linked by the candidate wiki: the six eCFR sections, hosted viewer, Yagi attribution, contributor history, and PRs #64/#75. The intentional localhost server link was not treated as a public URL. No live deploy or remote editing was done.

## Stale measurements

| Surface | Live claim | Audited candidate / main |
|---|---|---|
| Home hero | 1,011 B file / 1,003 B stream and old inline hex; PNG 1600×960 and 1,153 KB | **1,014 B file / 1,006 B stream** and **888×533, 155,873 B** PNG. Candidate points to the actual asset and omits the stale hex and PNG claim. |
| Legacy gallery | 71 rows say “stream only.” All 71 differ from the current stream length. **29** still match current file lengths, so are mislabeled; **42** differ even from the file length. **69** PNG lengths drifted. | Replaced by 15 measured README entries and exchanges. Every proposed file/stream total checked against the actual files. |
| Starter Pack table | 74 of 78 cells differ: 22/26 filled, 26/26 by reference, 26/26 slots only. Old filled/reference averages 975/236 B. | Current [generated costs](https://github.com/mattdrum/Scribe/blob/9ef4413bca808c34c389fc3c4f336c56b3a37be5/spec/starter/COSTS.md): 973/226 B. Candidate points to the workflow instead of copying the outdated table or sample sheets. |
| Thread examples | `msg1` 113 B and `msg3` 124 B appear in both Samples Gallery and References and Threads. | Main [reference fixtures](https://github.com/mattdrum/Scribe/blob/9ef4413bca808c34c389fc3c4f336c56b3a37be5/samples/refs/bytes.json) give 112 and 123 B carried; `msg2` remains 118 B. The old thread examples are not republished. |
| Shared showcase | Brand and Media does not exist on the live branch. | Main file **60,015 B**; candidate uses the one shared showpiece with no duplicate native file-size label. The on-image values are example sizes, not the poster size. |

The proposal does not republish old sample station data or present the legacy QUILL mode estimates as current capability. The old SVG+Brotli gallery column is a historical renderer benchmark, not backed by a same-path committed file; the new generated comparisons supersede it. Protocol width and airtime discussions in overwritten chapters are not included in the tracked file-size counts.

### What waits on #110 or #121

- [#110](https://github.com/mattdrum/Scribe/pull/110) was open at the audited snapshot and subsequently merged as [`520e19a`](https://github.com/mattdrum/Scribe/commit/520e19af8b92cfc9af0e9ab1161722cbccbc3d1e). A separate artwork draft is the place for the board figures. They are not asserted here. Wait only if the board exhibit must be in the first wiki sync.
- [#121](https://github.com/mattdrum/Scribe/pull/121) is still draft at `022bef5`. Its 19,748 B file and byte-identical renders are not on the audited main. As the README and wiki point to the same asset and the wiki caption has no duplicated total, #121 need not block publishing this text. If it lands first, recheck main and the native download; do not fork the artwork.

## Publication checklist, not authorized by this report

1. Run `python tools/check_readme_links.py` and confirm 201/201 bookmarks resolve in the proposed wiki. Smoke-test Home `#imagery-credits`, Starter Pack `#311-layers`, Opcodes `#5-opcodes`, and Maps `#1510-layers-basemap-data-stays-at-the-receiver` during the rendered publish review.
2. Re-pin main and the live wiki immediately before any approved sync. Compare the staged tree, keep the previous live wiki revision as the rollback point and retain the old page slugs.
3. Only on separate approval: smoke-test actual rendered pages, the sidebar, native downloads, embedded images/GIF, credits and sampled old fragments. GitHub Pages deployment is not GitHub wiki publication.

## Reproduce

```sh
git -C /path/to/readonly-wiki-clone rev-parse HEAD
git diff --no-index /path/to/live-wiki-pages docs/wiki
python tools/check_readme_links.py --base HEAD
# To regenerate the compatibility blocks after a reviewed mapping edit:
python tools/check_readme_links.py --sync-wiki-anchors
wc -c samples/hero/hero.{sbrd,png} docs/media/readme-v2/front-art/showcase.sbrd
```

The inventory compares Markdown bytes by slug. Anchor risk compares parsed headings and explicit IDs per shared slug, with public GitHub HTML spot checks. I fetched all 27 rendered live content pages and checked GitHub’s own absent-link markers. Gallery lengths come from the tracked native files and PNGs; a file-form stream excludes the eight magic bytes. Starter Pack values compare the same three columns with the generated main table.

<details><summary>Exact legacy gallery table inventory (all 71 rows)</summary>

| Legacy row | Shown as SCRIBE bytes | File on main | Stream on main | PNG shown → main |
|---|---:|---:|---:|---:|
| `qsl_template` (L70) | 481 | 480 | 472 | unchanged |
| `winlink_template` (L71) | 254 | 254 | 246 | unchanged |
| `qsl_fields` (L72) | 51 | 51 | 43 | 98,020 → 98,686 |
| `winlink_fields` (L73) | 128 | 125 | 117 | 34,927 → 34,505 |
| `qsl_card` (L74) | 532 | 528 | 520 | 97,174 → 97,801 |
| `qsl_plain` (L75) | 271 | 271 | 263 | 30,853 → 30,477 |
| `ics213` (L76) | 709 | 702 | 694 | 61,091 → 60,713 |
| `ics205` (L77) | 541 | 535 | 527 | 66,319 → 66,443 |
| `ics214` (L78) | 538 | 533 | 525 | 57,563 → 56,805 |
| `ics213_form` (L79) | 258 | 257 | 249 | 71,261 → 71,272 |
| `ics205_form` (L80) | 298 | 294 | 286 | 87,801 → 87,766 |
| `ics214_form` (L81) | 240 | 237 | 229 | 60,031 → 59,641 |
| `skywarn_report` (L82) | 446 | 439 | 431 | 75,829 → 83,766 |
| `welfare_message` (L83) | 137 | 137 | 129 | 49,739 → 49,651 |
| `station_card` (L84) | 546 | 548 | 540 | 71,712 → 71,605 |
| `fieldday_setup` (L85) | 490 | 487 | 479 | 47,888 → 48,110 |
| `pota_spot` (L86) | 160 | 156 | 148 | 14,289 → 39,470 |
| `holiday_qsl` (L87) | 317 | 311 | 303 | 13,738 → 14,415 |
| `weather_map` (L88) | 350 | 349 | 341 | 297,369 → 297,325 |
| `skywarn` (L89) | 383 | 384 | 376 | 34,942 → 34,180 |
| `net_roster` (L90) | 354 | 354 | 346 | 42,584 → 41,938 |
| `contest_log` (L91) | 466 | 466 | 458 | 34,957 → 32,565 |
| `aprs_card` (L92) | 295 | 296 | 288 | 29,260 → 29,119 |
| `sat_pass` (L93) | 298 | 299 | 291 | 298,932 → 302,501 |
| `band_plan` (L94) | 394 | 394 | 386 | 49,243 → 49,397 |
| `propagation` (L95) | 223 | 224 | 216 | 25,673 → 25,383 |
| `antenna_polar` (L96) | 354 | 354 | 346 | 32,669 → 32,724 |
| `smith_chart` (L97) | 359 | 359 | 351 | 46,408 → 46,416 |
| `schem_dipole` (L98) | 193 | 191 | 183 | 9,604 → 9,227 |
| `schem_efhw` (L99) | 220 | 218 | 210 | 12,604 → 12,214 |
| `schem_qrp` (L100) | 418 | 416 | 408 | 36,364 → 35,922 |
| `schem_crystal` (L101) | 238 | 236 | 228 | 13,973 → 13,576 |
| `schem_regen` (L102) | 333 | 331 | 323 | 30,688 → 30,274 |
| `schem_superhet` (L103) | 260 | 258 | 250 | 18,995 → 18,592 |
| `schem_opamp` (L104) | 358 | 356 | 348 | 25,637 → 25,266 |
| `schem_psu` (L105) | 247 | 245 | 237 | 16,234 → 15,808 |
| `schem_555` (L106) | 283 | 281 | 273 | 20,488 → 20,089 |
| `schem_esp32` (L107) | 269 | 267 | 259 | 19,250 → 18,836 |
| `schem_logic` (L108) | 223 | 221 | 213 | 11,599 → 11,208 |
| `schem_pcb` (L109) | 231 | 229 | 221 | 15,910 → 15,530 |
| `map_sar` (L110) | 286 | 286 | 278 | 395,398 → 387,213 |
| `map_ares` (L111) | 265 | 265 | 257 | 502,590 → 502,473 |
| `map_repeater` (L112) | 216 | 216 | 208 | 531,638 → 531,624 |
| `map_rover` (L113) | 279 | 279 | 271 | 522,653 → 522,579 |
| `map_hike` (L114) | 477 | 477 | 469 | 354,972 → 33,937 |
| `map_fieldday` (L115) | 276 | 276 | 268 | 448,893 → 448,949 |
| `map_aeqd` (L116) | 273 | 274 | 266 | 104,506 → 106,595 |
| `model_tree` (L117) | 271 | 268 | 260 | 17,283 → 17,326 |
| `model_tower` (L118) | 734 | 731 | 723 | 52,279 → 52,842 |
| `model_tower_equip` (L119) | 736 | 733 | 725 | 53,637 → 54,248 |
| `model_yagi` (L120) | 535 | 535 | 527 | 54,955 → 56,019 |
| `model_ground_plane` (L121) | 458 | 455 | 447 | 38,997 → 39,301 |
| `model_ground_plane` (L122) | 458 | 455 | 447 | 38,997 → 39,301 |
| `model_satellite` (L123) | 205 | 205 | 197 | 7,483 → 7,487 |
| `model_house` (L124) | 207 | 204 | 196 | 9,186 → 9,121 |
| `audio_cw` (L125) | 181 | 181 | 173 | 12,737 → 13,414 |
| `audio_jingle` (L126) | 393 | 393 | 385 | 19,858 → 19,852 |
| `song_sync` (L127) | 196 | 196 | 188 | 7,838 → 8,002 |
| `anim_progress` (L128) | 249 | 249 | 241 | 6,998 → 7,000 |
| `anim_radar` (L129) | 163 | 163 | 155 | 21,627 → 21,637 |
| `chart_bars` (L130) | 152 | 152 | 144 | 9,608 → 9,600 |
| `chart_scatter` (L131) | 159 | 159 | 151 | 10,830 → 10,829 |
| `chart_pie` (L132) | 289 | 289 | 281 | 27,753 → 27,750 |
| `chart_spark` (L133) | 125 | 125 | 117 | 10,269 → 10,256 |
| `vcard_card` (L134) | 233 | 226 | 218 | 14,471 → 13,419 |
| `schedule_card` (L135) | 304 | 304 | 296 | 22,510 → 22,518 |
| `links_page` (L136) | 260 | 251 | 243 | 17,292 → 17,276 |
| `newsletter` (L137) | 345 | 349 | 341 | 23,777 → 23,528 |
| `astro_log` (L138) | 369 | 368 | 360 | 22,649 → 22,642 |
| `mismatch_demo` (L139) | 200 | 200 | 192 | 27,261 → 27,258 |
| `signed_message` (L140) | 289 | 289 | 281 | 21,071 → 21,255 |

</details>

<details><summary>All 26 legacy Starter Pack rows</summary>

| Template | Filled | By reference | Slots only |
|---|---:|---:|---:|
| `classic-l` | 861 → 855 | 296 → 282 | 77 → 68 |
| `classic-p` | 978 → 975 | 296 → 282 | 77 → 68 |
| `classic-l-multi` | 964 → 958 | 353 → 342 | 134 → 128 |
| `classic-l-nomap` | 818 → 815 | 175 → 164 | 77 → 68 |
| `minimal-l` | 465 → 466 | 102 → 93 | 77 → 68 |
| `minimal-p` | 497 → 501 | 102 → 93 | 77 → 68 |
| `contest-l` | 841 → 838 | 290 → 281 | 191 → 184 |
| `contest-p` | 727 → 728 | 261 → 254 | 206 → 199 |
| `pota-l` | unchanged | 318 → 308 | 101 → 90 |
| `pota-p` | 1,135 → 1,139 | 276 → 268 | 101 → 90 |
| `pota-l-multi` | unchanged | 375 → 369 | 158 → 151 |
| `sota-l` | unchanged | 308 → 300 | 92 → 83 |
| `sota-p` | 1,175 → 1,179 | 267 → 261 | 92 → 83 |
| `dx-l` | 1,425 → 1,422 | 293 → 281 | 100 → 90 |
| `dx-p` | 1,200 → 1,201 | 252 → 242 | 100 → 90 |
| `dx-l-multi` | 1,494 → 1,491 | 337 → 326 | 143 → 134 |
| `sat-l` | 982 → 979 | 202 → 188 | 104 → 92 |
| `sat-p` | 912 → 913 | 157 → 145 | 104 → 92 |
| `holiday-l` | 1,046 → 1,045 | 127 → 117 | 102 → 92 |
| `holiday-p` | 1,017 → 1,016 | 127 → 117 | 102 → 92 |
| `swl-l` | 606 → 603 | 176 → 168 | 78 → 72 |
| `swl-p` | 562 → 563 | 131 → 125 | 78 → 72 |
| `ft8-l` | 852 → 849 | 252 → 244 | 153 → 147 |
| `ft8-p` | unchanged | 266 → 258 | 167 → 161 |
| `eyeball-l` | 878 → 875 | 204 → 191 | 133 → 123 |
| `eyeball-p` | 772 → 771 | 204 → 191 | 133 → 123 |

</details>

## Legacy bookmark map (201 paths)

Every original page and fragment is retained. If the topic moved, the old bookmark scrolls to a brief pointer on that page; the pointer links to the destination below. Where an old fragment can be reused unambiguously, it also appears as an invisible alias by the destination. When two different topics once used the same generic fragment, the original page disambiguates them.

<!-- wiki-legacy-anchors:start -->
| Existing wiki bookmark | Current destination |
|---|---|
| `3D#13-simple-3d-for-animation` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `3D#131-dimension-annotations-xop-64-capability-bit-8192` | [`Samples-Gallery#dimensions`](../wiki/Samples-Gallery.md#dimensions) |
| `3D#dimensioned-models-real-designs` | [`Samples-Gallery#dimensions`](../wiki/Samples-Gallery.md#dimensions) |
| `3D#examples-looping-gifs` | [`Samples-Gallery#model-3d`](../wiki/Samples-Gallery.md#model-3d) |
| `Animation#animation-a-chunk-ancillary` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Animation#examples-looping-gifs` | [`Samples-Gallery#animation`](../wiki/Samples-Gallery.md#animation) |
| `Audio#10-audio-u-chunk-ancillary` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Audio#101-opcodes` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Audio#102-timing-normative` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Audio#103-synthesis` | [`Samples-Gallery#audio`](../wiki/Samples-Gallery.md#audio) |
| `Audio#104-standard-midi-files` | [`Samples-Gallery#audio`](../wiki/Samples-Gallery.md#audio) |
| `Audio#examples-looping-gifs` | [`Samples-Gallery#audio`](../wiki/Samples-Gallery.md#audio) |
| `Audio#listen-click-a-picture-to-play-the-mp3` | [`Samples-Gallery#audio`](../wiki/Samples-Gallery.md#audio) |
| `Dictionaries#32-dictionaries-registry-manifest-and-updates-places-forms-weather-phrase-book-x-chunk-ext-id-68-capability-bit-262144` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Dictionaries#321-registry` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Dictionaries#322-dictionary-versions-in-a-payload` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Dictionaries#323-manifest-and-update-protocol` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Dictionaries#324-new-lexicon-segments-ext-66-subs-36` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Dictionaries#325-places-dictionary-3` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Dictionaries#326-forms-dictionary-4-and-form-records-ext-68` | [`Samples-Gallery#ics213`](../wiki/Samples-Gallery.md#ics213) |
| `Dictionaries#327-weather-dictionary-5` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Dictionaries#328-phrase-book-dictionary-6` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Dictionaries#329-measured-specdictionariessavingsmd` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Dictionaries#byte-savings` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Dictionaries#examples` | [`Samples-Gallery#form-reply`](../wiki/Samples-Gallery.md#form-reply) |
| `Dictionaries#field-level` | [`Samples-Gallery#ics213`](../wiki/Samples-Gallery.md#ics213) |
| `Dictionaries#ics-forms-the-drawn-gallery-sample-vs-the-same-content-as-a-form-record-ext-68` | [`Samples-Gallery#ics213`](../wiki/Samples-Gallery.md#ics213) |
| `Dictionaries#text` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Dictionaries#the-data` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Dictionaries#updates-viewer-summary` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Equipment-Dictionary#29-equipment-dictionary-x-chunk-ext-id-65-capability-bit-32768` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Equipment-Dictionary#291-carriage` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Equipment-Dictionary#292-the-dictionary` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Equipment-Dictionary#293-payload` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Equipment-Dictionary#294-receiver-behaviour-normative` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `Equipment-Dictionary#295-custom-entries` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Equipment-Dictionary#296-integration-with-other-features` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Equipment-Dictionary#297-size` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Equipment-Dictionary#byte-savings` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Equipment-Dictionary#examples` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Equipment-Dictionary#the-data` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `FM-Bulletin#airtime` | [`QUILL#operating-limits-and-separate-fm-tools`](../wiki/QUILL.md#operating-limits-and-separate-fm-tools) |
| `FM-Bulletin#identification` | [`QUILL#operating-limits-and-separate-fm-tools`](../wiki/QUILL.md#operating-limits-and-separate-fm-tools) |
| `FM-Bulletin#in-the-app` | [`Editor#editor`](../wiki/Editor.md#editor) |
| `FM-Bulletin#still-for-a-real-radio` | [`QUILL#operating-limits-and-separate-fm-tools`](../wiki/QUILL.md#operating-limits-and-separate-fm-tools) |
| `FM-Bulletin#the-five-bytes-at-the-front-of-each-payload` | [`QUILL#operating-limits-and-separate-fm-tools`](../wiki/QUILL.md#operating-limits-and-separate-fm-tools) |
| `FM-Bulletin#what-goes-on-the-air` | [`QUILL#operating-limits-and-separate-fm-tools`](../wiki/QUILL.md#operating-limits-and-separate-fm-tools) |
| `File-Format#11-assembly-language-scribe-asm` | [`Getting-Started#render-from-the-command-line`](../wiki/Getting-Started.md#render-from-the-command-line) |
| `File-Format#17-scribe-in-qr-codes-nfc-tags-and-on-paper` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `File-Format#2-primitive-encodings` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `File-Format#20-assembly-grammar` | [`Getting-Started#render-from-the-command-line`](../wiki/Getting-Started.md#render-from-the-command-line) |
| `File-Format#25-media-type` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `File-Format#3-stream-and-chunks` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `File-Format#31-stream-header-versions-and-capabilities` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `File-Format#311-capability-classes-the-position-of-a-bit-decides` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `File-Format#32-standard-libraries-versioned-separately-from-the-core` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `File-Format#33-compression-per-chunk-and-whole-stream` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `File-Format#34-short-text-stx1` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `File-Format#35-opcode-space-and-registry` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `File-Format#4-default-state-and-coordinate-model` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Getting-Started#1-design-principles` | [`Concepts#a-document-not-a-screenshot`](../wiki/Concepts.md#a-document-not-a-screenshot) |
| `Getting-Started#14-conformance` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Getting-Started#18-conformance-profiles` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `Home#imagery-credits` | [`About#credits`](../wiki/About.md#credits) |
| `Home#scribe` | [`Home#scribe-project-guide`](../wiki/Home.md#scribe-project-guide) |
| `Lexicon#30-lexicon-text-ham-terms-names-park-references-greetings-x-chunk-ext-id-66-capability-bit-65536` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Lexicon#301-carriage` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Lexicon#302-tables-lexicon-version-1-speclexiconlexicon-v1json` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Lexicon#303-payload` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Lexicon#304-receiver-behaviour-normative` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `Lexicon#305-holidays-and-greetings` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Lexicon#306-smallest-on-air-encoder-rule` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Lexicon#307-optional-receiver-side-lookups-not-bundled` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Lexicon#308-suggest-or-replace-non-normative-encoder-guidance` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Lexicon#byte-savings` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Lexicon#examples` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Lexicon#gallery-samples-whole-stream-every-option` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Lexicon#the-data` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Libraries#6-standard-tables-pre-installed` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Libraries#b1-registry` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Libraries#b2-palette-library-3` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Libraries#b3-hershey-fonts-library-1` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Libraries#b4-general-symbols-library-2-use-ids` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Libraries#b5-schematic-use-symbols-library-5` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Libraries#b6-map-symbols-library-10` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Libraries#b7-part-number-table-library-9-text-values` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Libraries#b8-ic-pin-name-table` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Maps#15-maps-waypoints-routes-tracks-areas-and-map-tools` | [`Maps#map-objects-and-route-overlays`](../wiki/Maps.md#map-objects-and-route-overlays) |
| `Maps#151-records` | [`Maps#map-objects-and-route-overlays`](../wiki/Maps.md#map-objects-and-route-overlays) |
| `Maps#1510-layers-basemap-data-stays-at-the-receiver` | [`Maps#receiver-side-basemaps-and-credits`](../wiki/Maps.md#receiver-side-basemaps-and-credits) |
| `Maps#1511-declination-true-grid-and-magnetic-north` | [`Maps#map-objects-and-route-overlays`](../wiki/Maps.md#map-objects-and-route-overlays) |
| `Maps#152-projections-mapview-proj` | [`Maps#map-objects-and-route-overlays`](../wiki/Maps.md#map-objects-and-route-overlays) |
| `Maps#153-drawing-ops` | [`Maps#map-objects-and-route-overlays`](../wiki/Maps.md#map-objects-and-route-overlays) |
| `Maps#154-symbol-library-10-map-symbols-v1` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Maps#155-gpx-and-kml` | [`Editor#saving-and-exporting`](../wiki/Editor.md#saving-and-exporting) |
| `Maps#156-conformance-for-maps` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Maps#157-geodesy` | [`Maps#map-objects-and-route-overlays`](../wiki/Maps.md#map-objects-and-route-overlays) |
| `Maps#158-precision-selector` | [`Maps#map-objects-and-route-overlays`](../wiki/Maps.md#map-objects-and-route-overlays) |
| `Maps#159-datums` | [`Maps#map-objects-and-route-overlays`](../wiki/Maps.md#map-objects-and-route-overlays) |
| `Maps#imagery-credits` | [`Maps#receiver-side-basemaps-and-credits`](../wiki/Maps.md#receiver-side-basemaps-and-credits) |
| `Mismatch-Policy#19-mismatch-algorithm` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `Mismatch-Policy#23-versioning-and-extension-policy` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `Mismatch-Policy#capability-bits-the-position-decides-the-class` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `Opcodes#5-opcodes` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Opcodes#7-curve-definitions-normative` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Opcodes#8-choosing-a-curve-form-encoder-guidance-from-measurements` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Opcodes#9-other-commands-and-what-is-core-vs-extension` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `QUILL-HF#0-summary` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-HF#1-conventions-shared-by-hf-and-vhfuhf` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-HF#2-link-budget` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-HF#3-fec-for-single-blocks-of-50-1000-b` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-HF#4-hf-candidate-designs` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-HF#5-simulation-simpy-200-messages-per-point-the-k--8192-run-used-66` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-HF#6-practical-design` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-HF#7-recommendation-and-alternates` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-HF#8-quill-hf-fast-level-1-kb-per-minute-inside-500-hz` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-HF#scribe-radio-modes-quill-hf-robust-and-fast-levels-and-quill-v` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-V#caveats` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-V#open-questions` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-V#quill-v-vhfuhf-variants-merged-same-12-b-overhead-and-airtime-conventions` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-V#v1-part-97-rules-that-bind-the-vhfuhf-designs-verified-text-ecfr-current-to-2026-11-30` | [`Licensing-and-Amateur-Rules#united-states-amateur-service`](../wiki/Licensing-and-Amateur-Rules.md#united-states-amateur-service) |
| `QUILL-V#v2-variant-a-fm-compatible-stock-fm-transceiver-or-repeater` | [`QUILL#operating-limits-and-separate-fm-tools`](../wiki/QUILL.md#operating-limits-and-separate-fm-tools) |
| `QUILL-V#v3-variant-b-ssb-weak-signal-tropo-meteoraircraft-scatter-eme` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-V#v4-variant-c-native-digital-wide-channel-local-high-rate` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `QUILL-V#v5-per-design-table` | [`QUILL#offline-modem-evidence`](../wiki/QUILL.md#offline-modem-evidence) |
| `Records#12-typed-data-records-r-chunk-ancillary` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `References-and-Threads#1-a-field-team-marks-up-a-sar-map` | [`Samples-Gallery#position-report`](../wiki/Samples-Gallery.md#position-report) |
| `References-and-Threads#2-a-three-message-reply-thread` | [`Exchanges#offline-exchange-examples`](../wiki/Exchanges.md#offline-exchange-examples) |
| `References-and-Threads#28-references-threads-and-store-and-forward` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `References-and-Threads#281-overhead-at-a-glance` | [`Samples-Gallery#summary`](../wiki/Samples-Gallery.md#summary) |
| `References-and-Threads#2810-compatibility-and-the-mismatch-policy` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `References-and-Threads#282-message-id` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `References-and-Threads#283-ref-chunk-p` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `References-and-Threads#284-relations` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `References-and-Threads#285-overlay-annotate` | [`Samples-Gallery#position-report`](../wiki/Samples-Gallery.md#position-report) |
| `References-and-Threads#286-corrections-supersede` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `References-and-Threads#287-missing-parents-orphans` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `References-and-Threads#288-relation-between-parts-and-scribe-ids` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `References-and-Threads#289-store-and-forward` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `References-and-Threads#3-a-correction-supersedes-a-typod-net-report` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `References-and-Threads#4-orphans-the-parent-never-arrived` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `References-and-Threads#5-store-and-forward-over-a-lossy-multi-hop-mesh` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `References-and-Threads#samples` | [`Exchanges#offline-exchange-examples`](../wiki/Exchanges.md#offline-exchange-examples) |
| `Registry#24-registry-procedure` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Registry#26-test-vectors` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Registry#capability-bits` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `Registry#chunk-types` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Registry#dictionary-ids-spec-321` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Registry#extension-ids` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Registry#libraries` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Registry#opcode-blocks` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Registry#parts-packet-kinds-and-control-subtypes` | [`Format-Reference#link-and-transport-framing`](../wiki/Format-Reference.md#link-and-transport-framing) |
| `Registry#record-kv-indexes` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Registry#ref-relations-and-selector-kinds-spec-283` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Samples-Gallery#1-a-field-team-marks-up-a-sar-map` | [`Samples-Gallery#position-report`](../wiki/Samples-Gallery.md#position-report) |
| `Samples-Gallery#2-a-three-message-reply-thread` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `Samples-Gallery#3-a-correction-supersedes-a-typod-net-report` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `Samples-Gallery#4-orphans-the-parent-never-arrived` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `Samples-Gallery#5-store-and-forward-over-a-lossy-multi-hop-mesh` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `Samples-Gallery#all-samples` | [`Samples-Gallery#rendered-examples-and-downloads`](../wiki/Samples-Gallery.md#rendered-examples-and-downloads) |
| `Samples-Gallery#animation-looping-gifs-rendered-frame-by-frame-by-the-scribe-renderer` | [`Samples-Gallery#animation`](../wiki/Samples-Gallery.md#animation) |
| `Samples-Gallery#audio-click-the-picture-to-play-the-mp3` | [`Samples-Gallery#audio`](../wiki/Samples-Gallery.md#audio) |
| `Samples-Gallery#dimensioned-models-real-designs-real-sizes` | [`Samples-Gallery#dimensions`](../wiki/Samples-Gallery.md#dimensions) |
| `Samples-Gallery#imagery-credits` | [`About#credits`](../wiki/About.md#credits) |
| `Samples-Gallery#references-threads-and-store-and-forward` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
| `Samples-Gallery#samples-gallery` | [`Samples-Gallery#rendered-examples-and-downloads`](../wiki/Samples-Gallery.md#rendered-examples-and-downloads) |
| `Samples-Gallery#scribe-sample-gallery` | [`Samples-Gallery#rendered-examples-and-downloads`](../wiki/Samples-Gallery.md#rendered-examples-and-downloads) |
| `Schematics#16-schematics-schem-op-library-9` | [`Samples-Gallery#schematic`](../wiki/Samples-Gallery.md#schematic) |
| `Schematics#161-payload` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Schematics#162-connectivity-normative` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Schematics#163-autorouting-informative` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Schematics#164-extensibility` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Schematics#165-library-9-symbols-schematic-std-v1` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Schematics#166-receivers-without-schem-normative` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `Security#21-security-considerations` | [`Contributing#contributing`](../wiki/Contributing.md#contributing) |
| `Security#22-part-97` | [`Licensing-and-Amateur-Rules#united-states-amateur-service`](../wiki/Licensing-and-Amateur-Rules.md#united-states-amateur-service) |
| `Starter-Pack#31-starter-pack-templates-themes-blocks-and-template-by-reference-x-chunk-ext-id-67-capability-bit-131072` | [`Editor#templates-styles-and-themes`](../wiki/Editor.md#templates-styles-and-themes) |
| `Starter-Pack#311-layers` | [`Editor#templates-styles-and-themes`](../wiki/Editor.md#templates-styles-and-themes) |
| `Starter-Pack#312-slots` | [`Editor#templates-styles-and-themes`](../wiki/Editor.md#templates-styles-and-themes) |
| `Starter-Pack#313-themes` | [`Editor#templates-styles-and-themes`](../wiki/Editor.md#templates-styles-and-themes) |
| `Starter-Pack#314-the-pack-and-its-manifest` | [`Format-Reference#shared-resources-and-registries`](../wiki/Format-Reference.md#shared-resources-and-registries) |
| `Starter-Pack#315-template-reference-payload` | [`Format-Reference#wire-structure-and-drawing-operations`](../wiki/Format-Reference.md#wire-structure-and-drawing-operations) |
| `Starter-Pack#316-capability-bit-and-receiver-behaviour-normative` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `Starter-Pack#317-filled-in-cards` | [`Samples-Gallery#qsl`](../wiki/Samples-Gallery.md#qsl) |
| `Starter-Pack#318-byte-cost` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Starter-Pack#319-not-in-version-1` | [`Editor#templates-styles-and-themes`](../wiki/Editor.md#templates-styles-and-themes) |
| `Starter-Pack#byte-cost-per-theme` | [`Format-Reference#measured-behavior-and-vectors`](../wiki/Format-Reference.md#measured-behavior-and-vectors) |
| `Starter-Pack#drop-in-blocks` | [`Editor#templates-styles-and-themes`](../wiki/Editor.md#templates-styles-and-themes) |
| `Starter-Pack#every-template` | [`Samples-Gallery#qsl`](../wiki/Samples-Gallery.md#qsl) |
| `Starter-Pack#every-template-with-every-theme` | [`Samples-Gallery#qsl`](../wiki/Samples-Gallery.md#qsl) |
| `Starter-Pack#every-theme` | [`Samples-Gallery#qsl`](../wiki/Samples-Gallery.md#qsl) |
| `Starter-Pack#the-data` | [`Editor#templates-styles-and-themes`](../wiki/Editor.md#templates-styles-and-themes) |
| `Starter-Pack#using-it` | [`Editor#templates-styles-and-themes`](../wiki/Editor.md#templates-styles-and-themes) |
| `Transport#1-links-and-mtu` | [`Format-Reference#link-and-transport-framing`](../wiki/Format-Reference.md#link-and-transport-framing) |
| `Transport#2-packet-format` | [`Format-Reference#link-and-transport-framing`](../wiki/Format-Reference.md#link-and-transport-framing) |
| `Transport#3-erasure-code` | [`Format-Reference#link-and-transport-framing`](../wiki/Format-Reference.md#link-and-transport-framing) |
| `Transport#4-repair-requests-feedback` | [`Format-Reference#link-and-transport-framing`](../wiki/Format-Reference.md#link-and-transport-framing) |
| `Transport#5-reassembly-rules` | [`Format-Reference#link-and-transport-framing`](../wiki/Format-Reference.md#link-and-transport-framing) |
| `Transport#6-progressive-render` | [`Profiles-and-Compatibility#profiles-and-compatibility`](../wiki/Profiles-and-Compatibility.md#profiles-and-compatibility) |
| `Transport#7-limits-and-non-goals-v0` | [`Format-Reference#link-and-transport-framing`](../wiki/Format-Reference.md#link-and-transport-framing) |
| `Transport#8-store-and-forward-additions-relay-fetch-have` | [`Exchanges#references-and-delivery`](../wiki/Exchanges.md#references-and-delivery) |
<!-- wiki-legacy-anchors:end -->
<details><summary>Repeated animation, audio and model captions</summary>

These captions do not consistently specify file versus stream form, so both comparators are shown. They refer to the older assets, not the new gallery.

| Live page / line | Asset | Shown | File | Stream |
|---|---|---:|---:|---:|
| 3D:153 | `model_tree` | 271 | 268 | 260 |
| 3D:153 | `model_satellite` | 205 | 205 | 197 |
| 3D:154 | `model_house` | 207 | 204 | 196 |
| 3D:162 | `model_yagi` | 535 | 535 | 527 |
| 3D:163 | `model_tower` | 734 | 731 | 723 |
| 3D:164 | `model_ground_plane` | 458 | 455 | 447 |
| Animation:37 | `anim_radar` | 163 | 163 | 155 |
| Animation:37 | `anim_progress` | 249 | 249 | 241 |
| Animation:38 | `song_sync` | 196 | 196 | 188 |
| Animation:38 | `model_tree` | 271 | 268 | 260 |
| Audio:62 | `song_sync` | 196 | 196 | 188 |
| Audio:70 | `audio_jingle` | 393 | 393 | 385 |
| Audio:74 | `audio_cw` | 181 | 181 | 173 |
| Audio:78 | `song_sync` | 196 | 196 | 188 |
| Samples-Gallery:24 | `model_tree` | 271 | 268 | 260 |
| Samples-Gallery:24 | `model_tower` | 734 | 731 | 723 |
| Samples-Gallery:25 | `model_tower_equip` | 736 | 733 | 725 |
| Samples-Gallery:25 | `model_yagi` | 535 | 535 | 527 |
| Samples-Gallery:26 | `model_ground_plane` | 458 | 455 | 447 |
| Samples-Gallery:26 | `model_ground_plane` | 458 | 455 | 447 |
| Samples-Gallery:27 | `model_satellite` | 205 | 205 | 197 |
| Samples-Gallery:27 | `model_house` | 207 | 204 | 196 |
| Samples-Gallery:28 | `song_sync` | 196 | 196 | 188 |
| Samples-Gallery:28 | `anim_progress` | 249 | 249 | 241 |
| Samples-Gallery:29 | `anim_radar` | 163 | 163 | 155 |
| Samples-Gallery:38 | `audio_cw` | 181 | 181 | 173 |
| Samples-Gallery:42 | `audio_jingle` | 393 | 393 | 385 |
| Samples-Gallery:46 | `song_sync` | 196 | 196 | 188 |
| Samples-Gallery:58 | `model_yagi` | 535 | 535 | 527 |
| Samples-Gallery:59 | `model_tower` | 734 | 731 | 723 |
| Samples-Gallery:60 | `model_ground_plane` | 458 | 455 | 447 |

</details>
