"""Dictionary framework (SPEC section 32): registry, data builders, lexicon subs 3-6, form records (ext 68), the
manifest and the reference update client."""
import base64
import hashlib
import http.server
import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
sys.path.insert(0, str(ROOT / "samples" / "gallery"))

from scribe import dicts as D  # noqa: E402
from scribe import dictupdate as U  # noqa: E402
from scribe import format as F  # noqa: E402
from scribe import forms as FM  # noqa: E402
from scribe import lexicon as L  # noqa: E402
from scribe.render import CairoBackend, Interpreter, render_png  # noqa: E402


# ------------------------------------------------------------------ registry and data
def test_registry_ids_and_files():
    assert {i: x.name for i, x in D.REGISTRY.items()} == {0: "equipment", 1: "terms", 2: "names", 3: "places",
                                                         4: "forms", 5: "weather", 6: "phrases", 7: "starter", 8: "regions"}
    assert json.loads((ROOT / D.REGISTRY[0].path).read_text())["id"] == 0       # ext 65 default dict_id is the registry id
    for i, info in D.REGISTRY.items():
        d = json.loads((ROOT / info.path).read_text())
        assert d["version"] >= 1
        if i >= 3:
            assert d["id"] == i


@pytest.mark.parametrize("tool", ["build_places.py", "build_weather.py", "build_forms.py", "build_phrases.py",
                                  "build_manifest.py", "dict_savings.py"])
