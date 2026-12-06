"""Reference dictionary update client (SPEC section 32.3).

    python -m scribe.dictupdate [--offline] [--key HEX ...] [--base URL] [--cache DIR]

1. Fetch the manifest (spec/dictionaries/manifest.json) with a conditional GET: If-None-Match with the cached ETag
   and If-Modified-Since with the cached Last-Modified. 304 means the cached manifest is current.
2. If trusted Ed25519 public keys are configured, fetch manifest.json.sig and verify it over the exact manifest
   bytes; a manifest that does not verify is rejected and the cached one is kept.
3. For every version of every dictionary that is not yet in the cache, fetch its raw URL and check the size and
   SHA-256 against the manifest before it is stored. A file that does not match is discarded.
4. Every version is kept (cache/<file>/v<version>/<name>), never deleted or replaced, so a message that names an
   older version still decodes. scribe.dicts.path() prefers the newest cached version over the bundled copy.
5. Offline (no network, or --offline), the cache and then the bundled files are used; nothing fails.

Only https:// URLs are fetched (or file:// and http://127.0.0.1 for tests); certificate checks are never disabled.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from . import dicts as D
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
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(b)
        os.replace(tmp, p)
    finally:
        Path(tmp).unlink(missing_ok=True)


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


def _items(manifest):
    for group in manifest["dictionaries"]:
        name = group["name"]
        if not name or name.startswith(".") or Path(name).name != name:
            raise ValueError("invalid dictionary cache namespace")
        for version in group["versions"]:
            number = version["version"]
            if type(number) is not int or number < 0:
                raise ValueError("invalid dictionary version")
            for item in [version, *version.get("companions", [])]:
                filename = Path(item["path"]).name
                if not filename or filename in {".", ".."}:
                    raise ValueError("invalid dictionary filename")
                yield group, number, item, Path(name) / f"v{number}" / filename


def _matches(data, item):
    return len(data) == item["size"] and hashlib.sha256(data).hexdigest() == item["sha256"]


def _matching_file(path, item):
    try:
        data = read_file(path, item["size"])
    except (OSError, ValueError):
        return None
    return data if _matches(data, item) else None


def _cached_manifest(cache, keys):
    try:
        body = read_file(cache / "manifest.json", MAX_MANIFEST_BYTES)
        if keys:
            sig = read_file(cache / "manifest.json.sig", 256)
            if not verify_signature(body, sig, keys):
                return None
        return body
    except (OSError, ValueError):
        return None


def import_file(path, cache=None, keys=()):
    """Classify local bytes by a station-held manifest. Ignore the carrier's filename."""
    cache = Path(cache or D.cache_dir())
    data = read_file(path)
    digest = hashlib.sha256(data).hexdigest()
    held = cache / ".quarantine" / digest
    bundled = read_file(D.ROOT / MANIFEST, MAX_MANIFEST_BYTES)
    manifests = [bundled]
    cached = _cached_manifest(cache, keys)
    if cached is not None and cached != bundled:
        manifests.append(cached)
    identities = {}
    for body in manifests:
        for _, _, item, dest in _items(json.loads(body)):
            identities.setdefault(dest, set()).add((item["size"], item["sha256"]))
    # A conflicting assignment needs registry resolution before a file import
    # can replace either copy at the shared canonical destination.
    matches = [dest for dest, pins in identities.items() if pins == {(len(data), digest)}]
    if matches:
        for dest in matches:
            _atomic(cache / dest, data)
        held.unlink(missing_ok=True)
        return "canonical", digest
    _atomic(held, data)
    return "quarantined", digest


@dataclass
class Report:
    manifest: str = ""                 # "fetched" | "not-modified" | "cached (offline)" | "bundled (offline)" | "rejected: ..."
    fetched: list = field(default_factory=list)      # [(name, version, bytes)]
    present: list = field(default_factory=list)      # [(name, version)] already cached
    failed: list = field(default_factory=list)       # [(name, version, reason)]
    offline: bool = False


