#!/usr/bin/env python3
"""One-off seeding of spec/equipment/*.csv from RigPix tables, manufacturer data and hand-curated lists.

The CSV files are the source of truth after seeding: ids are frozen (append-only). Re-running this script
never renumbers an existing id (rows are matched on their key columns); it only appends new rows.

    python tools/equipment_seed/seed.py CACHE_DIR

CACHE_DIR holds the RigPix scrape (rp_rows.json, sel.json, rp2_rows.json, pages/).
"""
import csv
import html
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C          # noqa: E402
import handdata as H        # noqa: E402

ROOT = HERE.parents[1]
OUT = ROOT / "spec" / "equipment"
CACHE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/workspace/scribe-equip")
RP = "https://rigpix.com/"

CATS = {  # name: (cat number, key columns, columns)
    "rigs": (1, ("make", "model"), "id make model nickname type bands bands_mask modes modes_mask max_power_w power_note year_intro year_from year_to discontinued sdr note source_name source_url".split()),
    "computers": (2, ("name",), "id name class os cpu_class ram interfaces note source_url".split()),
    "antennas": (3, ("make", "model"), "id make model type family directivity bands max_gain params year note source_url".split()),
    "towers": (4, ("name",), "id name kind face_width_in section_ft std_guyed_height_ft note source_url".split()),
    "rotators": (5, ("make", "model"), "id make model type wind_in_tower wind_outside effective_moment_ftlb vertical_load_kg vertical_momentary_kg mast_od_mm year note source_url".split()),
    "software": (6, ("name",), "id name category modes url url_status note".split()),
    "amplifiers": (7, ("make", "model"), "id make model bands max_output_w year note source_url".split()),
    "tuners": (8, ("make", "model"), "id make model type year note source_url".split()),
    "feedlines": (9, ("name",), "id name kind z_ohm od_in loss_30mhz loss_50mhz loss_150mhz loss_450mhz loss_900mhz note source_url".split()),
    "power": (10, ("make", "model"), "id make model type voltage max_current_a year note source_url".split()),
    "interfaces": (11, ("make", "model"), "id make model kind note source_url".split()),
    "accessories": (12, ("make", "model"), "id make model type year note source_url".split()),
    "modes": (13, ("name",), "id name family source_url".split()),
}

MAKE = {"icom": "Icom", "kenwood": "Kenwood", "yaesu": "Yaesu", "alinco": "Alinco", "aor": "AOR", "tentec": "Ten-Tec",
        "baofeng": "Baofeng", "zastone": "Zastone", "winradio": "WiNRADiO", "drake": "Drake", "jrc": "JRC",
        "elecraft": "Elecraft", "wouxun": "Wouxun", "xiegu": "Xiegu", "anytone": "Anytone", "apachelabs": "Apache Labs",
        "qyt": "QYT", "collins": "Collins", "hilberling": "Hilberling", "flexradio": "FlexRadio", "ee": "Expert Electronics",
        "elad": "Elad", "standard": "Standard", "rfspace": "RFspace"}
TYPE = {"hfandmore": "HF/multiband transceiver", "hf": "HF transceiver", "hftrcvr": "HF transceiver", "trcvrs": "HF transceiver",
        "ht": "handheld", "mobilevuhf": "mobile VHF/UHF", "mobile": "mobile", "basevuhf": "base VHF/UHF", "base": "base",
        "rx": "receiver", "rxbasemobile": "receiver", "rxportable": "portable receiver", "sdr": "SDR", "lora": "LoRa node",
        "conventional": "transceiver", "computer": "computer-controlled receiver"}
FIXES = {"DRplay SRSPdx-R2": "SDRplay RSPdx-R2"}
MULTI = ("Mini SW2016", "HB-1A MKII", "KN-920", "RGO One", "Scooper Airspy")
MAKE_ALIAS = {"AirSpy": "Airspy"}

