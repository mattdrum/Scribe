#!/usr/bin/env python3
"""Build the machine-readable equipment dictionary from spec/equipment/*.csv.

    python tools/build_equipment.py            # writes equipment-dict-v1.json, .sbeq, STATS.md, SOURCES.md
    python tools/build_equipment.py --check    # verify ids are dense, unique and unchanged vs the committed JSON

Rules the build enforces (append-only dictionary):
  * ids in each CSV are unique and dense (0..n-1);
  * every entry of the committed JSON keeps its id and its identity columns (make/model/name);
  * a new entry takes the next id. Bump DICT_VERSION in this file when entries are appended after a release.
"""
import csv
import json
import sys
import zlib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import equip  # noqa: E402

EQ = ROOT / "spec" / "equipment"
DICT_VERSION = 1
NUMERIC = {"id", "bands_mask", "modes_mask", "max_power_w", "year_intro", "year_from", "year_to", "max_output_w",
           "z_ohm", "loss_30mhz", "loss_50mhz", "loss_150mhz", "loss_450mhz", "loss_900mhz", "vertical_load_kg",
           "vertical_momentary_kg", "max_current_a", "face_width_in", "std_guyed_height_ft", "effective_moment_ftlb"}
IDENT = {"rig": ("make", "model"), "antenna": ("make", "model"), "amplifier": ("make", "model"), "tuner": ("make", "model"),
         "power": ("make", "model"), "interface": ("make", "model"), "accessory": ("make", "model"), "rotator": ("make", "model")}


