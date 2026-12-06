"""Reproduce the baseline inventory from the exact resources in this checkout."""
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "spec/library/manifest-v1.json"


def canonical(value):
    if isinstance(value, dict):
        return "{" + ",".join(canonical(k) + ":" + canonical(value[k]) for k in sorted(value)) + "}"
    if isinstance(value, list):
        return "[" + ",".join(map(canonical, value)) + "]"
    if isinstance(value, Decimal):
        return format(value.normalize(), "f") if value else "0"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def digest(data):
    return {"alg": 1, "digest": hashlib.sha256(data).hexdigest()}


def inventory():
    paths = ["spec/starter/starter-pack-v1.json", "spec/starter/starter-pack-v1.sbtp",
             "spec/library/slot-registry-v1.json"]
    assets = [(ROOT / path).read_bytes() for path in paths]
    pack, registry = [json.loads(assets[i], parse_float=Decimal) for i in (0, 2)]
    objects = []
    for kind, rows in [("template-alias", pack["templates"]), ("theme", pack["themes"]),
                       ("slot", registry["slots"]), ("type", registry["types"])]:
        for obj in rows:
            body = canonical(obj).encode()
            objects.append(dict(kind=kind, id=obj["id"], version=1, size=len(body), hash=digest(body)))
    return dict(format="scribe-template-library", manifest_version=1, pack_id=1, lib_version=1,
                dictionary_id=7, dictionary_version=1,
                files=[dict(path=p, size=len(b), hash=digest(b)) for p, b in zip(paths, assets)],
                objects=objects)


if __name__ == "__main__":
    baseline = inventory()
    if sys.argv[1:] == ["--write"]:
        # Trust metadata is supplied by the publisher independently of the inventory.
        prior = json.loads(MANIFEST.read_bytes()) if MANIFEST.exists() else {}
        MANIFEST.write_text(json.dumps({**prior, **baseline}, indent=1) + "\n")
    else:
        actual = json.loads(MANIFEST.read_bytes())
        for key, expected in baseline.items():
            if actual.get(key) != expected:
                raise SystemExit(f"v1 inventory differs at {key}")
        print(f"{len(baseline['objects'])} object hashes and {len(baseline['files'])} files match")