# priority list: these rigs get the lowest ids (one-byte codes). Patterns on "make model".
PRIORITY = """Icom IC-7300|Icom IC-705|Icom IC-7610|Icom IC-9700|Icom IC-7100|Icom IC-7851|Icom IC-7800|Icom IC-7600|Icom IC-7410|Icom IC-756PROIII|Icom IC-746PRO|Icom IC-706MKIIG|Icom IC-7000|Icom IC-7200|Icom IC-7760|Icom IC-905
Yaesu FT-991A|Yaesu FT-710|Yaesu FTDX-10|Yaesu FTDX-101D|Yaesu FTDX-101MP|Yaesu FTDX-3000|Yaesu FTDX-1200|Yaesu FT-891|Yaesu FT-818ND|Yaesu FT-817ND|Yaesu FT-857D|Yaesu FT-897D|Yaesu FT-450D|Yaesu FT-991$|Yaesu FTDX-5000|Yaesu FT-DX9000|Yaesu FT-1000MP|Yaesu FT-920|Yaesu FT-950
Kenwood TS-890S|Kenwood TS-590SG|Kenwood TS-590S$|Kenwood TS-480SAT|Kenwood TS-480HX|Kenwood TS-2000|Kenwood TS-870S|Kenwood TS-990S|Kenwood TS-570|Kenwood TS-50S|Kenwood TS-440S
Elecraft K4$|Elecraft K4D|Elecraft K4HD|Elecraft K3S|Elecraft K3$|Elecraft KX3|Elecraft KX2|Elecraft KH1|Elecraft K2$|Elecraft K1
FlexRadio Flex-6400$|FlexRadio Flex-6600$|FlexRadio Flex-6700$|FlexRadio Flex-6300|FlexRadio Flex-6500|FlexRadio Flex-6400M|FlexRadio Flex-6600M|FlexRadio Flex-5000|FlexRadio Flex-3000|Apache Labs Anan-7000DLE|Apache Labs Anan-8000DLE|Apache Labs Anan-100D|Apache Labs Anan-200D|Apache Labs Anan-10|Expert Electronics SunSDR2 ?DX|Expert Electronics
Xiegu G90|Xiegu X6100|Xiegu G106|Xiegu G1M|Xiegu X5105|Xiegu X108G|Xiegu X6200|Lab599 TX-500|QRP Labs|Yaesu FT-5DR|Yaesu FT-5D|Yaesu FT-70DR|Yaesu FT-65R|Yaesu FT-60R|Yaesu VX-6R|Yaesu VX-8DR|Yaesu FT-4XR|Yaesu FT-3DR|Yaesu FT-2DR|Yaesu FT-1DR
Icom ID-52A|Icom ID-52E|Icom ID-51A|Icom IC-T70A|Icom IC-V86|Icom IC-F52D|Icom IC-A25|Icom IC-80AD|Icom IC-91AD|Icom IC-E92D|Icom IC-W32A|Icom IC-U82|Icom IC-T10|Icom ID-31A|Icom ID-4100A|Icom ID-5100A|Icom IC-2730A|Icom IC-2820H|Icom IC-2200H|Icom IC-7100
Kenwood TH-D75A|Kenwood TH-D74A|Kenwood TH-D72A|Kenwood TH-D7A|Kenwood TH-F7E|Kenwood TH-K20|Kenwood TH-F6A|Kenwood TM-D710G|Kenwood TM-D710A|Kenwood TM-V71A|Kenwood TM-V7A|Kenwood TM-D700A|Kenwood TM-281A|Kenwood TH-D72E|Kenwood TS-B2000|Kenwood TS-790
Yaesu FTM-500DR|Yaesu FTM-400XDR|Yaesu FTM-300DR|Yaesu FTM-100DR|Yaesu FT-7900R|Yaesu FT-8900R|Yaesu FTM-10R|Yaesu FT-8800R|Yaesu FT-2900R|Yaesu FT-1900R|Yaesu FT-7100M|Yaesu FT-8100R|Yaesu FT-736R|Yaesu FT-847|Yaesu FT-100D
Baofeng UV-5R$|Baofeng UV-5RA|Baofeng UV-5RE|Baofeng BF-F8HP|Baofeng UV-82$|Baofeng UV-82HP|Baofeng UV-9R|Baofeng GT-3|Baofeng UV-B5|Baofeng UV-B6|Baofeng BF-888S|Baofeng UV-5X|Baofeng BF-F9|Baofeng UV-21|Baofeng UV-13|Baofeng UV-17|Baofeng UV-25|Baofeng DM-1701|Baofeng DM-5R|Baofeng DM-1801|Baofeng DM-1702
Anytone AT-D878UV$|Anytone AT-D878UVII|Anytone AT-D578UV|Anytone AT-D868UV|Anytone AT-D868UVE|Anytone AT-D168UV|Anytone AT-779UV|Anytone AT-5888UV|Anytone AT-778UV|Quansheng UV-K5|Quansheng UV-K6|Radioddity|Retevis|TYT|Wouxun KG-UV9D|Wouxun KG-UV8D|Wouxun KG-UV980P|Wouxun KG-UV9K|Wouxun KG-935G
Airspy R2|Airspy Mini|Airspy HF\\+ Discovery|Airspy HF\\+$|SDRplay RSPdx$|SDRplay RSP1A|SDRplay RSPduo|SDRplay RSPdx-R2|SDRplay RSP1B|SDRplay RSP2|KiwiSDR|RX-888|Great Scott Gadgets HackRF One|HackRF One|HackRF Pro|RTL-SDR|LimeSDR|Hardkernel|Elad FDM-S2|Elad FDM-DUO|Elad FDM-S1|Elad FDM-SW2|WiNRADiO WR-G31DDC|WiNRADiO WR-G39DDC|WiNRADiO WR-G305|Perseus|Funcube|FUNcube|Pluto|ADALM|bladeRF|Ettus
Heltec V3|Heltec V4|Heltec V2|RAK|LilyGo|T-Beam|T-Echo|T1000|Station G2|Heltec Mesh|Lab599|Icom IC-R8600|Icom IC-R30|Icom IC-R20|Icom IC-R75|Icom IC-R9500|AOR AR-DV10|AOR AR-5700D|AOR AR-8600|AOR AR-ONE|AOR AR8200|AOR AR-DV1|Alinco DJ-MD5|Alinco DJ-MD40|Alinco DJ-X11|Alinco DR-135|Alinco DR-235|Alinco DX-SR9|Alinco DX-SR8|Alinco DJ-VX|Alinco DJ-G29|Alinco DJ-S|Alinco DJ-A10|Yaesu VR-5000|Yaesu FRG-100|Yaesu FRG-7700|Yaesu FRG-8800|Kenwood R-5000|Kenwood R-2000|Kenwood TS-940S|Kenwood TS-930|Kenwood TS-830S|Kenwood TS-820|Yaesu FT-1000D|Yaesu FT-990|Yaesu FT-757GX|Yaesu FT-767|Yaesu FT-102|Yaesu FT-101|Yaesu FT-902|Yaesu FT-One|Drake TR-7|Drake R-8|Drake TR-4|Drake C-Line|Ten-Tec Orion|Ten-Tec Eagle|Ten-Tec Jupiter|Ten-Tec Omni|Ten-Tec Argonaut|Ten-Tec Century|Ten-Tec Paragon|Ten-Tec Corsair|JRC NRD-545|JRC JST-245|JRC NRD-525|Collins KWM|Collins 75S|Collins 32S|Collins KWM-380|Collins HF-80""".replace("\n", "|").split("|")


