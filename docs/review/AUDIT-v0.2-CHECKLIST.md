# SCRIBE v0.2 pre-tag audit: fix checklist

Base: `main` @ `dcc3683` (Dec 31, 2026). Authorized Jan 2, 2027: work progressively through all phases; one PR per phase; merge when CI green + review passes.
Rules: no force-push, no tag/release v0.2, no on-air or wired transmission. Items needing a breaking wire-format change, third-party content removal, or reversal of a Matthew decision go to a separate open PR / note.

Status key: TODO · WIP · DONE (PR) · SKIP (reason) · HELD (needs Matthew)

## Phase 1: Signature badge
- [x] 1a Extra D chunk after SIG still verified=true: DONE (PR #323: https://github.com/mattdrum/Scribe/pull/323 — merged)
- [x] 1b WPT record inside SIG's `r` chunk still verified=true: DONE (PR #323: https://github.com/mattdrum/Scribe/pull/323 — merged)
- [x] 1c Signer string outside signed prefix (WA4XAB -> W1AW): DONE (PR #323: https://github.com/mattdrum/Scribe/pull/323 — merged)
- [x] 1d Fresh key claiming W1AW shows verified: DONE (PR #323: https://github.com/mattdrum/Scribe/pull/323 — merged)
- [x] Strict coverage check used for all user-facing verdicts (view.rs, app.js, editor.js, records.py): DONE (PR #323: https://github.com/mattdrum/Scribe/pull/323 — merged)
- [x] Local trusted-key store (pin/remove, fingerprint), "signed, unknown key", mismatch warning, demo-key label: DONE (PR #323: https://github.com/mattdrum/Scribe/pull/323 — merged)
- [x] Spec rules + tests: DONE (PR #323: https://github.com/mattdrum/Scribe/pull/323 — merged)

## Phase 2: Python hardening
- [x] dictupdate path traversal: WIP (PR #324: https://github.com/mattdrum/Scribe/pull/324 — fixed, awaiting CI & merge)
- [x] dictupdate cached-manifest signature bypass, conditional headers, nonzero exit: WIP (PR #324: https://github.com/mattdrum/Scribe/pull/324 — fixed, awaiting CI & merge)
- [x] dictupdate http_fetch URL/scheme/redirect checks, manifest shape validation: WIP (PR #324: https://github.com/mattdrum/Scribe/pull/324 — fixed, awaiting CI & merge)
- [x] lbox `_draw_icon` mul NameError + render test: WIP (PR #324: https://github.com/mattdrum/Scribe/pull/324 — fixed, awaiting CI & merge)
- [x] fonttools declared + dependency-coverage check; brotli comment: WIP (PR #324: https://github.com/mattdrum/Scribe/pull/324 — fixed, awaiting CI & merge)
- [x] brand_logos RESOURCE_ROOT / wheel: WIP (PR #324: https://github.com/mattdrum/Scribe/pull/324 — fixed, awaiting CI & merge)
- [x] `.x_advance` under cairocffi: WIP (PR #324: https://github.com/mattdrum/Scribe/pull/324 — fixed, awaiting CI & merge)
- [x] Narrow ruff (F821/F811/F823) in CI: WIP (PR #324: https://github.com/mattdrum/Scribe/pull/324 — fixed, awaiting CI & merge)
- [x] Export sanitizing: vcard, aprs, adif, spice: WIP (PR #324: https://github.com/mattdrum/Scribe/pull/324 — fixed, awaiting CI & merge)

## Phase 3: App and editor
- [ ] Android exports routed through provider + MIME + size limit: TODO
- [ ] downloadBytes success/cancel/failure reporting: TODO
- [ ] CSV formula injection in exportCustomForm: TODO
- [ ] beforeunload guard (no double prompt): TODO
- [ ] pointercancel on main + timeline drags: TODO
- [ ] All web test files in CI + npm test: TODO

## Phase 4: README, spec, release paperwork
- [ ] hero.png regen + front-art check: TODO
- [ ] Hero schematic Python/Rust parity: TODO
- [ ] Stale byte claims sweep + check: TODO
- [ ] Fairer README cost baselines: TODO
- [ ] Spec/wiki to grammar 2, profile schemes reconciled: TODO
- [ ] Release notes, roadmap, conversion plan, ADR status, version strings: TODO
- [ ] SECURITY.md, CONTRIBUTING.md, stray root files: TODO
- [ ] Licensing notices (flag for Matthew, no removal): TODO

## Phase 5: Performance and CSP
- [ ] Map SVG path merging / culling / precision: TODO
- [ ] Tauri CSP + web meta CSP: TODO

## Phase 6: Compression and FM
- [ ] Preserve compressed frames in encode_for_air: TODO
- [ ] Option (a) C zstd spike with byte parity: TODO
- [ ] Optional FM partial-bulletin expiry: TODO
- [ ] Written OTA FM test plan (no transmit): TODO

## Follow-ups (out of scope)
Split web/app.js and view.rs; slim 16 MB WASM; no git history rewrite.
