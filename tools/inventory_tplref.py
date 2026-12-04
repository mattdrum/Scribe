"""Inventory shipped extension-67 messages and the files derived from them (ADR 0013 §4.3)."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import compact_slots, keyed_slots, slots, templates, tplref
from scribe.format import R, decode

INVENTORY = ROOT / "spec/library/tplref-inventory.json"
# Shipped messages can also be stored as raw streams in the transport examples.
MESSAGE_PATHS = (
    "samples/**/*.sbrd", "app/web/**/*.sbrd", "scribe/**/*.sbrd",
    "research/**/*.sbrd", "conformance/valid/*.sbrd", "scribe/scribe/transport/data/*.bin",
)
DERIVED = {
    "spec/starter/costs.json": "Per-template sizes and aggregate theme sizes",
    "spec/starter/COSTS.md": "Published cost tables",
    "samples/starter/contact_sheet.png": "Filled and by-reference byte counts on each thumbnail",
    "scribe/SPEC.md": "Section 31 per-template byte costs and average",
    "spec/scribe-1.0.md": "Published section 31 per-template byte costs and average",
    "docs/wiki/Starter-Pack.md": "Published section 31 and wiki theme cost table",
    "docs/review/first-library.md": "Starter example measurements quoted in the library review",
    "docs/adr/0013-template-registry-v1.md": "Historical baseline and worked wire-cost examples",
}


def refs(raw):
    report = []
    doc = decode(raw, report=report, policy="best-effort")
    for chunk, status in report:
        if chunk in {"x", "?"} and status != "ok":
            raise ValueError(f"cannot inventory extension chunks: {status}")
    return [c.data for c in doc if c.type == "x" and c.ext_id == tplref.EXT_ID]


def inventory():
    names = subprocess.check_output(["git", "ls-files", "-z", "--", *MESSAGE_PATHS], cwd=ROOT)
    messages = {}
    for name in names.decode().split("\0"):
        if not name:
            continue
        try:
            payloads = refs((ROOT / name).read_bytes())
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from exc
        if payloads:
            messages[name] = payloads
    vectors = {}
    for path in ("spec/starter/vectors.json", "spec/library/vectors.json"):
        file = ROOT / path
        if file.exists():
            data = json.loads(file.read_text())
            vectors[path] = {
                "tplref": [v["name"] for v in data["tplref"]],
                "slots": [v["slot"] for v in data["slots"]],
            }
    keyed = "spec/library/keyed-wire-vectors.json"
    vectors[keyed] = {"keyed_slots": [v["name"] for v in json.loads((ROOT / keyed).read_text())]}
    compact = "spec/library/compact-vectors.json"
    vectors[compact] = {"compact": [v["name"] for v in json.loads((ROOT / compact).read_text())]}
    short = "spec/library/short-tag-vectors.json"
    vectors[short] = {"short_tags": [v["name"] for v in json.loads((ROOT / short).read_text())]}
    fallback = "spec/library/fallback-vectors.json"
    vectors[fallback] = {"fallback": [v["name"] for v in json.loads((ROOT / fallback).read_text())]}
    aliases = "spec/library/alias-resolution-vectors.json"
    vectors[aliases] = {"alias_resolution": [v["name"] for v in json.loads((ROOT / aliases).read_text())]}
    postcard = "spec/library/style-theme-vector.json"
    vectors[postcard] = {"style_theme": ["style_theme_compose"]}
    quill = "spec/library/quill-vectors.json"
    vectors[quill] = {"quill": [v["name"] for v in json.loads((ROOT / quill).read_text())]}
    for path in DERIVED:
        if not (ROOT / path).is_file():
            raise FileNotFoundError(f"missing derived artifact: {path}")
    return {"messages": sorted(messages), "vectors": vectors, "derived": DERIVED}, messages


def keyed_block(reader):
    fields = keyed_slots.decode(reader)
    if reader.more():
        raise ValueError("trailing bytes after the keyed slot block")
    return fields


def check_reference(raw):
    r = R(raw)
    flags = r.u8()
    if not flags & 8:
        raise ValueError("alpha slot block")
    for mask in (4, 64):
        if flags & mask:
            r.u()
    r.u()  # template id
    for mask in (16, 1):
        if flags & mask:
            r.u()
    if flags & 2:
        count = r.u()
        r.p += 4 * count
    if flags & 32:
        for _ in range(r.u()):
            r.u()
            r.u()
    if flags & 128:
        for _ in range(r.u()):
            r.u()
            size = r.u()
            r.p += size
    return compact_slots.decode_list(r.raw(r.end - r.p))


def migration_errors(contents, messages):
    failures = []
    for path, payloads in messages.items():
        for raw in payloads:
            try:
                check_reference(raw)
            except ValueError as exc:
                failures.append(f"{path}: {exc}")
    registry = json.loads((ROOT / "spec/library/slot-registry-v1.json").read_text())
    slots = {slot["name"]: slot["id"] for slot in registry["slots"]}
    for path, groups in contents["vectors"].items():
        if "fallback" in groups:
            for v in json.loads((ROOT / path).read_text()):
                try:
                    check_reference(bytes.fromhex(v["payload_hex"]))
                except ValueError as exc:
                    failures.append(f"{path}#{v['name']}: {exc}")
        if "alias_resolution" in groups:
            for row in json.loads((ROOT / path).read_text()):
                for form in ("keyed_hex", "explicit_hex"):
                    check_reference(bytes.fromhex(row[form]))
        if "quill" in groups:
            for row in json.loads((ROOT / path).read_text()):
                check_reference(bytes.fromhex(row["hex"]))
        if "style_theme" in groups:
            check_reference(bytes.fromhex(json.loads((ROOT / path).read_text())["payload_hex"]))
        if "tplref" not in groups:
            continue
        data = json.loads((ROOT / path).read_text())
        for v in data["tplref"]:
            try:
                fields = check_reference(bytes.fromhex(v["payload_hex"]))
                if [f.slot_id for f in fields] != sorted(slots[name] for name in v["slots"]):
                    raise ValueError("encoded slot IDs disagree with the vector")
            except ValueError as exc:
                failures.append(f"{path}#{v['name']}: {exc}")
        for v in data["slots"]:
            try:
                fields = keyed_block(R(bytes.fromhex(v["encoded_hex"])))
                if len(fields) != 1 or fields[0].slot_id != slots[v["slot"]]:
                    raise ValueError("encoded slot ID disagrees with the vector")
            except ValueError as exc:
                failures.append(f"{path}#{v['slot']}: {exc}")
    budgets = json.loads((ROOT / "spec/library/alpha-slot-budgets.json").read_text())
    catalog = {t["key"] for t in templates.TEMPLATES.values()}
    if set(budgets) != catalog:
        failures.append("alpha budgets must cover every template in the catalog exactly")
    costs = json.loads((ROOT / "spec/starter/costs.json").read_text())
    costed_messages = set()
    for row in costs["templates"]:
        name = row["key"]
        base = Path("samples/starter/templates") / name
        path = str(base / f"{name}.ref.sbrd")
        costed_messages.add(path)
        payloads = messages.get(path, [])
        if len(payloads) != 1:
            failures.append(f"{path}: expected one reference for the cost table")
            continue
        sizes = {
            "filled": (ROOT / base / f"{name}.sbrd").stat().st_size,
            "ref": (ROOT / path).stat().st_size,
            "slots_only": len(payloads[0]),
        }
        if name not in budgets or len(payloads[0]) > budgets[name]:
            failures.append(f"{path}: {len(payloads[0])} slots-only bytes, alpha ceiling {budgets.get(name)}")
        for column, actual in sizes.items():
            if row[column] != actual:
                failures.append(f"spec/starter/costs.json#{name}.{column}: expected {actual}")
    for name in budgets:
        path = f"samples/starter/templates/{name}/{name}.ref.sbrd"
        if path not in costed_messages:
            failures.append(f"{path}: missing budgeted card")
    for path in set(messages) - costed_messages:
        if path.startswith("samples/starter/templates/"):
            failures.append(f"{path}: missing cost row")
    return failures


def parity_cases(contents, messages):
    """Independent semantic inputs and the pinned bytes the Rust card writer must produce."""
    cases = []
    def primitive(name, values, keyed_hex):
        payload = tplref.encode(tplref.TplRef(5, slots=values))
        return dict(name=name, template=5, slots=values, keyed_hex=keyed_hex, hex=payload.hex())

    for path, payloads in messages.items():
        name = Path(path).name.removesuffix(".ref.sbrd")
        row = templates.get(name)
        values = templates.example(name)
        values.pop("equip", None)
        ref = tplref.TplRef(row["id"], slots=values)
        expected = tplref.encode(ref)
        if payloads != [expected]:
            raise ValueError(f"{path}: shipped payload differs from the reference writer")
        cases.append(dict(name=path, template=row["id"], slots=values, hex=expected.hex()))
    for path, groups in contents["vectors"].items():
        data = json.loads((ROOT / path).read_text())
        if "fallback" in groups:
            for v in data:
                if "author" in v:
                    cases.append(dict(v["author"], name=v["name"], hex=v["payload_hex"]))
            continue
        if "alias_resolution" in groups:
            continue  # exercised by both receiver suites, including the historical alpha form
        if "quill" in groups:
            cases.extend(data)
            continue
        if "style_theme" in groups:
            cases.append(dict(data, hex=data["payload_hex"]))
            continue
        if "short_tags" in groups:
            cases.extend(dict(v, hex=v["payload_hex"]) for v in data)
            continue
        if "compact" in groups:
            continue  # checked by both compact codec vector suites
        if "keyed_slots" in groups:
            for v in data:
                if "slots" in v:
                    cases.append(primitive(v["name"], v["slots"], v["slots_hex"]))
            continue
        for v in data["tplref"]:
            cases.append(dict(v, hex=v["payload_hex"]))
        for v in data["slots"]:
            cases.append(primitive(v["slot"], {v["slot"]: v["value"]}, v["encoded_hex"]))
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in inventory")
    parser.add_argument("--require-keyed", action="store_true", help="report remaining alpha messages")
    parser.add_argument("--parity-cases", action="store_true", help="write semantic inputs for native parity tests")
    args = parser.parse_args()
    contents, messages = inventory()
    rendered = json.dumps(contents, indent=2) + "\n"
    if args.write:
        INVENTORY.write_text(rendered)
    elif rendered != INVENTORY.read_text():
        sys.exit("TPLREF inventory changed. Run tools/inventory_tplref.py --write and review the diff.")
    if args.require_keyed:
        errors = migration_errors(contents, messages)
        if errors:
            sys.exit("\n".join(errors))
    if args.parity_cases:
        print(json.dumps(parity_cases(contents, messages)))
        return
    print(f"Inventory matches {len(messages)} shipped message files.")


if __name__ == "__main__":
    main()
