#!/usr/bin/env python3
"""Write spec/dictionaries/manifest.json: every dictionary file, every version, size, SHA-256 and raw URL (SPEC 32.3).

    python tools/build_manifest.py            # refresh the manifest (adds new versions; published ones are frozen)
    python tools/build_manifest.py --check    # committed manifest matches the files (CI)
    python tools/build_manifest.py --sign KEY.pem   # also write manifest.json.sig (detached Ed25519, base64)
    python tools/build_manifest.py --genkey KEY.pem # make a signing key (keep it out of the repository)

A published version is never changed: its file, size and hash stay as listed. A new version is a new file
(...-v2.json) and a new entry; the old entries stay, so a receiver can always fetch the version a message names.
"""
import base64
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import dicts as D  # noqa: E402

OUT = ROOT / "spec" / "dictionaries" / "manifest.json"
REPO = "mattdrum/Scribe"
BRANCH = "main"
RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/"


def entry(rel):
    p = ROOT / rel
    b = p.read_bytes()
    v = json.loads(b)["version"]
    e = {"version": v, "path": rel, "size": len(b), "sha256": hashlib.sha256(b).hexdigest(), "url": RAW + rel}
    comp = json.loads(b).get("companions")          # files that travel with this one (the starter pack's compiled .sbtp)
    if comp:
        e["companions"] = []
        for c in comp:
            cb = (p.parent / c).read_bytes()
            cr = (p.parent / c).relative_to(ROOT).as_posix()
            e["companions"].append({"path": cr, "size": len(cb), "sha256": hashlib.sha256(cb).hexdigest(), "url": RAW + cr})
    return e


def build(old=None):
    olds = {d["name"]: d for d in (old or {}).get("dictionaries", [])}
    out = []
    for name, ids in D.FILES.items():
        info = D.REGISTRY[ids[0]]
        rel = info.path
        vers = {v["version"]: v for v in olds.get(name, {}).get("versions", [])}
        base = Path(rel)
        for p in sorted((ROOT / base.parent).glob(base.name.replace("-v1.", "-v*."))):
            e = entry(p.relative_to(ROOT).as_posix())
            if e["version"] in vers and vers[e["version"]] != e:
                raise SystemExit(f"{name} v{e['version']} changed after it was published ({e['path']}): "
                                 "make a new version file instead")
            vers[e["version"]] = e
        row = {"name": name, "dict_ids": ids, "ext": sorted({x for i in ids for x in D.REGISTRY[i].ext}),
               "spec": "SPEC section " + info.section, "licence": "; ".join(dict.fromkeys(D.REGISTRY[i].licence for i in ids)),
               "latest": max(vers), "versions": [vers[k] for k in sorted(vers)]}
        if info.optional:
            row["optional"] = True
        out.append(row)
    return {"manifest": "SCRIBE dictionaries", "manifest_version": 1, "repo": REPO, "branch": BRANCH, "base_url": RAW,
            "protocol": "SPEC section 32.3",
            "registry": [{"dict_id": i.dict_id, "name": i.name, "file": next(k for k, v in D.FILES.items() if i.dict_id in v)}
                         for i in D.REGISTRY.values()],
            "signature": {"alg": "Ed25519", "file": "manifest.json.sig", "encoding": "base64 of the 64-byte signature "
                          "over the exact bytes of manifest.json", "optional": True},
            "dictionaries": out}


def dump(m):
    return json.dumps(m, indent=1, ensure_ascii=False) + "\n"


def main():
    a = sys.argv[1:]
    if "--genkey" in a:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        k = Ed25519PrivateKey.generate()
        Path(a[a.index("--genkey") + 1]).write_bytes(k.private_bytes(serialization.Encoding.PEM,
                                                    serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        pub = k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        print("public key (hex):", pub.hex())
        return
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
    m = dump(build(old))
    if "--check" in a:
        assert OUT.read_text(encoding="utf-8") == m, "spec/dictionaries/manifest.json is stale: run tools/build_manifest.py"
        print("manifest ok")
        return
    OUT.write_text(m, encoding="utf-8", newline="\n")
    if "--sign" in a:
        from cryptography.hazmat.primitives import serialization
        k = serialization.load_pem_private_key(Path(a[a.index("--sign") + 1]).read_bytes(), None)
        (OUT.parent / "manifest.json.sig").write_text(base64.b64encode(k.sign(m.encode())).decode() + "\n")
    for d in build(old)["dictionaries"]:
        v = d["versions"][-1]
        print(f"{d['name']:10s} v{v['version']} {v['size']:>9,} B  {v['sha256'][:16]}")


if __name__ == "__main__":
    main()
