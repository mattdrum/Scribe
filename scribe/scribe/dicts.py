"""Dictionary framework (SPEC section 32): one registry of independent, versioned dictionaries.

Every dictionary has a small integer ``dict_id`` and an append-only ``version``: a later version only adds entries at
the end, so a code sent against version N decodes the same with any version >= N. The receiver installs each
dictionary independently (bundled in the repository, or fetched with ``dictupdate`` from the manifest,
spec/dictionaries/manifest.json) and keeps every version it has seen.

    id  name        file                                        used by
    0   equipment   spec/equipment/equipment-dict-v1.json       ext 65 (EQUIP dict_id field), lexicon sub 0/1
    1   terms       spec/lexicon/lexicon-v1.json  (terms)       lexicon term segments (ext 66)
    2   names       spec/lexicon/lexicon-v1.json  (names)       lexicon name segments (ext 66)
    3   places      spec/places/places-v1.json                  lexicon sub 3, form "place" values (ext 68)
    4   forms       spec/forms/forms-v1.json                    form records (ext 68), lexicon sub 6
    5   weather     spec/weather/weather-v1.json                lexicon sub 5, form enums
    6   phrases     spec/phrases/phrases-v1.json                lexicon sub 4 (phrase with slots)

Ids 1 and 2 share one file and one version (the lexicon's). Ext 65 already carried a dict_id (default 0) and a
version; ext 66 carries the lexicon and equipment versions in its versions field. Nothing about those bytes changes:
the registry names what they already meant, and the new dictionaries join the same scheme.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Info:
    dict_id: int
    name: str
    path: str          # repository-relative path of the bundled file
    ext: tuple         # extension ids that use it
    section: str       # SPEC section
    licence: str
    optional: bool = False


REGISTRY = {
    0: Info(0, "equipment", "spec/equipment/equipment-dict-v1.json", (65, 66), "29", "CC0 (SCRIBE compilation)"),
    1: Info(1, "terms", "spec/lexicon/lexicon-v1.json", (66,), "30", "CC0 (SCRIBE compilation of cited public sources)"),
    2: Info(2, "names", "spec/lexicon/lexicon-v1.json", (66,), "30", "CC0 (US Census and SSA public data)"),
    3: Info(3, "places", "spec/places/places-v1.json", (66, 68), "32.5",
            "Public domain (OurAirports, FAA, NWS) and CC0 (Wikidata ISO 3166 codes)"),
    4: Info(4, "forms", "spec/forms/forms-v1.json", (66, 68), "32.6", "Public domain (FEMA, NWS) and cited form layouts"),
    5: Info(5, "weather", "spec/weather/weather-v1.json", (66, 68), "32.7", "Public domain (NOAA/NWS) and WMO code tables"),
    6: Info(6, "phrases", "spec/phrases/phrases-v1.json", (66,), "32.8", "CC0 (SCRIBE) with cited ARRL/Red Cross texts"),
    7: Info(7, "starter", "spec/starter/starter-pack-v1.json", (67,), "31", "CC0 (SCRIBE); fonts and symbols are the receiver's own"),
    8: Info(8, "regions", "spec/regions/tn-emops-v1.json", (0,), "15.10",
            "Public domain (U.S. Census Bureau TIGER/Line 2023)", optional=True),
    9: Info(9, "kjv", "spec/scripture/kjv-v1.json", (66,), "32.4", "Public domain outside the UK; Crown printing rights in the UK", optional=True),
    10: Info(10, "web", "spec/scripture/web-v1.json", (66,), "32.4", "World English Bible, public domain", optional=True),
}
BY_NAME = {i.name: i for i in REGISTRY.values()}
# The dictionary ids that are files of their own on the manifest (1 and 2 travel as the lexicon file)
FILES = {"equipment": [0], "lexicon": [1, 2], "places": [3], "forms": [4], "weather": [5], "phrases": [6], "starter": [7],
         "regions": [8], "kjv": [9], "web": [10]}


def cache_dir() -> Path:
    return Path(os.environ.get("SCRIBE_DICT_CACHE") or Path.home() / ".cache" / "scribe" / "dictionaries")


def file_name(dict_id: int) -> str:
    return next(k for k, v in FILES.items() if dict_id in v)


def installed_versions(dict_id: int) -> list:
    """Versions in the update cache (dictupdate) for this dictionary's file, ascending."""
    d = cache_dir() / file_name(dict_id)
    if not d.is_dir():
        return []
    return sorted(int(p.name[1:]) for p in d.iterdir() if p.name.startswith("v") and p.name[1:].isdigit())