def update(base: str = BASE, cache: Path | None = None, keys=(), fetch=http_fetch, offline=False, names=None) -> Report:
    cache = Path(cache or D.cache_dir())
    rep = Report(offline=offline)
    mpath, meta_p = cache / "manifest.json", cache / "manifest.meta.json"
    try:
        meta = json.loads(read_file(meta_p, MAX_MANIFEST_BYTES)) if meta_p.exists() else {}
    except (OSError, ValueError):
        meta = {}
    body = _cached_manifest(cache, keys)
    if not offline:
        h = {}
        if body is not None and meta.get("etag"):
            h["If-None-Match"] = meta["etag"]
        if body is not None and meta.get("last_modified"):
            h["If-Modified-Since"] = meta["last_modified"]
        try:
            r = fetch(base + MANIFEST, h)
            if r.status == 304:
                rep.manifest = "not-modified"
            elif r.status == 200:
                if len(r.body) > MAX_MANIFEST_BYTES:
                    raise InputLimit("dictionary manifest exceeds its receive limit")
                ok = True
                if keys:
                    try:
                        s = fetch(base + MANIFEST + ".sig", {})
                        ok = s.status == 200 and verify_signature(r.body, s.body, keys)
                    except Exception as e:
                        ok = False
                        rep.manifest = f"rejected: signature not available ({e})"
                if ok:
                    json.loads(r.body)
                    if keys:
                        _atomic(cache / "manifest.json.sig", s.body)
                    else:
                        (cache / "manifest.json.sig").unlink(missing_ok=True)
                    _atomic(mpath, r.body)
                    body = r.body
                    _atomic(meta_p, json.dumps({"etag": r.headers.get("etag"), "last_modified": r.headers.get("last-modified"),
                                                "url": base + MANIFEST}).encode())
                    rep.manifest = "fetched"
                elif not rep.manifest:
                    rep.manifest = "rejected: bad signature"
        except Exception as e:                      # network down: fall back
            rep.offline = True
            rep.manifest = f"unreachable ({type(e).__name__})"
    if body is not None and not rep.manifest:
        rep.manifest = "cached (offline)"
    if body is None:
        body = read_file(D.ROOT / MANIFEST, MAX_MANIFEST_BYTES)
        rep.manifest = rep.manifest or "bundled (offline)"
    promoted = set()
    for group, number, item, relative in _items(json.loads(body)):
        name = group["name"]
        if names and name not in names:
            continue
        dest = cache / relative
        digest = item["sha256"]
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            rep.failed.append((name, number, "invalid SHA-256"))
            continue
        held = cache / ".quarantine" / digest
        # Optional files already acquired locally can be promoted without a download.
        if group.get("optional") and not names and not held.is_file():
            continue
        try:
            if not isinstance(item["size"], int) or not 0 <= item["size"] <= MAX_FILE_BYTES:
                raise InputLimit("dictionary exceeds its receive limit")
            if _matching_file(dest, item) is not None:
                if "version" in item:
                    rep.present.append((name, number))
                if held.is_file():
                    promoted.add(held)
                continue
            data = _matching_file(held, item)
            if data is None:
                if offline or rep.offline or (group.get("optional") and not names):
                    continue
                url = item["url"] if base == BASE else base + item["path"]
                data = fetch(url, {}).body
                if not _matches(data, item):
                    rep.failed.append((name, number, "size or SHA-256 mismatch"))
                    continue
            _atomic(dest, data)
            if held.is_file():
                promoted.add(held)
            rep.fetched.append((name, number, len(data)))
        except Exception as e:
            rep.failed.append((name, number, f"{type(e).__name__}: {e}"))
    if not rep.failed:
        for held in promoted:
            held.unlink(missing_ok=True)
    return rep


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--key", action="append", default=[], help="trusted Ed25519 public key (hex)")
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--base", default=BASE)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--import-file", type=Path, help="classify one local resource without network access")
    args = parser.parse_args(argv)
    if args.import_file is not None:
        status, digest = import_file(args.import_file, args.cache, args.key)
        print(status, digest)
        return 0
    r = update(args.base, args.cache, args.key, offline=args.offline)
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