def c(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def load_csv(name):
    p = OUT / f"{name}.csv"
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def key(name, row):
    """Identity of an entry: the key columns with case, spaces and punctuation ignored."""
    return "|".join(re.sub(r"[^a-z0-9+]", "", (row.get(k, "") or "").lower()) for k in CATS[name][1])


def write_cat(name, rows):
    """rows: list of dicts without id, in the order ids should be given to NEW entries."""
    num, keys, cols = CATS[name]
    old = load_csv(name)
    known = {key(name, r): r for r in old}
    out = list(old)
    nxt = max([int(r["id"]) for r in old] + [-1]) + 1
    seen = set(known)
    for r in rows:
        k = key(name, r)
        if k in seen:
            continue
        seen.add(k)
        r = dict(r)
        r["id"] = nxt
        nxt += 1
        out.append(r)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in out:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})
    print(f"{name}: {len(out)} entries ({len(out) - len(old)} new)")
    return out


def clean_model(m):
    m = FIXES.get(m, m)
    nick = ""
    q = re.search(r'"([^"]+)"', m)
    if q:
        nick = q.group(1)
        m = re.sub(r'\s*"[^"]+"', "", m).strip()
    by = re.search(r"\s*\(By ([^)]+)\)", m)
    byname = ""
    if by:
        byname = by.group(1)
        m = m.replace(by.group(0), "").strip()
    return m, nick, byname


