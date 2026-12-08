# Windows code signing and distribution routes

**Nothing here is released, tagged, submitted or published.** This page records what is prepared in the repository and what Matthew does himself. Matthew's rule: don't release until we're done.

## Routes

| Route | Role | Cost | Signing |
|---|---|---|---|
| Standalone Windows MSI (and the NSIS `-setup.exe`) from GitHub | **Primary.** Works offline, which EMCOM and preparedness need | Free | SignPath Foundation (free for open-source projects), once accepted |
| Microsoft Store MSIX | Secondary extra | Free individual developer account | The Store re-signs the MSIX on publication |
| Azure Artifact Signing (formerly Trusted Signing) | Not used | $9.99/month | Matthew declined the paid plan |

## SignPath Foundation readiness audit

Source: [SignPath Foundation conditions](https://signpath.org/terms.html), read 7 December 2026.

| Condition | SCRIBE status | Notes |
|---|---|---|
| No malware | Met | No such functionality. |
| OSI-approved license, no commercial dual-licensing | Met | Apache-2.0 (`LICENSE`; GitHub reports Apache-2.0). |
| No proprietary, non-open-source component | Mostly met, one item to confirm | See "Bundled components" below. |
| Maintained | Met | Active development on `main`. |
| Released in the form that should be signed | Probably met, confirm | GitHub pre-release **v0.1.0-alpha** (6 December 2026, 8:56 PM ET) attaches `SCRIBE_0.1.0_x64_en-US.msi` and `SCRIBE_0.1.0_x64-setup.exe`. It is marked *pre-release* and *pre-alpha*. SignPath does not say whether a pre-release counts as "released"; its reputation note says it wants software "based on source code that nobody knows" avoided, not a stable version number. Flag this in the application. No new release is made for this. |
| Functionality described on the download page or README | Met | README describes SCRIBE and QUILL; the pre-release notes describe the build. |
| MFA for SignPath and GitHub | Matthew to confirm | Cannot be checked from the repository. |
| Roles: authors, reviewers, approvers | Met (documented) | README "Code signing policy": Matthew in all three roles. |
| Code signing policy on the home page and release pages | Met (in this PR) | README and `RELEASE_NOTES_DRAFT.md`. |
| Privacy statement | Met (in this PR) | Uses SignPath's sentence. |
| Product name / version metadata | Met for name | The MSI reports ProductName `SCRIBE`, ProductVersion `0.1.0`; `scribe-viewer.exe` reports ProductName and FileDescription `SCRIBE`, FileVersion `0.1.0`. Manufacturer/CompanyName is `scribe` (lowercase, from the crate authors field). Consider setting it to `SCRIBE` before the first signing request if SignPath's artifact configuration checks it. |
| Built on GitHub-hosted runners from the repository | Met | `.github/workflows/viewer.yml`. |
| Manual approval of every signing request | Process | Matthew approves each request in SignPath. |

### Bundled components checked

| Component | Where | License | Verdict |
|---|---|---|---|
| Rust crates of the desktop app (453 packages) | `app/src-tauri/Cargo.lock` | MIT, Apache-2.0, BSD, ISC, Zlib, Unicode-3.0, Unlicense, MPL-2.0 (5) | Open source |
| Rattlegram OFDM modem headers | `app/fm/vendor`, `app/web/radio/NOTICE` | 0BSD-style | Open source |
| jsQR (QR scanning) | `app/web/vendor/jsQR.js` | Apache-2.0 upstream (cozmo/jsQR) | Open source; the vendored copy carries no license header, so add the Apache-2.0 notice |
| Hershey stroke fonts | `app/core/assets/hershey.bin` | Public domain (US government distribution) | OK |
| Natural Earth land, Census boundaries, USGS detail, WMM2025, SRTM crop | basemap | Public domain | OK |
| Lucide / Feather icons | marker review designs | ISC / MIT | OK |
| Places, equipment, names dictionaries | `spec/` | CC0 / public domain | OK |
| POTA, SOTA, IOTA lists | not bundled | restricted | Correctly excluded (`spec/places/SOURCES.md`) |
| **ARRL numbered radiogram texts (48) and Red Cross Safe and Well messages (4)** | `spec/phrases/arl.csv`, `spec/phrases/SOURCES.md`, bundled in `app/web/dictionaries` | No open license stated by ARRL or the Red Cross | **Questionable.** These are short standard message texts copied from ARRL FSD-3 and a Red Cross brochure. SignPath's rule is about proprietary *components*; data may not count, but it is the one bundled item without an open license. Options: ask ARRL, replace with SCRIBE-written equivalents, or disclose it in the application. Matthew decides. |
| Q-signal meanings credited to an ARRL Q-signals PDF | `spec/lexicon/terms.csv` | ARRL document | Low risk: Q-signal meanings are standard operating vocabulary; worth a mention only if the phrase book is raised. |

## CI wiring (this PR)

In `.github/workflows/viewer.yml`, Windows desktop job:

1. `Stage unsigned Windows installers for SignPath` copies the MSI and NSIS setup into `signpath-unsigned/`.
2. `Upload unsigned Windows installers for signing` stores them as the GitHub artifact `scribe-windows-unsigned-for-signing`. SignPath's trusted-build check requires this.
3. `Check SignPath configuration` sets `configured=true` only when the secret `SIGNPATH_API_TOKEN` and the repository variables `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG` and `SIGNPATH_SIGNING_POLICY_SLUG` are all present, and only for pushes to `main` or a manual run on `main`. Pull requests never request signing.
4. `Submit Windows installers to SignPath` uses `SignPath/github-action-submit-signing-request@v3.2` and waits for the signed result.
5. `Upload signed Windows installers` stores `scribe-windows-signed`.

MSIX (Store route): `Package an unsigned MSIX for the Microsoft Store route` runs `packaging/msix/build-msix.ps1` with MakeAppx from the Windows SDK, and `Upload unsigned MSIX` stores `scribe-windows-msix-unsigned`. It is unsigned. Identity values come from repository variables `MSIX_IDENTITY_NAME`, `MSIX_PUBLISHER`, `MSIX_PUBLISHER_DISPLAY_NAME`, or stay as placeholders.

No secret values are stored in the repository.

## Settings Matthew adds in GitHub (Settings > Secrets and variables > Actions)

Secret:

- `SIGNPATH_API_TOKEN`

Variables:

- `SIGNPATH_ORGANIZATION_ID`
- `SIGNPATH_PROJECT_SLUG`
- `SIGNPATH_SIGNING_POLICY_SLUG`
- `SIGNPATH_ARTIFACT_CONFIGURATION_SLUG` (optional; empty uses the project's default artifact configuration)
- `MSIX_IDENTITY_NAME`, `MSIX_PUBLISHER`, `MSIX_PUBLISHER_DISPLAY_NAME` (optional until a Store submission)
