"""Reference dictionary update client (SPEC section 32.3).

    python -m scribe.dictupdate [--offline] [--key HEX ...] [--base URL] [--cache DIR]

1. Fetch the manifest (spec/dictionaries/manifest.json) with a conditional GET: If-None-Match with the cached ETag
   and If-Modified-Since with the cached Last-Modified. 304 means the cached manifest is current.
2. If trusted Ed25519 public keys are configured, fetch manifest.json.sig and verify it over the exact manifest
   bytes. Reuse a cached manifest only after verifying its stored signature with the configured keys.
3. The alpha template library (dictionary 7) updates only with the app. For other dictionaries, for every version that is not yet in the cache, fetch its raw URL and check the size and
   SHA-256 against the manifest before it is stored. A file that does not match is discarded.
4. Cached dictionary versions are kept at cache/<file>/v<version>/<name> so older messages still decode.
   The alpha starter library always uses its bundled version.
5. Offline (no network, or --offline), the cache and then the bundled files are used; nothing fails.

Only HTTPS URLs are fetched unless a local file or loopback HTTP base is configured for testing.
"""
from __future__ import annotations

import base64
import hashlib
import http.client
import ipaddress
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from urllib.parse import urlsplit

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


def _local_url(parts):
    if parts.scheme == "file":
        return parts.netloc in ("", "localhost")
    if parts.scheme != "http" or not parts.hostname:
        return False
    if parts.hostname == "localhost":
        return True
    try:
        return ipaddress.ip_address(parts.hostname).is_loopback
    except ValueError:
        return False


def _check_url(url, base):
    parts = urlsplit(url)
    if parts.username is None and (
        (parts.scheme == "https" and parts.hostname)
        or (_local_url(urlsplit(base)) and _local_url(parts))
    ):
        return
    raise ValueError(f"refusing dictionary URL {url!r}")


def http_fetch(url: str, headers: dict, timeout=20, *, base=BASE) -> Response:
    _check_url(url, base)

    class Redirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            _check_url(newurl, base)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    req = urllib.request.Request(url, headers={"User-Agent": "scribe-dictupdate/1", **headers})
    try:
        with urllib.request.build_opener(Redirect()).open(req, timeout=timeout) as r:
            return Response(r.status or 200, read_bounded(r), {k.lower(): v for k, v in r.headers.items()})
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return Response(304, b"", {k.lower(): v for k, v in e.headers.items()})
        raise


def _cache_destination(cache, dest):
    parent = dest.parent.resolve()
    destination = parent / dest.name
    if not parent.is_relative_to(cache) or not destination.resolve().is_relative_to(cache):
        raise ValueError("dictionary destination outside cache")
    return destination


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


def _catalog(body):
    catalog = json.loads(body)
    if not _is_dictionary_catalog(catalog):
        raise ValueError(BUNDLE_ONLY)
    for entry in catalog["dictionaries"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str) or not re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9_-]*", entry["name"]):
            raise ValueError("invalid dictionary name")
        ids = entry.get("dict_ids", [])
        if not isinstance(ids, list) or not all(type(i) is int for i in ids):
            raise ValueError("invalid dictionary IDs")
        if entry["name"] == "starter" or 7 in ids:
            continue
        if not isinstance(entry.get("versions"), list):
            raise ValueError("invalid dictionary versions")
        for version in entry["versions"]:
            if not isinstance(version, dict) or type(version.get("version")) is not int or version["version"] < 1:
                raise ValueError("invalid dictionary version")
            companions = version.get("companions", [])
            if not isinstance(companions, list):
                raise ValueError("invalid dictionary companions")
            for item in [version, *companions]:
                if not (isinstance(item, dict) and isinstance(item.get("path"), str)
                        and all(re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", part)
                                for part in item["path"].split("/"))
                        and isinstance(item.get("url"), str)
                        and type(item.get("size")) is int and 0 <= item["size"] <= MAX_FILE_BYTES
                        and isinstance(item.get("sha256"), str) and re.fullmatch("[0-9a-f]{64}", item["sha256"])):
                    raise ValueError("invalid dictionary file")
    return catalog


