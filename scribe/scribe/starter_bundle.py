"""Alpha template library resources authenticated by the installed app release."""
import hashlib
import json
from pathlib import Path

from .receive_io import read_file
from .resources import RESOURCE_ROOT

INVENTORY = "spec/library/manifest-v1.json"
INVENTORY_SHA256 = "de5d17ee38dcc91804d33ad26fc0a8abedae43a0fc85338b78c08c21ce55e63d"
PALETTE = "spec/starter/starter-pack-v1.json"
COMPILED = "spec/starter/starter-pack-v1.sbtp"
SLOTS = "spec/library/slot-registry-v1.json"
BUNDLE_ONLY = "Alpha template library is app-bundled only. Update the app to change the library."


def _bundle_path(relative):
    path = RESOURCE_ROOT / relative
    if path.resolve() != path:
        raise ValueError(BUNDLE_ONLY)
    return path


def inventory():
    path = _bundle_path(INVENTORY)
    raw = read_file(path)
    if hashlib.sha256(raw).hexdigest() != INVENTORY_SHA256:
        raise ValueError("Installed template library inventory SHA-256 mismatch")
    if path.with_suffix(".json.sig").exists():
        raise ValueError("Alpha template library inventory must be unsigned")
    return json.loads(raw)


def read_resources(*paths):
    """Read the requested files against a single snapshot of the installed inventory."""
    entries = {entry["path"]: entry for entry in inventory()["files"]}
    resources = []
    for relative in paths:
        if relative not in entries:
            raise ValueError(BUNDLE_ONLY)
        entry = entries[relative]
        raw = read_file(_bundle_path(relative), entry["size"])
        digest = {"alg": 1, "digest": hashlib.sha256(raw).hexdigest()}
        if len(raw) != entry["size"] or digest != entry["hash"]:
            raise ValueError(f"Installed template library resource fails size or SHA-256 check: {relative}")
        resources.append(raw)
    return resources


def read_resource(relative):
    resource, = read_resources(relative)
    return resource


def require_bundle_path(candidate, expected):
    if Path(candidate).absolute() != _bundle_path(expected):
        raise ValueError(BUNDLE_ONLY)