def produced(path):
    if not path.exists():
        return "", "", False
    t = c(open(path, encoding="latin1").read())
    m = re.search(r"Manufactured:(.{0,100}?)(?:Additional info|Related documents|$)", t)
    return C.years(m.group(1)) if m else ("", "", False)


def rigs():
    sel = json.load(open(CACHE / "sel_url.json" if (CACHE / "sel_url.json").exists() else CACHE / "sel.json"))
    rows = []
    for r in sel:
        src = r["src"]
        model, nick, byname = clean_model(r["model"])
        if src in MAKE:
            make = MAKE[src]
        else:
            parts = model.split(" ", 1)
            if byname and src == "rfboards":
                make, model = byname, model
            elif model.startswith(MULTI):
                make, model = "Generic", model
            else:
                make, model = parts[0], (parts[1] if len(parts) > 1 else "")
            make = MAKE_ALIAS.get(make, make)
            if make == "LimeSDR":
                make, model = "Lime Microsystems", "LimeSDR " + model if model else "LimeSDR"
            if make == "LimeSDR" or model == "" and make:
                pass
            if model.startswith("SRSPdx"):
                make, model = "SDRplay", "RSPdx-R2"
        if not model:
            continue
        if make.lower() == "heltec":
            pass
        yf, yt, disc = produced(CACHE / "pages" / (src + "__" + r["href"]))
        yi = r["year"] if re.match(r"^\d{4}$", r["year"]) else ""
        pw = C.power_w(r["power"])
        rows.append(dict(
            make=make, model=model, nickname=nick, type=TYPE.get(r["sec"], r["sectitle"].lower()),
            bands=r["bands"], bands_mask=C.bands_mask(r["bands"]), modes=r["modes"], modes_mask=C.modes_mask(r["modes"]),
            max_power_w="" if pw is None else pw, power_note=r["power"] if pw is None or "/" in r["power"] else "",
            year_intro=yi, year_from=yf or yi, year_to=yt, discontinued="yes" if disc else "",
            sdr="yes" if re.search(r"\bSDR\b", r["note"] + " " + r["sectitle"] + " " + TYPE.get(r["sec"], "")) else "",
            note=r["note"], source_name="RigPix", source_url=RP + src + "/" + r["href"]))
    for mk, md, ty, bd, mo, pw, yf, url, note in H.EXTRA_RIGS:
        rows.append(dict(make=mk, model=md, nickname="", type=ty, bands=bd, bands_mask=C.bands_mask(bd), modes=mo,
                         modes_mask=C.modes_mask(mo), max_power_w=pw, power_note="", year_intro="", year_from=yf,
                         year_to="", discontinued="", sdr="yes" if "SDR" in ty else "", note=note,
                         source_name="manufacturer/vendor page", source_url=url))
    # priority ordering for new ids
    def rank(r):
        s = f"{r['make']} {r['model']}"
        for i, p in enumerate(PRIORITY):
            if p and re.match(p, s, re.I):
                return (0, i, s)
        return (1, 0, s.lower())
    rows.sort(key=rank)
    return rows


def rp2_rows():
    return json.load(open(CACHE / "rp2_rows.json"))