def update(base: str = BASE, cache: Path | None = None, keys=(), fetch=http_fetch, offline=False, names=None) -> Report:
    cache = Path(cache or D.cache_dir()).resolve()
    rep = Report(offline=offline)
    refusal = ("starter", 1, BUNDLE_ONLY)
    if names and set(names) == {"starter"}:
        return Report(manifest="rejected: " + BUNDLE_ONLY, failed=[refusal], offline=offline)
    if names and "starter" in names:
        rep.failed.append(refusal)
    mpath, meta_p = cache / "manifest.json", cache / "manifest.meta.json"
    sigpath = cache / "manifest.json.sig"
    if fetch is http_fetch:
        fetch = partial(http_fetch, base=base)

    m = None
    try:
        cached = read_file(mpath, MAX_MANIFEST_BYTES)
        if keys and not verify_signature(cached, read_file(sigpath, 256), keys):
            raise ValueError("bad cached signature")
        m = _catalog(cached)
    except FileNotFoundError:
        if keys and mpath.exists():
            rep.manifest = "rejected: missing cached signature"
    except (OSError, ValueError, RecursionError) as e:
        rep.manifest = f"rejected: {e}"

    if not offline:
        h = {}
        if m is not None:
            try:
                meta = json.loads(read_file(meta_p, MAX_MANIFEST_BYTES))
                if isinstance(meta, dict) and meta.get("url") == base + MANIFEST:
                    for key, header in (("etag", "If-None-Match"), ("last_modified", "If-Modified-Since")):
                        if isinstance(meta.get(key), str):
                            h[header] = meta[key]
            except (OSError, ValueError, RecursionError):
                pass
        try:
            r = fetch(base + MANIFEST, h)
            if r.status == 304 and m is not None:
                rep.manifest = "not-modified"
            elif r.status == 200:
                if len(r.body) > MAX_MANIFEST_BYTES:
                    raise InputLimit("dictionary manifest exceeds its receive limit")
                candidate = _catalog(r.body)
                if keys:
                    try:
                        sig = fetch(base + MANIFEST + ".sig", {})
                    except Exception as e:
                        raise ValueError("signature unavailable") from e
                    if sig.status != 200 or not verify_signature(r.body, sig.body, keys):
                        raise ValueError("bad signature")
                    _atomic(sigpath, sig.body)
                _atomic(mpath, r.body)
                _atomic(meta_p, json.dumps({"etag": r.headers.get("etag"), "last_modified": r.headers.get("last-modified"),
                                            "url": base + MANIFEST}).encode())
                m = candidate
                rep.manifest = "fetched"
            else:
                rep.manifest = f"rejected: unexpected HTTP status {r.status}"
        except (ValueError, RecursionError) as e:
            rep.manifest = f"rejected: {e}"
        except (OSError, http.client.HTTPException) as e:
            rep.offline = True
            rep.manifest = rep.manifest or f"unreachable ({type(e).__name__})"
    if rep.manifest == "rejected: " + BUNDLE_ONLY:
        if refusal not in rep.failed:
            rep.failed.append(refusal)
        return rep
    if m is None:
        m = _catalog(read_file(D.ROOT / MANIFEST, MAX_MANIFEST_BYTES))
        rep.manifest = rep.manifest or "bundled (offline)"
    else:
        rep.manifest = rep.manifest or "cached (offline)"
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
                    resolved = _cache_destination(cache, dest)
                except (OSError, ValueError, RuntimeError) as e:
                    rep.failed.append((d["name"], v["version"], str(e)))
                    continue
                try:
                    cached = resolved.exists() and hashlib.sha256(read_file(resolved)).hexdigest() == v["sha256"]
                except (OSError, ValueError):
                    cached = False
                if cached:
                    if v is v0:
                        rep.present.append((d["name"], v["version"]))
                    continue
                if offline or rep.offline:
                    continue
                try:
                    url = v["url"] if base == BASE else base + v["path"]
                    r = fetch(url, {})
                    b = r.body
                    if r.status != 200 or len(b) != v["size"] or hashlib.sha256(b).hexdigest() != v["sha256"]:
                        rep.failed.append((d["name"], v["version"], "size or SHA-256 mismatch"))
                        continue
                    _atomic(_cache_destination(cache, dest), b)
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
    return 1 if r.failed or r.manifest.startswith("rejected:") else 0


if __name__ == "__main__":
    sys.exit(main())
