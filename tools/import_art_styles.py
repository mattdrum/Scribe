"""Import the approved ADR 0055 drawings and their local TEXT substitution maps."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from scribe.format import decode


SOURCE = Path("/workspace/scribe-art-studio/SCRIBE_Art_Studio/returns")
LIBRARY = Path(__file__).resolve().parents[1] / "spec/library/art-styles"
STYLES = """
01 02 06 09 14 17 20 21 29 computer-terminal classic-pc dot-matrix modern-sdr
vintage-pickup classic-cruiser island-dxpedition pota-activation sota-summit
boatanchor-shack yagi-sunset field-day-ops eme-moonbounce maritime-mobile veteran-radio
sstv-testcard sstv-smpte sstv-world-dx sstv-iss-ariss sstv-reticle sstv-station-info
christmas-shack new-years-dx july-fourth thanksgiving-harvest halloween-cw easter-spring
memorial-day urban-rooftop highway-mobile green-pcb
""".split()
TEMPLATES = {"cq": 40, "exchange": 46, "closing": 51, "qsl": 27, "station": 215}
FIELD = re.compile(r"\{(\w+)(?:\[(\d+)\])?\}")
# Split the template before substitution so punctuation in supplied values survives.
SLASH = re.compile(r"(?:(?<!\S)|(?<=\}))/(?=\{|\s|$)")
INLINE_CONNECTOR = re.compile(
    r"(\s*(?:&|(?<![\w{-])(?:DE|TO)\b(?!\}):?|(?:(?<!\S)|(?<=\}))[|:-](?=\{|\s|$))\s*)",
    re.I,
)
DISPLAY_FIELD = re.compile(
    r"\(\{\w+\}\)|\{\w+(?:\[\d+\])?\}(?: (?:MHz|UTC|dB|W)\b)?", re.I
)


def render_template(template_str, slots_dict):
    """Omit empty optional components, including their labels, units and separators."""
    def value(match):
        slot, index = match.groups()
        raw = slots_dict.get(slot)
        if slot == "ant" and raw is None:
            raw = slots_dict.get("antenna")
        result = "" if raw is None else str(raw).strip()
        if index is not None:
            start = int(index)
            return result[start:start + 1]
        return result

    if FIELD.search(template_str) and not any(value(m) for m in FIELD.finditer(template_str)):
        return ""

    def with_units(match):
        token = FIELD.search(match[0])
        supplied = value(token)
        return match[0].replace(token[0], supplied) if supplied else ""

    groups = []
    for group in template_str.split("·"):
        terms = []
        for term in SLASH.split(group):
            parts = INLINE_CONNECTOR.split(term)
            pieces = [
                DISPLAY_FIELD.sub(with_units, part).strip()
                if not FIELD.search(part) or any(value(m) for m in FIELD.finditer(part))
                else ""
                for part in parts[::2]
            ]
            rendered = []
            for index, piece in enumerate(pieces):
                if not piece:
                    continue
                if rendered:
                    rendered.append(parts[2 * index - 1] if pieces[index - 1] else " ")
                rendered.append(piece)
            if rendered:
                terms.append("".join(rendered))
        if terms:
            groups.append(" / ".join(terms))
    return " · ".join(groups)


# Whole phrases take precedence over tokens inside them (e.g. a band in an antenna name).
PHRASES = {
    "call": ["K2XYZ/MM", "K2XYZ/M", "K2XYZ"],
    "their_call": ["W1AW"],
    "grid": ["FN31PR", "FN31"],
    "their_grid": ["IO91"],
    "name": ["DEMO STATION", "DEMO", "SUMMIT PORTABLE STATION", "COASTAL PORTABLE BEACON",
             "VALVE BENCH STATION"],
    "qth": ["DEMO SUMMIT", "CAPE HEADLAND", "DEMO BENCH", "RIDGE FIELD",
            "BACKCOUNTRY PORTABLE", "Backcountry"],
    "park": ["US-0000"],
    "summit": ["W0X/XX-000"],
    "rig": ["QRP FIELD TRANSCEIVER", "QRP FIELD RIG", "QRP COASTAL TRANSCEIVER",
            "HF TUBE TRANSCEIVER", "HF TRANSCEIVER", "SAT RIG", "IC-9700", "TUBE TX",
            "HF SDR", "FIELD SET", "FIELD HF"],
    "ant": ["EFHW ON CARBON MAST", "TELESCOPING FIELD WHIP", "FIELD WHIP", "VERTICAL ON SEAWALL MAST",
            "40/20m DIPOLE", "20m DIPOLE", "DIPOLE", "CROSS-YAGI", "HF BEAM", "3M DISH",
            "HF BACKSTAY", "WHIP", "3-EL YAGI"],
    "battery": ["LiFePO4 Portable", "LiFePO4", "BATTERY", "BATT"],
    "qsl_via": ["DIRECT / LOTW", "BUREAU / LOTW"],
    "category": ["2A"],
    "sota_pts": ["10 PTS"],
    "mode": ["USB", "LSB", "AM", "CW", "SSB", "JT65C"],
    "greeting": ["BEST REGARDS & 73", "BEST REGARDS", "73 & GL", "73 · GL", "73",
                 "MERRY CHRISTMAS", "MERRY XMAS", "HAPPY NEW YEAR", "HAPPY NY", "HAPPY 4TH OF JULY",
                 "HAPPY 4TH", "HAPPY THANKSGIVING", "HAPPY TG", "HAPPY HALLOWEEN", "HAPPY HW",
                 "HAPPY EASTER", "IN HONOR", "REMEMBER & HONOR", "SEASON'S GREETINGS"],
    "message": ["TNX QSO", "TNX FER QSO", "PSE QSL / TNX", "RO · RRR"],
    "serial_s": ["001"],
    "qrp": ["QRP"],
    "tagline": ["AD ASTRA · ORBITAL NET"],
}
FIXTURE_SLOTS = {
    "my_call": "call", "own_call": "call", "call": "call", "alt_call": "call",
    "other": "their_call", "other_call": "their_call", "dx_call": "their_call",
    "station": "name", "station_name": "name", "grid": "grid", "band": "band",
    "mode": "mode", "park": "park", "summit": "summit", "event": "event",
    "ocean": "qth", "position": "latlon",
}
# Composite fixture keys (freq_mode, rig_power, date_utc, rst) must be split
# into their constituent slots, even when both reports have the same value.
PATTERNS = [
    (r"TUBE(?= · \d)|HF(?= · \d| (?:CW )?\d+W|$)", "{rig}"),
    (r"\d{1,2} [A-Z]{3,9} 20\d\d", "{date}"),
    (r"\d\d:\d\d", "{utc}"),
    (r"\d{1,4}\.\d{3,4}|1296(?= MHz)", "{freq}"),
    (r"\d+(?:CM|M)", "{band}"),
    (r"\d+\s*W", "{power} W"),
    (r"5\d\d?\s*/\s*5\d\d?", "{rst_s} / {rst_r}"),
    (r"59(?:5|9)?", "{rst_s}"),
    (r"57", "{rst_r}"),
    (r"-18 dB", "{snr_s} dB"),
    (r"-19 dB", "{snr_r} dB"),
    (r"202[67]", "{year}"),
]


def make_substitution(master, slug):
    literals = {text: "{" + slot + "}" for slot, texts in PHRASES.items() for text in texts}
    fixture = master.get("fixture", master.get("fixtures", {}))
    if isinstance(fixture, dict):
        for key, slot in FIXTURE_SLOTS.items():
            if fixture.get(key):
                literals[fixture[key]] = "{" + slot + "}"
    if slug.startswith("sstv-"):
        literals["SCRIBE"] = "{mode}"
    literals["QTH: DEMO STATION"] = "QTH: {qth}"
    # Match against the original text only. Inserted slot names are never re-scanned.
    rules = [(re.escape(s), literals[s]) for s in sorted(literals, key=len, reverse=True)]
    rules.extend(PATTERNS)
    regex = re.compile(r"(?<!\w)(?:" + "|".join(f"({p})" for p, _ in rules) + r")(?!\w)", re.I)

    def substitute(text):
        return regex.sub(lambda m: rules[m.lastindex - 1][1], text)
    return substitute


def field_entries(data, slug, view, substitute):
    report = []
    doc = decode(data, report=report)
    if doc.warnings or not report or any(status != "ok" for _, status in report):
        raise ValueError(f"{slug}/{view}: {doc.warnings}, {report}")
    entries = []
    for ci, chunk in enumerate(doc):
        texts = [(oi, op[-1]) for oi, op in enumerate(chunk.ops) if op[0] == "TEXT"]
        glyphs = {}
        # Orbital Patch places the callsign on five separate rotated glyphs.
        # Its full-length signature is independently mapped below the badge.
        if slug == "29" and view.startswith("station-") and texts:
            if "".join(s for _, s in texts[:5]) != "K2XYZ":
                raise ValueError(f"Unexpected station badge in {view}")
            glyphs = {oi: f"{{call[{i}]}}" for i, (oi, _) in enumerate(texts[:5])}
        for oi, text in texts:
            template = glyphs.get(oi, substitute(text))
            if template != text:
                entries.append(dict(chunk_index=ci, op_index=oi, demo_text=text,
                                    template=template, slots=list(dict.fromkeys(
                                        m[1] for m in FIELD.finditer(template)))))
    return entries


def json_bytes(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()


def describe(path, data):
    return dict(path=path, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def generate(source):
    files = {}
    styles = []
    for k, slug in enumerate(STYLES):
        directory = source / (slug if slug.isdigit() else f"custom-{slug}")
        master_file = directory / "master.json"
        master = json.loads(master_file.read_bytes()) if master_file.exists() else {}
        substitute = make_substitution(master, slug)
        views = []
        maps = {}
        landscape = 32 + 2 * k
        expected = {f"{stage}-{side}" for stage in TEMPLATES for side in "LP"}
        if slug not in ("01", "21", "dot-matrix"):
            expected.add("cq-L-animated")
        if slug == "computer-terminal":
            expected.add("closing-L-animated")
        if slug == "july-fourth":
            expected.add("cq-L-twilight-animated")
        assets = sorted((directory / "cards").glob("*.sbrd"))
        difference = expected.symmetric_difference(p.stem for p in assets)
        if difference:
            raise ValueError(f"{slug}: unexpected or missing views {sorted(difference)}")
        for asset in assets:
            view = asset.stem
            path = f"{slug}/{asset.name}"
            data = files[path] = asset.read_bytes()
            maps[view] = field_entries(data, slug, view, substitute)
            stage, side, *switches = view.split("-")
            views.append(dict(name=view, **describe(path, data), template_id=TEMPLATES[stage],
                              style_id=landscape + (side == "P"),
                              orientation="landscape" if side == "L" else "portrait",
                              animated="animated" in switches, art_variant=int("twilight" in switches)))

        path = f"{slug}/field-map.json"
        files[path] = json_bytes(dict(slug=slug, empty_rule="omit", views=maps))
        category = master.get("category") or master.get("catalog", {}).get("section")
        styles.append(dict(index=k, slug=slug, name=master.get("title") or master.get("name") or (
                               "Green PCB" if slug == "green-pcb" else slug.replace("-", " ").title()),
                           category=category or ("SSTV" if slug.startswith("sstv-") else "Custom"),
                           landscape_style_id=landscape, portrait_style_id=landscape + 1,
                           has_animation=any(v["animated"] for v in views),
                           field_map=describe(path, files[path]), views=views))
    files["catalog-v1.json"] = json_bytes(dict(format="scribe-art-style-library", version=1,
                                               lib_version=2, style_count=len(styles), styles=styles,
                                               asset_count=sum(len(s["views"]) for s in styles)))
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE, help="Art Studio returns directory")
    parser.add_argument("--check", action="store_true", help="verify without writing files")
    args = parser.parse_args()
    files = generate(args.source)
    extra = {p.relative_to(LIBRARY).as_posix() for p in LIBRARY.rglob("*") if p.is_file()} - files.keys()
    if extra:
        parser.exit(1, f"Unexpected library files: {sorted(extra)}\n")
    for name, data in files.items():
        dest = LIBRARY / name
        if dest.is_file() and dest.read_bytes() == data:
            continue
        if args.check:
            parser.exit(1, f"Missing or stale: {dest}\n")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)


if __name__ == "__main__":
    main()
