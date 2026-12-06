"""Reference dictionary update client (SPEC section 32.3).

    python -m scribe.dictupdate [--offline] [--key HEX ...] [--base URL] [--cache DIR]

1. Fetch the manifest (spec/dictionaries/manifest.json) with a conditional GET: If-None-Match with the cached ETag
   and If-Modified-Since with the cached Last-Modified. 304 means the cached manifest is current.
2. If trusted Ed25519 public keys are configured, fetch manifest.json.sig and verify it over the exact manifest
   bytes; a manifest that does not verify is rejected and the cached one is kept.
3. The alpha template library (dictionary 7) updates only with the app. For other dictionaries, for every version that is not yet in the cache, fetch its raw URL and check the size and
   SHA-256 against the manifest before it is stored. A file that does not match is discarded.
4. Cached dictionary versions are kept at cache/<file>/v<version>/<name> so older messages still decode.
   The alpha starter library always uses its bundled version.
5. Offline (no network, or --offline), the cache and then the bundled files are used; nothing fails.

Only https:// URLs are fetched (or file:// and http://127.0.0.1 for tests); certificate checks are never disabled.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from . import dicts as D
from .starter_bundle import BUNDLE_ONLY
from .receive_io import InputLimit, MAX_FILE_BYTES, read_bounded, read_file

MAX_MANIFEST_BYTES = 256 * 1024

BASE = "https://raw.githubusercontent.com/mattdrum/Scribe/main/"
MANIFEST = "spec/dictionaries/manifest.json"


@dataclass
class Response:
    status: int
    body: bytes = b""
    headers: dict = field(default_factory=dict)


def http_fetch(url: str, headers: dict, timeout=20) -> Response:
    if not (url.startswith("https://") or url.startswith("file://") or url.startswith("http://127.0.0.1")
            or url.startswith("http://localhost")):
        raise ValueError(f"refusing to fetch {url}: https only")
    req = urllib.request.Request(url, headers={"User-Agent": "scribe-dictupdate/1", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return Response(r.status if hasattr(r, "status") else 200, read_bounded(r), {k.lower(): v for k, v in r.headers.items()})
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return Response(304, b"", {k.lower(): v for k, v in e.headers.items()})
        raise


def _atomic(p: Path, b: bytes):
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".part-")
    with os.fdopen(fd, "wb") as f:
        f.write(b)
    os.replace(tmp, p)


def verify_signature(manifest: bytes, sig_b64: bytes, keys) -> bool:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        if len(sig_b64) > 256:
            return False
        sig = base64.b64decode(sig_b64.strip(), validate=True)
    except Exception:
        return False
    for k in keys:
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(k) if isinstance(k, str) else k).verify(sig, manifest)
            return True
        except (InvalidSignature, ValueError):
            continue
    return False


@dataclass
class Report:
    manifest: str = ""                 # "fetched" | "not-modified" | "cached (offline)" | "bundled (offline)" | "rejected: ..."
    fetched: list = field(default_factory=list)      # [(name, version, bytes)]
    present: list = field(default_factory=list)      # [(name, version)] already cached
    failed: list = field(default_factory=list)       # [(name, version, reason)]
    offline: bool = False


def _is_dictionary_catalog(value):
    return (isinstance(value, dict) and isinstance(value.get("dictionaries"), list)
            and value.get("format") not in ("scribe-template-library", "scribe-starter-pack"))


def update(base: str = BASE, cache: Path | None = None, keys=(), fetch=http_fetch, offline=False, names=None) -> Report:
    cache = Path(cache or D.cache_dir())
    rep = Report(offline=offline)
    refusal = ("starter", 1, BUNDLE_ONLY)
    if names and set(names) == {"starter"}:
        return Report(manifest="rejected: " + BUNDLE_ONLY, failed=[refusal], offline=offline)
    if names and "starter" in names:
        rep.failed.append(refusal)
    mpath, meta_p = cache / "manifest.json", cache / "manifest.meta.json"
    try:
        meta = json.loads(read_file(meta_p, MAX_MANIFEST_BYTES)) if meta_p.exists() else {}
    except (OSError, ValueError):
        meta = {}
    body = None
    if not offline:
        h = {}
        if mpath.exists() and meta.get("etag"):
            h["If-None-Match"] = meta["etag"]
        if mpath.exists() and meta.get("last_modified"):
            h["If-Modified-Since"] = meta["last_modified"]
        try:
            r = fetch(base + MANIFEST, h)
            if r.status == 304:
                rep.manifest = "not-modified"
            elif r.status == 200:
                if len(r.body) > MAX_MANIFEST_BYTES:
                    raise InputLimit("dictionary manifest exceeds its receive limit")
                if not _is_dictionary_catalog(json.loads(r.body)):
                    return Report(manifest="rejected: " + BUNDLE_ONLY, failed=[refusal])
                ok = True
                if keys:
                    try:
                        s = fetch(base + MANIFEST + ".sig", {})
                        ok = s.status == 200 and verify_signature(r.body, s.body, keys)
                    except Exception as e:
                        ok = False
                        rep.manifest = f"rejected: signature not available ({e})"
                if ok:
                    _atomic(mpath, r.body)
                    _atomic(meta_p, json.dumps({"etag": r.headers.get("etag"), "last_modified": r.headers.get("last-modified"),
                                                "url": base + MANIFEST}).encode())
                    rep.manifest = "fetched"
                elif not rep.manifest:
                    rep.manifest = "rejected: bad signature"
        except Exception as e:                      # network down: fall back
            rep.offline = True
            rep.manifest = f"unreachable ({type(e).__name__})"
    if mpath.exists():
        try:
            body = read_file(mpath, MAX_MANIFEST_BYTES)
        except (OSError, ValueError):
            body = None
        if body is not None and not rep.manifest:
            rep.manifest = "cached (offline)"
    if body is None:
        body = read_file(D.ROOT / MANIFEST, MAX_MANIFEST_BYTES)
        rep.manifest = rep.manifest or "bundled (offline)"
    m = json.loads(body)
    if not _is_dictionary_catalog(m):
        return Report(manifest="rejected: " + BUNDLE_ONLY, failed=[refusal], offline=rep.offline)
    for d in m["dictionaries"]:
        if d["name"] == "starter" or 7 in d.get("dict_ids", []):
            continue
        if names and d["name"] not in names:
            continue
        # Regional packs are optional downloads. A plain update leaves them until asked for by name.
        if d.get("optional") and not names:
            continue
        for v0 in d["versions"]:
            # A version's own file followed by its companion files.
            for v in [v0, *({**c, "version": v0["version"]} for c in v0.get("companions", []))]:
                dest = cache / d["name"] / f"v{v['version']}" / Path(v["path"]).name
                try:
                    cached = dest.exists() and hashlib.sha256(read_file(dest)).hexdigest() == v["sha256"]
                except (OSError, ValueError):
                    cached = False
                if cached:
                    if v is v0:
                        rep.present.append((d["name"], v["version"]))
                    continue
                if offline or rep.offline:
                    continue
                try:
                    if not isinstance(v["size"], int) or not 0 <= v["size"] <= MAX_FILE_BYTES:
                        raise InputLimit("dictionary exceeds its receive limit")
                    url = v["url"] if base == BASE else base + v["path"]
                    r = fetch(url, {})
                    b = r.body
                    if len(b) != v["size"] or hashlib.sha256(b).hexdigest() != v["sha256"]:
                        rep.failed.append((d["name"], v["version"], "size or SHA-256 mismatch"))
                        continue
                    _atomic(dest, b)
                    rep.fetched.append((d["name"], v["version"], len(b)))
                except Exception as e:
                    rep.failed.append((d["name"], v["version"], f"{type(e).__name__}: {e}"))
    return rep


def main(argv=None):
    a = list(argv if argv is not None else sys.argv[1:])
    keys = [a[i + 1] for i, x in enumerate(a) if x == "--key"]
    base = a[a.index("--base") + 1] if "--base" in a else BASE
    cache = a[a.index("--cache") + 1] if "--cache" in a else None
    r = update(base, cache, keys, offline="--offline" in a)
    print("manifest:", r.manifest)
    for n, v, b in r.fetched:
        print(f"fetched  {n} v{v} ({b:,} B)")
    for n, v in r.present:
        print(f"cached   {n} v{v}")
    for n, v, why in r.failed:
        print(f"FAILED   {n} v{v}: {why}")
    return 1 if r.failed else 0


if __name__ == "__main__":
    sys.exit(main())
