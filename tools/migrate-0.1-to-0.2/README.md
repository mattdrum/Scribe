# One-time SCRIBE card converter

This archived, unsupported tool uses the Python reference package and the native Rust core. From the repository root, run `python tools/migrate-0.1-to-0.2/migrate.py` with the SCRIBE dependencies and CairoSVG installed. Cargo needs the locked core dependencies cached locally. The dry run checks every tracked `*.sbrd` and prints the path to its JSON report in `/tmp`.

Pass files or directories to select cards. Include templates and parents in the same invocation so the converter can resolve their CRCs and message IDs. Use `--report /tmp/cards.json` for a fixed report location and `--out /tmp/cards-v02` to export verified bytes. Repository cards keep their relative paths. The report identifies missing templates, dangling references, retained META fields and signatures requiring their owner.

For an owner-signed card run `python tools/migrate-0.1-to-0.2/resign.py --key /private/signing-key.pem in.sbrd --out /tmp/resigned`. The local hook accepts a raw 32-byte or unencrypted PEM Ed25519 private key. It verifies the original signed prefix, signs the converted prefix and verifies the result before writing it.

Reserve `--in-place` for Slice 5. It replaces each passing source atomically and keeps owner-signed originals available for the re-sign hook.