def year_ok(y, lo=0):
    return bool(re.match(r"^\d{4}$", y)) and int(y) >= lo or bool(re.match(r"^\d{3}x$", y)) and int(y[:3] + "9") >= lo


def other_categories():
    o = rp2_rows()
    out = {}
    # amplifiers
    amp_brands = ("Ameritron", "Acom", "SPE", "Mirage", "Tokyo Hy-Power", "Icom", "Yaesu", "Kenwood", "Ten-Tec", "Henry Radio",
                  "Command Technologies", "OM Power", "DanAmps", "Linear Amp UK", "RM Italy", "Heathkit", "Drake", "Dentron",
                  "Daiwa", "Palomar", "Amplitec", "Expert", "Elecraft", "Alpha")
    amps = []
    for r in o["poweramps"]:
        if not r["brand"].startswith(amp_brands) or not year_ok(r["Year"], 1960):
            continue
        amps.append(dict(make=re.sub(r" \(.*", "", r["brand"]), model=r["Model"], bands=r["Band/QRG"],
                         max_output_w=C.power_w(r["Max O/P"]) or "", year=r["Year"] if r["Year"][:4].isdigit() else "",
                         note=r["Quicknote"], source_url=RP + "poweramps/" + (r["href"] or "poweramps.htm")))
    out["amplifiers"] = amps
    # tuners
    tun = []
    for r in o["accessories"]:
        if re.search(r"antenna tuner|antenna coupler|ATU", r["Type"], re.I) and not re.search(r"cable|bracket|case", r["Type"], re.I):
            tun.append(dict(make=re.sub(r" \(.*", "", r["brand"]).split("/")[0].strip(), model=r["Model"], type=r["Type"],
                            year=r["Year"] if r["Year"][:4].isdigit() else "", note=r["Quicknote"],
                            source_url=RP + "accessories/" + (r["href"] or "accessories.htm")))
    out["tuners"] = tun
    # power supplies
    psu_brands = ("Astron", "Samlex", "Powerwerx", "MFJ", "Diamond", "Alinco", "Daiwa", "RigExpert", "Icom", "Kenwood", "Yaesu", "Mercury")
    pw = []
    for r in o["psu"]:
        if not r["brand"].startswith(psu_brands) or (re.match(r"^\d{4}$", r["Year"]) and int(r["Year"]) < 1990):
            continue
        a = re.search(r"([\d.]+)\s*A", r["Max current"])
        pw.append(dict(make=re.sub(r" \(.*", "", r["brand"]).replace(" / Inoue", "").replace(" / Trio", "").replace("/Trio", ""),
                       model=r["Model"], type=r["Type"], voltage=r["Voltage"], max_current_a=a.group(1) if a else "",
                       year=r["Year"] if r["Year"][:4].isdigit() else "", note=r["Quicknote"],
                       source_url=RP + "psu/" + (r["href"] or "psu.htm")))
    out["power"] = pw
    # antennas (commercial)
    ant_brands = ("Hy-Gain", "Cushcraft", "Diamond", "Comet", "M2", "Mosley", "Hustler", "Butternut", "Arrow Antenna", "Wellbrook",
                  "Force 12", "OptiBeam", "Telrex", "KLM", "GAP", "Create", "MFJ")
    an = []
    for r in o["antennas"]:
        if not r["brand"].startswith(ant_brands) or r["Model"].strip() in ("", "-", "?"):
            continue
        if r["brand"].startswith("MFJ") and not year_ok(r["Year"], 1995):
            continue
        g = r["Max gain"]
        an.append(dict(make=re.sub(r" - .*| \(.*", "", r["brand"]), model=r["Model"], type=r["Type"], family="", directivity="",
                       bands=r["Band(s) or frequency range"], max_gain="" if g.strip() in ("", "?", "-") or g.startswith(("?", "-")) else g,
                       params="", year=r["Year"] if r["Year"][:4].isdigit() else "", note=r["Quicknote"],
                       source_url=RP + "antennas/" + (r["href"] or "antennas.htm")))
    # taxonomy first (generic types)
    gen = [dict(make="", model=n, type="type", family=f, directivity=d, bands="", max_gain="", params=p, year="", note=nt,
                source_url="") for n, f, d, p, nt in H.ANTENNA_TYPES]
    out["antennas"] = gen + an
    # rotators
    rot = [dict(make=mk, model=md, type=ty, wind_in_tower=wi, wind_outside=wo, effective_moment_ftlb=em, vertical_load_kg=vl,
                vertical_momentary_kg=vm, mast_od_mm=mo, year="", note=nt, source_url=u)
           for mk, md, ty, wi, wo, em, vl, vm, mo, u, nt in H.ROTATORS_SRC]
    rot_brands = ("Yaesu", "Create", "M2", "Kenpro", "Daiwa", "Emotator", "CDE", "Hy-Gain", "SPID", "Sky King")
    for r in o["rotators"]:
        if not r["brand"].startswith(rot_brands):
            continue
        v = re.match(r"(\d+)\s*Kg", r["Max vertical load"])
        rot.append(dict(make=re.sub(r" \(.*| - .*", "", r["brand"]), model=r["Model"], type=r["Type"], wind_in_tower="", wind_outside="",
                        effective_moment_ftlb="", vertical_load_kg=v.group(1) if v else "", vertical_momentary_kg="", mast_od_mm="",
                        year=r["Year"] if r["Year"][:4].isdigit() else "", note=r["Quicknote"],
                        source_url=RP + "rotators/" + (r["href"] or "rotators.htm")))
    out["rotators"] = rot
    # accessories: microphones and keys with a documented page
    acc = []
    for r in o["microphones"]:
        if r["brand"].startswith(("Icom", "Yaesu", "Kenwood", "Alinco", "INRAD", "Astatic", "Electro-Voice")) and r["href"] and year_ok(r["Year"], 1985):
            acc.append(dict(make=re.sub(r"/Trio| \(.*", "", r["brand"]), model=r["Model"], type=r["Type"],
                            year=r["Year"] if r["Year"][:4].isdigit() else "", note=r["Quicknote"], source_url=RP + "microphones/" + r["href"]))
    for r in o["cwgear"]:
        if r["brand"].startswith(("Bencher", "Vibroplex")):
            acc.append(dict(make=r["brand"], model=r["Model"], type=r["Type"], year=r["Year"] if r["Year"][:4].isdigit() else "",
                            note=r["Quicknote"], source_url=RP + "cwgear/" + (r["href"] or "cwgear.htm")))
    out["accessories"] = acc
    return out


