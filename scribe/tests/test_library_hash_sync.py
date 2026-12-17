"""The hard-coded library 2 (symbols) hash copies must match scribe.libs.lib_hash(2)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import libs  # noqa: E402


def test_library_2_hash_copies_match_python():
    want = libs.lib_hash(2)[:2].hex()
    rust = (ROOT / "app/core/src/decode.rs").read_text()
    m = re.search(r'\(2, "symbols", 1, "([0-9a-f]{4})"\)', rust)
    assert m and m.group(1) == want, "app/core/src/decode.rs library 2 hash"
    js = (ROOT / "app/web/editor-model.mjs").read_text()
    m = re.search(r'const hashes = \{ 2: "([0-9a-f]{4})"', js)
    assert m and m.group(1) == want, "app/web/editor-model.mjs library 2 hash"
