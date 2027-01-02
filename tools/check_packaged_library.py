"""Check the pinned inventory and its installed assets in a wheel and sdist."""
import argparse
import hashlib
import json
import sys
import tarfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scribe"))
from scribe.starter_bundle import INVENTORY, INVENTORY_SHA256


def check_inventory(read):
    for stem in ("scribe", "quill"):
        assert read(f"docs/media/readme-v2/branding/{stem}.sbrd")
    raw = read(INVENTORY)
    assert hashlib.sha256(raw).hexdigest() == INVENTORY_SHA256, INVENTORY
    inventory = json.loads(raw)
    for item in inventory["files"]:
        data = read(item["path"])
        assert len(data) == item["size"], item["path"]
        assert item["hash"] == {"alg": 1, "digest": hashlib.sha256(data).hexdigest()}, item["path"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("sdist", type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.wheel) as wheel:
        check_inventory(lambda path: wheel.read("scribe/_data/" + path))
    with tarfile.open(args.sdist, "r:gz") as sdist:
        prefix = args.sdist.name.removesuffix(".tar.gz") + "/"
        check_inventory(lambda path: sdist.extractfile(prefix + path).read())
    print("Wheel and sdist contain the pinned alpha inventory and all listed files.")