def path(dict_id: int, version: int | None = None) -> Path:
    """The newest installed file for a dictionary (or a given version): the update cache first, then the bundled copy."""
    info = REGISTRY[dict_id]
    vs = installed_versions(dict_id)
    if version is not None:
        vs = [v for v in vs if v == version]
    for v in reversed(vs):
        p = cache_dir() / file_name(dict_id) / f"v{v}" / Path(info.path).name.replace("-v1.", f"-v{v}.")
        if p.exists():
            return p
    return ROOT / info.path


_CACHE = {}


def data(dict_id: int) -> dict:
    p = path(dict_id)
    if p not in _CACHE:
        _CACHE[p] = json.loads(p.read_text(encoding="utf-8"))
    return _CACHE[p]


def version(dict_id: int) -> int:
    return data(dict_id)["version"]


# ------------------------------------------------------------------ entry text (what a code decodes to)
class Places:
    FORMS = ("name", "code", "qualified")

    def __init__(self, d):
        self.data = d
        self.entries = d["entries"]
        self.cat_name = {v: k for k, v in d["cats"].items()}
        self._code = None

    def text(self, index: int, form: int) -> str | None:
        if not 0 <= index < len(self.entries):
            return None
        cat, code, name, qual = self.entries[index][:4]
        if form == 0:
            return name
        if form == 1:
            return code
        if form == 2:
            return f"{name}, {qual}" if qual else name
        return None

    def index_of_code(self, code: str):
        if self._code is None:
            self._code = {}
            for i, e in enumerate(self.entries):
                self._code.setdefault(e[1], i)
        return self._code.get(code)

    def info(self, index: int) -> dict | None:
        if not 0 <= index < len(self.entries):
            return None
        e = self.entries[index]
        return {"cat": self.cat_name[e[0]], "code": e[1], "name": e[2], "qual": e[3], "lat": e[4], "lon": e[5], "extra": e[6]}

    def token_strings(self):
        """(string, index, form) the lexicon encoder may code. Bare names only where they are distinctive (countries,
        subdivisions, airports, '... County'); zone and county codes and bare zone names are not coded in free text
        (a zone name such as 'Central' or a FIPS number is too likely to be something else); qualified forms always."""
        for i, e in enumerate(self.entries):
            cat, code, name, qual = self.cat_name[e[0]], e[1], e[2], e[3]
            if len(name) >= 4 and cat != "nws_zone":
                yield name, i, 0
            if cat in ("airport", "subdivision", "nws_zone") and len(code) >= 4:
                yield code, i, 1
            if qual:
                yield f"{name}, {qual}", i, 2


def places() -> Places:
    d = data(3)
    k = ("places", id(d))
    if k not in _CACHE:
        _CACHE[k] = Places(d)
    return _CACHE[k]


def weather_text(index: int) -> str | None:
    t = data(5)["texts"]
    return t[index][0] if 0 <= index < len(t) else None


def phrase(index: int) -> str | None:
    p = data(6)["phrases"]
    return p[index][0] if 0 <= index < len(p) else None


def generic_text(dict_id: int, index: int) -> str | None:
    """Lexicon sub 6: an entry of any dictionary that has a "texts" list (forms 4, weather 5)."""
    if dict_id not in REGISTRY or dict_id in (0, 1, 2, 3, 6):
        return None
    t = data(dict_id).get("texts", [])
    return t[index][0] if 0 <= index < len(t) else None


def summary() -> list:
    """[(dict_id, name, version, entries, bytes)] for the bundled dictionaries."""
    out = []
    for i, info in REGISTRY.items():
        p = ROOT / info.path
        d = json.loads(p.read_text(encoding="utf-8"))
        n = {0: lambda: sum(len(c["entries"]) for c in d["categories"].values()), 1: lambda: len(d["terms"]),
             2: lambda: len(d["names"]), 3: lambda: len(d["entries"]), 4: lambda: len(d["forms"]),
             5: lambda: len(d["texts"]), 6: lambda: len(d["phrases"]), 7: lambda: len(d.get("templates", [])),
             8: lambda: len(d.get("companions", [])), 9: lambda: len(d["texts"]), 10: lambda: len(d["texts"])}[i]()
        out.append((i, info.name, d["version"], n, p.stat().st_size))
    return out
