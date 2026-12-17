"""Reproduce the baseline inventory from the exact resources in this checkout."""
import argparse
import hashlib
import json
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
             "spec/library/slot-registry-v1.json", "scribe/lib/cty.dat",
             "scribe/lib/cty-LICENSE.txt"]
    assets = [(ROOT / path).read_bytes() for path in paths]
    files = [dict(path=path, size=len(data), hash=digest(data)) for path, data in zip(paths, assets)]
    for entry in files:
        if entry["path"] == "scribe/lib/cty.dat":
            entry.update(release="CTY-3639", version="VER20261130", date="2026-11-30")
    pack, registry = [json.loads(assets[i], parse_float=Decimal) for i in (0, 2)]
    objects = []
    # Keyed by the immutable starter template family name. Aliases with QSL
    # artwork include the DX, SWL and FT8 layouts in the QSL family.
    generics = {name: (1, 27) for name in ("classic", "minimal", "holiday", "dx", "swl", "ft8")}
    generics.update({"contest": (4, 80), "pota": (3, 60), "sota": (3, 60),
                "sat": (11, 230), "eyeball": (8, 180)})
    for kind, rows in [("template-alias", pack["templates"]), ("theme", pack["themes"]),
                       ("slot", registry["slots"]), ("type", registry["types"])]:
        for obj in rows:
            body = canonical(obj).encode()
            entry = dict(kind=kind, id=obj["id"], version=1, size=len(body), hash=digest(body))
            if kind == "template-alias":
                entry["family"], entry["fallback"] = generics[obj["family"]]
            objects.append(entry)
    for index, name in enumerate(("bands", "modes", "qsl_req"), 1):
        body = canonical(dict(id=index, name=name, values=pack["enums"][name])).encode()
        objects.append(dict(kind="enum", id=index, version=1, size=len(body), hash=digest(body)))
    return dict(format="scribe-template-library", manifest_version=1, pack_id=1, lib_version=1,
                dictionary_id=7, dictionary_version=1,
                files=files,
                objects=objects)


def check_successor(previous, candidate):
    """Every published identity and digest survives a registry append."""
    if previous["pack_id"] != candidate["pack_id"] or candidate["lib_version"] < previous["lib_version"]:
        raise ValueError("wrong namespace or rollback")
    snapshots = []
    for manifest in (previous, candidate):
        index = {}
        for obj in manifest["objects"]:
            key = (obj["kind"], obj.get("scope"), obj["id"], obj["version"])
            if key in index:
                raise ValueError("duplicate published identity")
            index[key] = (obj["size"], obj["hash"], obj.get("family"), obj.get("fallback"))
        snapshots.append(index)
    old, new = snapshots
    if any(new.get(key) != value for key, value in old.items()):
        raise ValueError("published identity removed, renumbered or changed")
    if new != old and previous["lib_version"] == candidate["lib_version"]:
        raise ValueError("library additions require a new version")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--successor", type=Path, help="verify a proposed append against the v1 manifest")
    args = parser.parse_args()
    baseline = inventory()
    if MANIFEST.with_suffix(".json.sig").exists():
        raise SystemExit("the unsigned alpha inventory must omit its detached signature")
    if MANIFEST.exists() and "keys" in json.loads(MANIFEST.read_bytes()):
        raise SystemExit("the unsigned alpha inventory must omit the keys member")
    if args.successor:
        check_successor(json.loads(MANIFEST.read_bytes()), json.loads(args.successor.read_bytes()))
    elif args.write:
        MANIFEST.write_text(json.dumps(baseline, indent=1) + "\n")
    else:
        actual = json.loads(MANIFEST.read_bytes())
        if actual != baseline:
            raise SystemExit("alpha inventory differs from its bundled resources")
        print(f"{len(baseline['objects'])} object hashes and {len(baseline['files'])} files match")
