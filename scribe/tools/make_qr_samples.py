"""Render samples/qr/*: QR codes of SCRIBE samples at every ECC level, a multi-QR sequence, a QSL card carrying the
rig-schematic QR, and qr_results.json/.md (version per ECC level, verified by scanning each PNG back)."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scribe import qr as Q, format as F                      # noqa: E402
from scribe.render import render_png                         # noqa: E402

OUT = ROOT / "samples" / "qr"
OUT.mkdir(parents=True, exist_ok=True)

SAMPLES = [
    ("qsl_template", "QSL template", "samples/qsl_template.sbrd"),
    ("qsl_card", "QSL card (full)", "samples/qsl.sbrd"),
    ("qrp_schematic", "QRP TX schematic (netlist)", "samples/schematic/qrp_tx_schem_netlist.sbrd"),
    ("qrp_schematic_wires", "QRP TX schematic (with wires)", "samples/schematic/qrp_tx_schem_wires.sbrd"),
    ("ham_map", "Ham map (AEQD, FN42ab)", "samples/p3/ham.sbrd"),
    ("tree_animation", "3D tree animation", "samples/p2/tree3d.sbrd"),
    ("xmas_tree_audio", "Tree + Jingle Bells (picture, animation, audio)", "samples/xmas.sbrd"),
    ("sar_map", "SAR map with 540-fix track", "samples/p3/sar.sbrd"),
]


def font(size, bold=False):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""),):
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def scan_back(images, original):
    got, _ = Q.decode_images(images)
    return got == F.as_file(original)


def main():
    res = {}
    for key, title, rel in SAMPLES:
        data = (ROOT / rel).read_bytes()
        fdata = F.as_file(data)
        row = {"title": title, "file": rel, "bytes_file_form": len(fdata), "bytes_stream_form": len(F.as_stream(data)), "ecc": {}}
        tiles = []
        for e in Q.ECC_LEVELS:
            try:
                codes, notes = Q.export(fdata, e)
            except Q.QrTooBig as ex:
                row["ecc"][e] = {"version": None, "codes": None, "note": str(ex)}
                continue
            ims = [Q.to_image(c, scale=6) for c in codes]
            ok = scan_back(ims, data)
            row["ecc"][e] = {"version": [c.version for c in codes] if len(codes) > 1 else codes[0].version,
                             "codes": len(codes), "modules": [4 * c.version + 17 for c in codes], "scan_roundtrip": ok}
            if len(codes) == 1:
                tiles.append((e, codes[0], ims[0]))
            else:
                for i, im in enumerate(ims):
                    im.save(OUT / f"{key}_{e}-{i + 1}of{len(ims)}.png")
            if e == "M":
                if len(codes) == 1:
                    ims[0].save(OUT / f"{key}_M.png")
        # ECC comparison strip (single-code levels only), same pixel scale so the growth is visible
        if tiles:
            sc = 4
            ims = [Q.to_image(c, scale=sc, border=4) for _, c, _ in tiles]
            gap, top = 16, 30
            W = sum(i.width for i in ims) + gap * (len(ims) + 1)
            H = max(i.height for i in ims) + top + 40
            sheet = Image.new("RGB", (W, H), "white")
            d = ImageDraw.Draw(sheet)
            x = gap
            for (e, c, _), im in zip(tiles, ims):
                sheet.paste(im, (x, top))
                d.text((x + 4, 6), f"ECC {e}: v{c.version}", fill="black", font=font(15, True))
                d.text((x + 4, top + im.height + 6), f"{4 * c.version + 17}x{4 * c.version + 17} modules", fill="#444", font=font(12))
                x += im.width + gap
            d.text((gap, H - 22), f"{title}: {len(fdata)} B (file form)", fill="#222", font=font(12))
            sheet.save(OUT / f"{key}_ecc_levels.png")
        res[key] = row
    # ---------------- the QSL card carrying the rig schematic QR
    card_png = OUT / "_card_art.png"
    render_png(F.decode((ROOT / "samples/qsl.sbrd").read_bytes()), str(card_png), size=(1024, 819))
    print("art", Image.open(card_png).size)
    art = Image.open(card_png).convert("RGB")
    rig = (ROOT / "samples/schematic/qrp_tx_schem_netlist.sbrd").read_bytes()
    code, = Q.export(rig, "Q")[0]
    qim = Q.to_image(code, scale=4, border=4)
    band = qim.height + 50
    card = Image.new("RGB", (art.width, art.height + band), "white")
    card.paste(art, (0, 0))
    d = ImageDraw.Draw(card)
    y0 = art.height
    d.rectangle([0, y0, art.width, y0 + band], fill="#f4f1ea")
    qy = y0 + (band - qim.height) // 2
    card.paste(qim, (30, qy))
    tx = 50 + qim.width
    d.text((tx, y0 + 40), "My QRP rig, in the QR code", fill="#1b1b3a", font=font(28, True))
    lines = [f"Scan it: the code holds the complete schematic",
             f"as a {len(F.as_file(rig))} byte SCRIBE file (QR v{code.version}, ECC Q).",
             "",
             "scribe qr-decode photo.png rig.sbrd",
             "scribe render rig.sbrd rig.png",
             "",
             "Any SCRIBE receiver draws it at any size.",
             "No internet needed."]
    for i, t in enumerate(lines):
        d.text((tx, y0 + 92 + i * 27), t, fill="#333" if not t.startswith("scribe") else "#7a2a00", font=font(18))
    card.save(OUT / "qsl_card_with_rig_qr.png")
    card_png.unlink()
    ok = scan_back([Image.open(OUT / "qsl_card_with_rig_qr.png")], rig)      # scan the card itself (QR is a small part of the photo)
    res["_card_scan_from_composite"] = ok
    (OUT / "qr_results.json").write_text(json.dumps(res, indent=1))
    # markdown table
    L = ["| Sample | file form | ECC L | ECC M | ECC Q | ECC H | scan round trip |", "|---|---|---|---|---|---|---|"]
    for key, r in res.items():
        if key.startswith("_"):
            continue
        cells = []
        for e in Q.ECC_LEVELS:
            c = r["ecc"][e]
            if c["codes"] is None:
                cells.append("does not fit")
            elif c["codes"] == 1:
                cells.append(f"v{c['version']}")
            else:
                cells.append(f"{c['codes']} codes (v{', v'.join(map(str, c['version']))})")
        allok = all(c.get("scan_roundtrip") for c in r["ecc"].values() if c["codes"])
        L.append(f"| {r['title']} | {r['bytes_file_form']} B | " + " | ".join(cells) + f" | {'all OK' if allok else 'FAIL'} |")
    (OUT / "qr_results.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    print("card scan:", ok)


if __name__ == "__main__":
    main()