def hand():
    out = {}
    out["computers"] = [dict(name=n, **{"class": cl}, os=os_, cpu_class=cpu, ram=ram, interfaces=ifs, note=nt, source_url=u)
                        for n, cl, os_, cpu, ram, ifs, u, nt in H.COMPUTERS]
    out["towers"] = [dict(name=n, kind=k, face_width_in=fw, section_ft=sf, std_guyed_height_ft=sh, note=nt, source_url=u)
                     for n, k, fw, sf, sh, u, nt in H.TOWERS]
    fl = []
    for n, kind, z, od, loss, u, nt in H.FEEDLINES:
        d = dict(name=n, kind=kind, z_ohm=z, od_in=od, note=nt, source_url=u)
        for k, v in zip(("loss_30mhz", "loss_50mhz", "loss_150mhz", "loss_450mhz", "loss_900mhz"), loss or ("",) * 5):
            d[k] = v
        fl.append(d)
    out["feedlines"] = fl
    out["interfaces"] = [dict(make=mk, model=md, kind=k, note=nt, source_url=u) for mk, md, k, u, nt in H.INTERFACES]
    out["modes"] = [dict(name=n, family=f, source_url=u) for n, f, u in H.MODES]
    out["software"] = [dict(name=n, category=cat, modes=m, url=u, url_status="", note="") for n, cat, u, m in H.SOFTWARE]
    return out


if __name__ == "__main__":
    write_cat("rigs", rigs())
    for k, v in {**other_categories(), **hand()}.items():
        write_cat(k, v)
