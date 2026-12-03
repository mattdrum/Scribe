# SCRIBE conformance vectors

Canonical `.sbrd` inputs with the results every decoder must produce. Any implementation, in any
language, can use them.

```
conformance/
  valid/       real files from scribe/samples; decode cleanly. Some also have NAME.png
  invalid/     damaged or hostile: bad CRC, bad lengths, bad magic, unknown must-understand
               capability and chunk, unknown ignorable capability, bad compression mode,
               decompression bombs (one chunk, and many small chunks against the stream
               budget), an oversize count, too many chunks, nesting at and past the limit,
               and render bombs (self-recursive symbol and pattern, REPEAT fan-out)
  truncated/   valid files cut at the header, inside a chunk, inside a CRC, between chunks
  SHA256SUMS   sha256sum -c format, every .sbrd and .json (not the PNGs); see BASELINE.md
  build.py     regenerates everything; `--check` fails if the files on disk are stale
  run.py       runs the Python reference decoder and renderer over all vectors
```

Each `NAME.sbrd` has a `NAME.json`:

```json
{ "description": "...",
  "strict":      { "outcome": "ok|reject|damaged", "form": "file", "version": 1, "caps": 1,
                   "chunk_types": "HD", "undecodable": 0, "notices": false },
  "best_effort": { "...same fields..." } }
```

- `strict` is the `reject` policy, `best_effort` the best-effort policy (SPEC §3.1.1, §19).
- `outcome`: `ok` decoded (the other fields follow); `reject` a `ScribeReject` (a must-understand
  feature this decoder lacks); `damaged` the bytes are not a SCRIBE stream at all.
- `chunk_types` lists the chunks kept, in order. Runs of four or more are written `D*16383`.
  Unknown lower-case chunks are skipped (SPEC §3) and never listed.
- `undecodable` is the number of chunks that could not be decoded (for example a decompression bomb).
- `notices` is true when the decoder produced any warning or undecodable entry. The wording is not
  compared.
- `invalid/*.json` also hold an `expect` block written by hand from the specification. `build.py`
  asserts the reference decoder against it, so the expectation is not just a copy of the code.
- `render: {"limit_notice": true}` (some invalid vectors): rendering must stop at a SPEC 21 render
  limit and say so with a notice containing "safety limit". Both runners check it.
- `NAME.png` is the reference renderer's output at t = 0, page 0. The Python runner requires a mean
  absolute error under 1.0 (0-255). The Rust test checks the image size only; pixel parity between
  the Rust and Python renderers is `app/tools/parity.py`.

Run them:

```
python conformance/run.py                                   # Python reference
cd app/core && cargo test --test conformance_vectors        # Rust core
python conformance/build.py --check                         # files are up to date
```

Both run in CI (`scribe/tests/test_conformance.py`, `cargo test`). To add a vector, add it to
`build.py`, run it, and commit the generated files. A change to an existing vector is a change in
what a decoder must do and needs a reason in the commit message.

The limits the invalid vectors exercise are in SPEC §21 and `docs/adr/0009-decoder-resource-limits.md`.