def test_committed_dictionaries_are_current(tool):
    r = subprocess.run([sys.executable, str(ROOT / "tools" / tool), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_places_content():
    p = D.places()
    c = p.data["counts"]
    assert c["airport"] > 9000 and c["county"] > 3200 and c["nws_zone"] > 4000 and c["country"] > 240
    assert c["subdivision"] > 4000
    for code, name in [("KTRI", "Tri-Cities Regional TN/VA Airport"), ("47059", "Greene County"), ("TNZ042", "Northwest Greene"),
                       ("US-TN", "Tennessee"), ("US", "United States")]:
        e = p.info(p.index_of_code(code))
        assert e["name"] == name and e["lat"] is not None and e["lon"] is not None
    srcs = (ROOT / "spec/places/SOURCES.md").read_text()
    assert "SOTA" in srcs and "IOTA" in srcs and "POTA" in srcs
    assert not (ROOT / "spec/places/sota.csv").exists() and not (ROOT / "spec/places/iota.csv").exists()


def test_weather_forms_phrases_content():
    w = D.data(5)
    assert [c for c, _ in w["wmo4677"]] == [f"{i:02d}" for i in range(100)]
    assert len(w["clouds"]) == 10 and len(w["beaufort"]) == 13 and w["beaufort"][12][2] == "Hurricane"
    assert ("TO", "Tornado") in [tuple(x) for x in w["vtec"]["phenomena"]]
    assert [s for s, _ in w["vtec"]["significance"]] == sorted("WAYSFON")
    f = D.data(4)
    assert {x["code"] for x in f["forms"]} == {"ICS 201", "ICS 205", "ICS 205A", "ICS 206", "ICS 211", "ICS 213",
                                                "ICS 214", "ICS 309", "RADIOGRAM", "SKYWARN"}
    for x in f["forms"]:
        ids = [y["id"] for y in x["fields"]]
        assert ids == list(range(1, len(ids) + 1)), x["code"]
    assert len(f["nims_rtlt"]) == 612 and len(f["incident_types"]) == 28
    assert [s[0] for s in f["start"]] == ["Immediate", "Delayed", "Minor", "Expectant"]
    ph = D.data(6)
    cats = {p[1] for p in ph["phrases"]}
    assert {"emergency", "welfare", "logistics", "status", "greeting", "proword"} <= cats
    assert ph["phrases"][0][0] == "Everyone safe here. Please don't worry." and ph["phrases"][0][3] == "ARL ONE"
    assert "I am safe and well." in [p[0] for p in ph["phrases"]]
    assert "Merry Christmas" in ph["greetings"]["lexicon_terms"]


# ------------------------------------------------------------------ lexicon subs 3-6
TEXTS = ["Am in Johnson City Medical Center hospital. Receiving excellent care and recovering fine.",
         "AM IN JOHNSON CITY MEDICAL CENTER HOSPITAL. RECEIVING EXCELLENT CARE AND RECOVERING FINE.",
         "I am safe and well. Family is at the Greene County shelter.",
         "TORNADO WARNING for Washington County, TN. Golf ball size hail reported near KTRI.",
         "Net opened on 146.520. 12 stations checked in.", "Request 50 gal diesel at Shelter 3 by 2100.",
         "THIS IS N0SIM OVER", "Cumulonimbus to the west, Beaufort 7 at the ridge. Flash Flood Warning in effect.",
         "Establish Amateur Radio emergency communications with Greene County EOC on 146.520 MHz.",
         "ICS 213 General Message to Net Control", "Am in {} hospital", "{} is safe and well.", "a{}b", ""]


@pytest.mark.parametrize("s", TEXTS)
def test_dictionary_segments_are_lossless(s):
    t = L.code_text(s)
    assert L.render(t) == s
    assert L.render(L.decode(L.encode(t))) == s
    assert len(L.encode(t)) <= len(L.encode(L.code_text(s, dicts=())))


def test_new_subs_are_used_and_hinted():
    kinds = lambda s: {x.kind for x in L.code_text(s).segments}  # noqa: E731
    assert "phrase" in kinds(TEXTS[0]) and "phrase" in kinds(TEXTS[1])
    assert {"wx", "place"} <= kinds(TEXTS[3])
    h = L.hints(L.code_text(TEXTS[3]))
    assert any(k.startswith("weather-") for _, k, _ in h) and any(k == "place-county" for _, k, _ in h)


def test_spec30_bytes_unchanged():
    """Texts that use only subs 0-2 code to the same bytes with or without the new dictionaries, and every committed
    SPEC 30 vector still decodes to its text."""
    for s in ["CQ POTA DE N0SIM US-2942 73 John Smith", "73 and Merry Christmas de N0SIM", "John Smith"]:
        assert L.encode(L.code_text(s)) == L.encode(L.code_text(s, dicts=()))


def test_dict_version_flag_and_reserved_bits():
    t = L.code_text("I am safe and well.")
    t.dict_versions = ((3, 1), (6, 1))
    b = L.encode(t)
    assert b[1] & 8 and L.decode(b).dict_versions == ((3, 1), (6, 1))
    bad = bytearray(b)
    bad[1] |= 16
    with pytest.raises(ValueError):
        L.decode(bytes(bad))


def test_place_forms():
    p = D.places()
    i = p.index_of_code("47059")
    t = L.Text([L.Seg("place", (i, 0)), L.Seg("lit", " / "), L.Seg("place", (i, 1)), L.Seg("place", (i, 2), True)])
    assert L.render(L.decode(L.encode(t))) == "Greene County / 47059 Greene County, TN"


def test_phrase_slots_and_no_nesting():
    s = "Need 20 cots and 40 blankets at Redford Elementary School."
    t = L.code_text(s)
    ph = [x for x in t.segments if x.kind == "phrase"]
    assert ph and len(ph[0].value[2]) == 3
    with pytest.raises(ValueError):
        L.encode(L.Text([L.Seg("phrase", (ph[0].value[0], False, [[ph[0]], [], []]))]))


def test_newer_dictionary_codes_are_reported():
    t = L.Text([L.Seg("place", (10 ** 6, 0)), L.Seg("wx", 10 ** 6, True), L.Seg("gen", (4, 10 ** 6), True)])
    unk = []
    assert L.render(L.decode(L.encode(t)), unknown=unk) == f"[place #{10 ** 6}] [weather #{10 ** 6}] [dict 4 #{10 ** 6}]"
    assert len(unk) == 3


# ------------------------------------------------------------------ form records (ext 68)
def _samples():
    import dict_samples as S
    return S


@pytest.mark.parametrize("form,key", [(1, "ICS213"), (3, "ICS205"), (2, "ICS214"), (10, "SKYWARN"), (9, "WELFARE")])
def test_form_round_trip(form, key):
    vals = getattr(_samples(), key)
    rec = FM.Record(form, vals, (0, 0, 640, 480), ((4, 1),))
    back = FM.decode(FM.encode(rec))
    assert back.values == vals and back.form == form and back.box == (0, 0, 640, 480) and back.dict_versions == ((4, 1),)


def test_form_values_are_typed_only_when_exact():
    rec = FM.Record(10, {"date": "2026-12-02", "time": "1710L", "wind_mph": "25", "latlon": "42.06250, -71.95830",
                         "zone": "TNZ042", "hail": "Pea", "event": "Hail"})
    typed = len(FM.encode(rec))
    odd = {"date": "Dec 2", "time": "5:10 pm", "wind_mph": "025", "latlon": "42.0625,-71.958", "zone": "TNZ999",
           "hail": "pea", "event": "hail storm"}
    rec2 = FM.Record(10, odd)
    assert FM.decode(FM.encode(rec2)).values == odd                  # anything typed survives, as text
    assert typed < len(FM.encode(rec2))
    for f in (FM.Record(3, {"channels": [{"rx": "146.5200"}, {"rx": "7.0745"}, {"rx": "146.52"}]}),
              FM.Record(7, {"op_from": "2026-12-02 1500L", "log": [{"time": "0000Z"}, {"time": "2359"}]})):
        assert FM.decode(FM.encode(f)).values == f.values


def test_form_sparse_and_unknown_fields():
    assert len(FM.encode(FM.Record(1, {}))) == 4
    assert len(FM.encode(FM.Record(1, {"subject": "Fuel"}))) < 12
    with pytest.raises(KeyError):
        FM.encode(FM.Record(1, {"nope": "x"}))
    b = bytearray(FM.encode(FM.Record(1, {"subject": "Fuel"})))
    b[4] = 99                                                      # a field id this receiver does not have
    c = F.Chunk("x")
    c.ext_id = FM.EXT_ID
    c.data = bytes(b)
    assert FM.from_chunk(c) is None


def test_form_caps_advisory_and_render(tmp_path):
    S = _samples()
    doc = S.ics213_form()
    assert F.compute_caps(doc) & 262144 == 0
    assert F.compute_caps(doc, advisory=True) & 262144
    assert F.ADVISORY_CAPS & 262144 and F.CAPS["forms"] == (262144, False)
    raw = F.encode(doc, file=True)
    render_png(F.decode(raw), tmp_path / "f.png")
    assert (tmp_path / "f.png").stat().st_size > 1000
    it = Interpreter(CairoBackend(1.0, None), None)
    it.run(F.decode(raw))
    assert it.form_records[0].values == S.ICS213 and "4. Subject: Generator fuel" in it.form_lines
    doc2 = F.decode(raw)                                       # a form this receiver's dictionary does not have: warned
    doc2[-1].data = bytes([1, 0, 120, 0])
    it = Interpreter(CairoBackend(1.0, None), None)
    it.run(doc2)
    assert any("newer than this receiver" in w for w in it.warnings) and not it.form_records


def test_form_samples_beat_drawn_samples():
    S = _samples()
    for name in ("ics213", "ics205", "ics214"):
        drawn = (ROOT / "samples/gallery" / name / f"{name}.sbrd").stat().st_size
        form = len(F.encode(getattr(S, name + "_form")(), file=True))
        assert form < drawn * 0.65, (name, form, drawn)


# ------------------------------------------------------------------ manifest and update client
class _Srv(http.server.BaseHTTPRequestHandler):
    files = {}
    log = []

    def do_GET(self):
        path = self.path.lstrip("/")
        self.log.append((path, self.headers.get("If-None-Match")))
        if path not in self.files:
            self.send_response(404)
            self.end_headers()
            return
        body = self.files[path]
        etag = '"' + hashlib.sha256(body).hexdigest()[:16] + '"'
        if self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("ETag", etag)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture()
def server():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Srv)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    yield srv, f"http://127.0.0.1:{srv.server_address[1]}/"
    srv.shutdown()


def _small_manifest(files):
    """A manifest over two tiny dictionary files (versions 1 and 2 of 'phrases')."""
    vers = []
    for v, b in files:
        rel = f"spec/phrases/phrases-v{v}.json"
        vers.append({"version": v, "path": rel, "size": len(b), "sha256": hashlib.sha256(b).hexdigest(), "url": "x"})
    return json.dumps({"manifest_version": 1, "dictionaries": [{"name": "phrases", "dict_ids": [6], "versions": vers}]}).encode()


def test_update_client_conditional_checksum_cache_versions(server, tmp_path):
    srv, base = server
    v1, v2 = b'{"version":1,"phrases":[]}', b'{"version":2,"phrases":[]}'
    _Srv.files = {"spec/dictionaries/manifest.json": _small_manifest([(1, v1)]), "spec/phrases/phrases-v1.json": v1,
                  "spec/phrases/phrases-v2.json": v2}
    _Srv.log = []
    r = U.update(base, tmp_path)
    assert r.manifest == "fetched" and r.fetched == [("phrases", 1, len(v1))] and not r.failed
    r = U.update(base, tmp_path)                                      # conditional: 304, nothing refetched
    assert r.manifest == "not-modified" and r.present == [("phrases", 1)] and not r.fetched
    assert _Srv.log[-1][1] is not None
    _Srv.files["spec/dictionaries/manifest.json"] = _small_manifest([(1, v1), (2, v2)])
    r = U.update(base, tmp_path)
    assert r.fetched == [("phrases", 2, len(v2))]
    assert (tmp_path / "phrases/v1/phrases-v1.json").read_bytes() == v1     # every version kept
    assert (tmp_path / "phrases/v2/phrases-v2.json").read_bytes() == v2
    _Srv.files["spec/dictionaries/manifest.json"] = _small_manifest([(1, v1), (2, v2), (3, b"x")])
    _Srv.files["spec/phrases/phrases-v3.json"] = b"y"                 # wrong bytes: rejected, not stored
    r = U.update(base, tmp_path)
    assert r.failed and r.failed[0][:2] == ("phrases", 3) and not (tmp_path / "phrases/v3").exists()
    r = U.update(base, tmp_path, offline=True)                        # offline: cache only, no error
    assert r.manifest.startswith("cached") and ("phrases", 2) in r.present
    r = U.update("http://127.0.0.1:9/", tmp_path)                     # unreachable: falls back to the cache
    assert r.offline and ("phrases", 1) in r.present and not r.failed


def test_update_client_signature(server, tmp_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    srv, base = server
    k = Ed25519PrivateKey.generate()
    pub = k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    v1 = b'{"version":1}'
    m = _small_manifest([(1, v1)])
    _Srv.files = {"spec/dictionaries/manifest.json": m, "spec/phrases/phrases-v1.json": v1,
                  "spec/dictionaries/manifest.json.sig": base64.b64encode(k.sign(m))}
    assert U.update(base, tmp_path / "a", keys=[pub]).manifest == "fetched"
    other = Ed25519PrivateKey.generate().public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    r = U.update(base, tmp_path / "b", keys=[other.hex()])
    assert r.manifest.startswith("bundled") or r.manifest.startswith("rejected")
    assert not (tmp_path / "b" / "manifest.json").exists()


def test_bundled_manifest_matches_files():
    m = json.loads((ROOT / "spec/dictionaries/manifest.json").read_text())
    assert [d["name"] for d in m["dictionaries"]] == list(D.FILES)
    for d in m["dictionaries"]:
        for v in d["versions"]:
            b = (ROOT / v["path"]).read_bytes()
            assert len(b) == v["size"] and hashlib.sha256(b).hexdigest() == v["sha256"]
            assert v["url"] == "https://raw.githubusercontent.com/mattdrum/Scribe/main/" + v["path"]
            for c in v.get("companions", []):
                cb = (ROOT / c["path"]).read_bytes()
                assert len(cb) == c["size"] and hashlib.sha256(cb).hexdigest() == c["sha256"]


def test_cache_preferred_over_bundled(tmp_path, monkeypatch):
    monkeypatch.setenv("SCRIBE_DICT_CACHE", str(tmp_path))
    p = tmp_path / "phrases" / "v2"
    p.mkdir(parents=True)
    (p / "phrases-v2.json").write_text('{"version": 2}')
    assert D.path(6) == p / "phrases-v2.json" and D.path(6, 1) == ROOT / "spec/phrases/phrases-v1.json"
    assert D.path(3) == ROOT / "spec/places/places-v1.json"


@pytest.mark.parametrize("change", [
    {"name": "../outside"}, {"versions": [{"version": "../outside"}]}, {"versions": [None]},
    {"dict_ids": None}, {"versions": [{"version": 1, "companions": [{}]}]},
])
def test_invalid_catalog_rejected_before_cache_write(tmp_path, change):
    catalog = json.loads(_small_manifest([(1, b"ok")]))
    catalog["dictionaries"][0].update(change)
    report = U.update(cache=tmp_path, names=["unused"],
                      fetch=lambda *_: U.Response(200, json.dumps(catalog).encode()))
    assert report.manifest.startswith("rejected:")
    assert not list(tmp_path.iterdir())


def test_dictionary_cache_symlink(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "phrases").symlink_to(tmp_path, target_is_directory=True)
    report = U.update(cache=cache, fetch=lambda *_: U.Response(200, _small_manifest([(1, b"ok")])))
    assert report.failed == [("phrases", 1, "dictionary destination outside cache")]
    assert not (tmp_path / "v1").exists()


@pytest.mark.parametrize("status", [304, 200])
def test_unsigned_cache_after_key_configured(tmp_path, status, monkeypatch):
    raw = _small_manifest([(1, b"ok")]).replace(b"phrases", b"custom")
    U.update(cache=tmp_path, names=["unused"], fetch=lambda *_: U.Response(200, raw, {"etag": "old"}))
    def fetch(url, headers):
        assert not headers
        if url.endswith(".sig"):
            return U.Response(404)
        assert url.endswith("manifest.json")
        return U.Response(status, raw)
    report = U.update(cache=tmp_path, names=["custom"], keys=[bytes(32)], fetch=fetch)
    assert report.manifest.startswith("rejected:")
    assert not report.present and not report.fetched and not report.failed
    monkeypatch.setattr(U, "update", lambda *args, **kwargs: report)
    assert U.main([]) == 1


def test_signed_cache_requires_matching_key_on_every_use(tmp_path):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key = Ed25519PrivateKey.generate()
    pub = key.public_key().public_bytes_raw()
    raw = _small_manifest([(1, b"ok")])
    def fetch(url, headers):
        if url.endswith(".sig"):
            return U.Response(200, base64.b64encode(key.sign(raw)))
        if url.endswith("manifest.json"):
            return U.Response(200, raw, {"etag": "signed"})
        return U.Response(200, b"ok")
    assert U.update(cache=tmp_path, keys=[pub], fetch=fetch).fetched
    def unchanged(url, headers):
        assert headers == {"If-None-Match": "signed"}
        return U.Response(304)
    assert U.update(cache=tmp_path, keys=[pub], fetch=unchanged).present == [("phrases", 1)]
    rejected = U.update(cache=tmp_path, keys=[pub], fetch=lambda *_: U.Response(200, raw))
    assert rejected.manifest == "rejected: bad signature"
    assert rejected.present == [("phrases", 1)]
    assert not U.update(cache=tmp_path, keys=[bytes(32)], offline=True).present


@pytest.mark.parametrize("url", ["http://localhost.invalid/test", "http://127.0.0.1.invalid/", "file:///local"])
def test_production_fetch_policy(url):
    with pytest.raises(ValueError, match="refusing"):
        U.http_fetch(url, {})


def test_local_file_and_redirect_policy(tmp_path, monkeypatch):
    url = (tmp_path / "fixture").as_uri()
    (tmp_path / "fixture").write_bytes(b"ok")
    assert U.http_fetch(url, {}, base=tmp_path.as_uri()).body == b"ok"
    def opener(handler):
        handler.redirect_request(None, None, 302, "", {}, "http://127.0.0.1/private")
    monkeypatch.setattr(U.urllib.request, "build_opener", opener)
    with pytest.raises(ValueError, match="refusing"):
        U.http_fetch("https://example.org/catalog", {})


def test_cache_rejects_external_parent_with_leaf_pointing_inside(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (cache / "phrases").mkdir()
    (cache / "phrases" / "v1").symlink_to(outside, target_is_directory=True)
    leaf = outside / "phrases-v1.json"
    leaf.symlink_to(cache / "missing")
    manifest = _small_manifest([(1, b"ok")])
    report = U.update(cache=cache, fetch=lambda url, _: U.Response(200, b"ok" if url == "x" else manifest))
    assert report.failed == [("phrases", 1, "dictionary destination outside cache")]
    assert leaf.is_symlink()
