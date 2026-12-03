# SCRIBE dictionaries

Independent, versioned dictionaries a receiver holds so that messages send short codes instead of text (SPEC
section 32). Every dictionary has a `dict_id` and an append-only `version`; a published version file never changes.

| dict_id | name | file | v1 entries | v1 bytes | licence |
|---:|---|---|---:|---:|---|
| 0 | equipment | `spec/equipment/equipment-dict-v1.json` | 1,994 | 458,595 | CC0 (SCRIBE compilation) |
| 1 | terms | `spec/lexicon/lexicon-v1.json` | 807 | 190,098 (with names) | CC0, cited ITU/ARRL sources |
| 2 | names | `spec/lexicon/lexicon-v1.json` | 13,897 | (same file) | US Census / SSA public data |
| 3 | places | `spec/places/places-v1.json` | 21,106 | 1,577,923 | public domain (OurAirports, FAA, NWS), CC0 (Wikidata) |
| 4 | forms | `spec/forms/forms-v1.json` | 10 forms, 137 fields, 612 NIMS types | 155,317 | US Government works (FEMA, NWS), cited layouts |
| 5 | weather | `spec/weather/weather-v1.json` | 728 texts | 48,240 | US Government works (NOAA/NWS), WMO code tables |
| 6 | phrases | `spec/phrases/phrases-v1.json` | 220 | 22,016 | CC0 (SCRIBE) with cited ARRL / Red Cross texts |

* `manifest.json` lists every file and **every version** with `size`, `sha256` and the raw URL
  (`https://raw.githubusercontent.com/mattdrum/Scribe/main/<path>`). `python tools/build_manifest.py --check` runs in CI.
* `manifest.json.sig` (optional) is a detached Ed25519 signature, base64, over the exact manifest bytes:
  `python tools/build_manifest.py --genkey KEY.pem` once (keep the key out of the repository), then `--sign KEY.pem`.
* `SAVINGS.md` measures the bytes saved (`python tools/dict_savings.py`).

## Updating a receiver

```
python -m scribe.dictupdate                 # conditional fetch, verify, cache every new version
python -m scribe.dictupdate --key HEX       # also require a valid signature by this Ed25519 public key
python -m scribe.dictupdate --offline       # report what is cached; no network
```

1. The manifest is fetched with `If-None-Match` / `If-Modified-Since`; a 304 means nothing changed.
2. With a trusted key, `manifest.json.sig` must verify, or the new manifest is rejected and the cached one kept.
3. Each version not yet cached is fetched and kept only if its size and SHA-256 match.
4. Versions are stored side by side in `~/.cache/scribe/dictionaries/<file>/v<version>/` (or `$SCRIBE_DICT_CACHE`) and
   never deleted; `scribe.dicts.path()` prefers the newest cached version, then the bundled file.
5. Offline, the cache and then the bundled files are used. HTTPS certificate checks are never disabled.

**Viewer summary.** Check the manifest at start-up and at most daily with the conditional GET (usually a 304). Fetch
only versions you do not have; verify size and SHA-256 (and the signature if you ship a key); keep every version. A
message with codes newer than your dictionary shows placeholders and *Upgrade recommended*; after the next update the
same message shows in full. No network: nothing breaks, newer codes stay placeholders.

## Relation to ext 65 and ext 66

Ext 65 (equipment lists, SPEC 29) already carried `dict_id` (default 0) and `dict_version`; ext 66 (lexicon text,
SPEC 30) carries the lexicon and equipment versions. Those bytes are unchanged: the registry gives them ids 0, 1 and 2.
Ext 66 gains subs 3–6 (place, phrase, weather, other dictionary) and flag bit 3 (a dictionary version list); a text that
uses none of them encodes exactly as before. Ext 68 (form records, SPEC 32.6) uses dictionaries 3, 4 and 5 and codes
its text values with the lexicon.

## Allocation note

Ext 67, capability bit 131072 and SPEC section 31 are the starter pack (template by reference, `spec/starter/`), registered
here as dictionary id 7 with its compiled `.sbtp` as a companion file. This work takes ext 68, bit 262144 and section 32.

The [first-library inventory and proposed additions](../../docs/review/first-library.md) covers deployed drawing symbols, template costs, regional data and candidates for the next catalog.