def load_cat(file, cat):
    rows = []
    with open(EQ / f"{file}.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            e = {}
            for k, v in r.items():
                if v is None or v == "":
                    continue
                if k in NUMERIC:
                    try:
                        x = float(v)
                        v = int(x) if x == int(x) else x
                    except ValueError:
                        pass
                e[k] = v
            rows.append(e)
    ids = [e["id"] for e in rows]
    assert ids == list(range(len(rows))), f"{file}.csv ids must be dense 0..n-1 in order"
    return rows


def build():
    data = {"dictionary": "SCRIBE equipment dictionary", "id": 0, "version": DICT_VERSION,
            "format": "SPEC section 29", "bands": equip.BANDS, "mode_bits": equip.MODE_BITS, "ifaces": equip.IFACES,
            "roles": equip.ROLES, "categories": {}}
    for file, cat in equip.FILE_CAT.items():
        entries = load_cat(file, cat)
        data["categories"][cat] = {"cat": equip.CAT[cat], "file": f"{file}.csv", "count": len(entries), "entries": entries}
    return data


def check_append_only(new):
    p = EQ / "equipment-dict-v1.json"
    if not p.exists():
        return
    old = json.loads(p.read_text(encoding="utf-8"))
    for cat, c in old["categories"].items():
        ident = IDENT.get(cat, ("name",))
        ne = new["categories"][cat]["entries"]
        assert len(ne) >= len(c["entries"]), f"{cat}: entries removed"
        for o, n in zip(c["entries"], ne):
            for k in ident:
                assert o.get(k) == n.get(k), f"{cat} id {o['id']}: {k} changed {o.get(k)!r} -> {n.get(k)!r} (ids are append-only)"


def stats(data, binary):
    j = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    lines = ["# Equipment dictionary statistics", "", f"Dictionary id 0, version {data['version']}.", "",
             "| category | code | entries | with source URL |", "|---|---:|---:|---:|"]
    tot = 0
    for cat, c in data["categories"].items():
        e = c["entries"]
        src = sum(1 for x in e if x.get("source_url") or x.get("url"))
        lines.append(f"| {cat} | {c['cat']} | {len(e)} | {src} |")
        tot += len(e)
    lines += [f"| **total** | | **{tot}** | |", "",
              f"JSON `equipment-dict-v1.json`: {len(j):,} bytes ({len(zlib.compress(j, 9)):,} deflated).  ",
              f"Compact binary `equipment-dict-v1.sbeq` (names and the main numeric facts): {len(binary):,} bytes "
              f"({len(zlib.compress(binary, 9)):,} deflated).", ""]
    rigs = data["categories"]["rig"]["entries"]
    mk = Counter(r.get("make", "") for r in rigs)
    ty = Counter(r.get("type", "") for r in rigs)
    lines += ["## Rigs by type", "", "| type | count |", "|---|---:|"] + [f"| {k} | {v} |" for k, v in ty.most_common()]
    lines += ["", "## Rigs by make (top 30)", "", "| make | count |", "|---|---:|"] + [f"| {k} | {v} |" for k, v in mk.most_common(30)]
    have = lambda f: sum(1 for r in rigs if r.get(f) not in (None, ""))
    lines += ["", "## Rig field coverage", "", "| field | filled | of |", "|---|---:|---:|"]
    for f in ("bands", "modes", "max_power_w", "year_from", "year_to", "source_url"):
        lines.append(f"| {f} | {have(f)} | {len(rigs)} |")
    return "\n".join(lines) + "\n"


CAVEATS = {
    "rig": "Bands, power, modes and years come from the RigPix model page or table (facts only, one URL per entry); 39 newer "
           "or non-RigPix entries (Lab599, QRP Labs, KiwiSDR, RX-888, RTL-SDR Blog, Meshtastic/LoRa nodes) cite a vendor or project "
           "page. A blank field means the source did not state it. RigPix is a third-party site: the dictionary records facts "
           "and links, not its text.",
    "computer": "Generic classes. The Raspberry Pi 5, 4B, 3B+ and Zero 2 W rows carry specifications from the search results for "
                "raspberrypi.com (the site returned HTTP 403 to a direct fetch); the Pi 4 RAM options are left blank because "
                "the page excerpt was inconsistent.",
    "antenna": "Generic types have no source (they are definitions, not products). Commercial models come from the RigPix "
               "antenna table; the gain and size columns are blank unless the table gave them.",
    "tower": "ROHN 25G, 45G and 55G come from the ROHN product literature (face width, section length, guyed height). "
             "Generic classes (crank-up, tilt-over, push-up mast, fiberglass pole) have no figures.",
    "rotator": "Hy-Gain HAM-IV and T2X: wind area, effective moment and mast size from the owner's manuals (the manuals state no "
               "vertical load rating, so it is blank). CD-45II and AR-40: the ARRL table as reproduced by Nuts & Volts. Yaesu G-450A, "
               "G-800DXA, G-1000DXA, G-2800DXA: continuous and momentary vertical load and wind area as quoted from the Yaesu "
               "operating manuals via search results; the PDFs could not be re-downloaded from the build box (HTTP 500), and each "
               "row's note says so. Verify those against the manual before relying on them. The remaining rows are RigPix, "
               "make and model only.",
    "software": "One project or vendor page per program. Modes are listed only when the fetched page names them; "
                "otherwise they are blank. A few project pages (JTDX, MSHV, HamClock, QSSTV) were unreachable from this box "
                "when checked; see the note column.",
    "amplifier": "RigPix amplifier table: make, model, bands, output where the table states it.",
    "tuner": "RigPix tuner table.",
    "feedline": "Times Microwave (LMR) datasheets and manufacturer catalogs for impedance and attenuation per 100 ft at "
                "30/50/150/450/900 MHz. Types without a datasheet here carry no loss figures.",
    "power": "RigPix power-supply table: continuous current is the first figure the table gives.",
    "interface": "Vendor pages.",
    "accessory": "RigPix microphone, key and CW-gear tables.",
    "mode": "Definitions; the digital modes cite a project page (one cites Wikipedia); classic modes have none.",
}


def sources_md(data):
    from urllib.parse import urlparse
    L = ["# Equipment dictionary: sources and caveats", "",
         "Generated by `tools/build_equipment.py` from the CSV files. Every figure in a CSV came from the source URL on its row; "
         "a blank field means the source did not state it or it could not be verified. Nothing was estimated or filled in from memory.",
         ""]
    for cat, c in data["categories"].items():
        hosts = Counter()
        none = 0
        for e in c["entries"]:
            u = e.get("source_url") or e.get("url")
            if u:
                hosts[urlparse(u).netloc] += 1
            else:
                none += 1
        L += [f"## {cat} ({len(c['entries'])})", "", CAVEATS.get(cat, ""), ""]
        L += ["| host | entries |", "|---|---:|"] + [f"| {h} | {n} |" for h, n in hosts.most_common(12)]
        if none:
            L.append(f"| (no URL: generic class or definition) | {none} |")
        L.append("")
    return "\n".join(L)


def vectors(d):
    """Normative equipment payload vectors: hex of the `x` chunk payload (ext 65) and what a receiver shows."""
    E = equip
    f = lambda cat, name: d.find(cat, name)
    ref = lambda cat, name, **a: E.ref(cat, f(cat, name), a)
    out = []

    def add(name, note, eq, dic=None):
        raw = E.encode(eq)
        back = E.decode(raw)
        assert E.encode(back) == raw, name
        out.append({"name": name, "note": note, "payload_hex": raw.hex(), "bytes": len(raw),
                    "lines": E.lines(back, dic or d),
                    "dict_version": back.dict_version, "dict_id": back.dict_id})

    add("minimal", "One rig by dictionary code: header 2 B + count 1 B + 1 B item header + 1-2 B index.",
        E.Equip([ref("rig", "Icom IC-7300")]))
    add("rig_attrs", "A rig with power and role, a Yagi with elements/height, and a coax with length. Attributes are "
        "class-typed (unsigned/signed/string/list) so a reader can skip ids it does not know.",
        E.Equip([ref("rig", "Icom IC-7300", power_w=100, role=0),
                 ref("antenna", "Yagi-Uda", elements=3, height_dm=120),
                 ref("feedline", "LMR-400", length_dm=300)]))
    add("text_user_custom", "Free text (form 1), a user-table entry (form 2) with attributes, a CUSTOM key/value attribute, "
        "an item note, a title and a layout box.",
        E.Equip([E.text("rig", "Homebrew 40 m SSB transceiver", {"power_w": 5}),
                 E.user_ref("antenna", 0, {"height_dm": 80}),
                 E.Item(**{**ref("software", "WSJT-X", modes=[f("mode", "FT8")]), "note": "v3 beta"}),
                 E.Item(**{**E.text("accessory", "Straight key"), "attrs": {"custom": {"brand": "surplus J-38"}}})],
                title="Field kit", box=(8, 8, 200, 100),
                user_table=[E.Item(cat=E.CAT["antenna"], form=E.FORM_TEXT, text="Inverted-L", attrs={"bands": E.bands_to_mask(["160 m"])})]))
    add("unknown_code", "Codes the receiver's dictionary does not have (index beyond its table, and a list written against "
        "a newer dictionary version). The reader shows 'unknown model #N (dict vV)' and suggests an upgrade.",
        E.Equip([E.ref("rig", 60000), E.ref("software", 9999, {"version": "9.9"})], dict_version=3))
    # an attribute id from a newer registry is skipped by class (ids 40 = unsigned, 41 = string)
    E.ATTRS[40] = ("future_u", E.CLS_U, "", "", 1); E.ATTR_ID["future_u"] = 40
    E.ATTRS[41] = ("future_s", E.CLS_STR, "", "", 1); E.ATTR_ID["future_s"] = 41
    try:
        raw = E.encode(E.Equip([E.ref("rig", f("rig", "Yaesu FT-991A"), {"power_w": 100, "future_u": 7, "future_s": "x"})]))
    finally:
        del E.ATTRS[40], E.ATTRS[41], E.ATTR_ID["future_u"], E.ATTR_ID["future_s"]
    back = E.decode(raw)
    out.append({"name": "future_attributes", "note": "Attribute ids 40 (unsigned) and 41 (string) are not in this registry: they "
                "are parsed by class and ignored, the known attribute still shows.", "payload_hex": raw.hex(), "bytes": len(raw),
                "lines": E.lines(back, d), "dict_version": back.dict_version, "dict_id": back.dict_id})
    add("other_dictionary", "A list that names dictionary id 7 (not installed): codes cannot be trusted, so every code line shows unknown. "
        "Free text still shows.", E.Equip([E.ref("rig", 5), E.text("rig", "Local note")], dict_id=7))
    return out


def vectors_md(vs):
    lines = ["# Equipment payload vectors", "",
             "Generated by `tools/build_equipment.py`. Each payload is the data of an `x` chunk with ext id 65 (SPEC section 29).",
             "`lines` is what a receiver with dictionary id 0, version 1 shows. Hex is lowercase.", ""]
    for v in vs:
        lines += [f"## {v['name']}", "", v["note"], "", f"{v['bytes']} bytes, dictionary v{v['dict_version']}, id {v['dict_id']}.", "",
                  "```", v["payload_hex"], "```", "", "Shown as:", ""] + [f"- {x}" for x in v["lines"]] + [""]
    return "\n".join(lines)


def main():
    data = build()
    check_append_only(data)
    from scribe import format as F  # noqa: F401
    d = equip.Dictionary(data)
    binary = equip.to_binary(d)
    vs = vectors(d)
    vj = json.dumps(vs, indent=2, ensure_ascii=False) + "\n"
    jtxt = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    if "--check" in sys.argv:
        for fn, want in (("equipment-dict-v1.json", jtxt.encode("utf-8")), ("equipment-dict-v1.sbeq", binary),
                         ("SOURCES.md", sources_md(data).encode("utf-8")), ("vectors.json", vj.encode("utf-8")), ("VECTORS.md", vectors_md(vs).encode("utf-8"))):
            if (EQ / fn).read_bytes() != want:
                print(f"{fn} is stale: run tools/build_equipment.py")
                sys.exit(1)
        print("ok:", d.size(), "entries")
        return
    (EQ / "SOURCES.md").write_text(sources_md(data), encoding="utf-8")
    (EQ / "vectors.json").write_text(vj, encoding="utf-8")
    (EQ / "VECTORS.md").write_text(vectors_md(vs), encoding="utf-8")
    (EQ / "equipment-dict-v1.json").write_text(jtxt, encoding="utf-8")
    (EQ / "equipment-dict-v1.sbeq").write_bytes(binary)
    (EQ / "STATS.md").write_text(stats(data, binary), encoding="utf-8")
    print("wrote", d.size(), "entries;", (EQ / "equipment-dict-v1.json").stat().st_size, "bytes JSON;", len(binary), "bytes sbeq")


if __name__ == "__main__":
    main()
