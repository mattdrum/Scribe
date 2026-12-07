"""Read the same resource tree from a checkout or an installed SCRIBE wheel."""
from pathlib import Path

_package = Path(__file__).resolve().parent
RESOURCE_ROOT = _package / "_data"
if (not RESOURCE_ROOT.is_dir() and _package.parent.name == "scribe"
        and (_package.parent.parent / "pyproject.toml").is_file()):
    RESOURCE_ROOT = _package.parent.parent
