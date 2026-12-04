"""Keep published samples, examples, previews, templates, and docs fictional."""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DENYLIST = re.compile(b"K4MBD|Chuckey|Drummonds|EM86pe", re.IGNORECASE)



# Historical captures reproduced fixed decoder crashes and hangs. Keep them
# byte-for-byte for regression testing; they are not published example data.
REGRESSION_FIXTURES = b"app/core/tests/fuzz_regressions/"
PUBLIC_PREFIXES = (b"docs/", b"spec/", b"conformance/", b"app/conformance/", b"app/web/starter/")
PUBLIC_DIR_NAMES = {b"docs", b"samples", b"examples", b"previews", b"templates"}
DOC_SUFFIXES = (b".md", b".rst", b".adoc")


def is_public_example_or_doc(path):
    if path.startswith(REGRESSION_FIXTURES):
        return False
    lower = path.lower()
    return (
        lower.startswith(PUBLIC_PREFIXES)
        or bool(PUBLIC_DIR_NAMES.intersection(lower.split(b"/")[:-1]))
        or lower.endswith(DOC_SUFFIXES)
    )


def test_preview_privacy_scope():
    for name in (
        b"README.md",
        b"docs/wiki/Lexicon.md",
        b"samples/starter/templates/minimal-l/minimal-l.ref.sbrd",
        b"scribe/samples/header.sbrd",
        b"app/web/examples/qsl_card/qsl_card.sbrd",
        b"app/web/starter/blocks/header.sbrd",
        b"spec/vectors/robust.sbrd",
        b"app/conformance/goldens/generated.svg",
    ):
        assert is_public_example_or_doc(name), name
    assert not is_public_example_or_doc(REGRESSION_FIXTURES + b"historical.sbrd")
    assert not is_public_example_or_doc(b"LICENSE")
    assert is_public_example_or_doc(b"docs/fuzz_regressions/example.md")


def test_no_personal_preview_data():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    scoped = [name for name in tracked.split(b"\0") if is_public_example_or_doc(name)]
    assert b"docs/wiki/Lexicon.md" in scoped, "public docs are missing from the scan"
    matches = []
    for name in scoped:
        path = ROOT / os.fsdecode(name)
        if DENYLIST.search(name):
            matches.append(f"{os.fsdecode(name)} (path)")
        data = os.fsencode(os.readlink(path)) if path.is_symlink() else path.read_bytes()
        if DENYLIST.search(data):
            matches.append(f"{os.fsdecode(name)} (contents)")
    assert not matches, "\n".join(matches)
