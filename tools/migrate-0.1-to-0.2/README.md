# One-time SCRIBE card converter

This archived, unsupported tool uses the Python reference package and the native Rust core. From the repository root, run `python tools/migrate-0.1-to-0.2/migrate.py` with the SCRIBE dependencies and CairoSVG installed. Cargo needs the locked core dependencies cached locally. The dry run checks every tracked `*.sbrd` and prints the path to its JSON report in `/tmp`.

Pass files or directories to select cards. Include templates and parents in the same invocation so the converter can resolve their CRCs and message IDs. Use `--report /tmp/cards.json` for a fixed report location and `--out /tmp/cards-v02` to export verified bytes. Repository cards keep their relative paths. The report identifies missing templates, dangling references, retained META fields and signatures requiring their owner.

For an owner-signed card run `python tools/migrate-0.1-to-0.2/resign.py --key /private/signing-key.pem in.sbrd parent.sbrd template.sbrd --out /tmp/resigned`. Include the parent and template when the card depends on them. The local hook accepts a raw 32-byte or unencrypted PEM Ed25519 private key. For each signed input, it verifies the original signed prefix, signs the converted prefix and verifies the result before writing it. Unsigned inputs are converted and exported with their references resolved and stay unsigned.

Reserve `--in-place` for Slice 5. It stages conversions in memory and groups input cards connected by parent IDs or template receipts. Once every card in a group passes, it replaces each file atomically. If a card blocks publication, the group keeps its original bytes. Passing members of that group count as `held`, and their report notes name a blocking card. Independent groups can still publish.
