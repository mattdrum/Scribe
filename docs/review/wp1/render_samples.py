"""WP1 only: render layout studies with existing draw ops, not provisional IDs."""
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
from scribe.builder import Builder
from scribe import format as fmt
from scribe.render import render_png

OUT = Path(__file__).resolve().parent
titles = {
    "bureau": ("Bureau QSL", "QSL-N01 / bureau-std-L"),
    "sstv": ("SSTV Picture QSL", "QSL-N42 / sstv-qsl"),
    "station": ("Station Compact", "STATION / station-compact / G42"),
    "schedule": ("Net Schedule Board", "Template 104 / NET schedule-board-L / G42"),
}
palettes = {
    "dark": ("#102126", "#1e353a", "#f3f6ed", "#70d8b3", "#ffcf83"),
    "light": ("#f3f4e9", "#dae9e2", "#18363a", "#20614e", "#814b14"),
}


def make(which, palette):
    bg, panel, fg, accent, muted = palette
    h = 512 if which == "sstv" else 408
    b = Builder(640, h, bg=bg)

    def label(x, y, msg, sz, color=fg):
        b.text(x, y, msg, size=sz, tcolor=color)

    def rule(y, x=36, end=604):
        b.line(x, y, end, y, stroke=accent, width=2)

    label(36, 48, "SCRIBE / WP1 LAYOUT STUDY", 17, accent)
    rule(62)
    label(36, 111, titles[which][0], 36)
    if which == "bureau":
        label(430, 105, "TO KA0XTT", 21, accent)
        label(36, 158, "WA4XAB", 43)
        label(40, 190, "RIVERBEND CLUB  /  TWO-WAY CONTACT", 16, muted)
        b.rect(36, 222, 568, 85, r=10, fill=panel, stroke=None)
        label(52, 250, "06 DEC 2026    14:30 UTC    20 M / CW", 17)
        label(52, 285, "14.032 MHz     SENT 579     RCVD 599", 17)
        label(36, 342, "TNX QSL / BUREAU", 19, accent)
    elif which == "sstv":
        b.rect(35, 132, 570, 238, r=12, fill=panel, stroke=None)
        b.circle(502, 190, 25, fill=muted, stroke=None)
        b.polygon([(48, 343), (160, 225), (233, 293), (328, 192),
                   (482, 319), (535, 255), (592, 344)], fill=accent, stroke=None)
        b.polygon([(48, 355), (192, 323), (310, 353), (440, 299),
                   (592, 350), (592, 361), (48, 361)], fill=bg, stroke=None)
        label(36, 414, "WA4XAB  >  KA0XTT", 26)
        label(36, 447, "ROBOT 36 / RSV 545 SENT / 545 RCVD", 17, accent)
        label(36, 478, "06 DEC 2026 / 14:30 UTC / 14.230 MHz", 17, muted)
    elif which == "station":
        label(36, 176, "W1QTH", 54, accent)
        label(36, 208, "RIVERBEND FIELD STATION", 20, muted)
        rule(226)
        for y, key, val in [(268, "OPERATOR", "Riverbend Team"),
                            (312, "RIG / POWER", "Portable HF / 5 W"),
                            (356, "ANTENNA", "Linked dipole")]:
            label(36, y, key, 17, accent)
            label(254, y, val, 21)
    else:
        label(36, 145, "RIVERBEND AMATEUR NETS", 19, muted)
        for i, (day, zulu, band, name) in enumerate([
            ("MON", "23:00Z", "2 M", "Check-in"),
            ("WED", "01:00Z", "40 M", "Traffic practice"),
            ("SAT", "15:00Z", "70 CM", "Equipment roundtable"),
        ]):
            y = 166 + 60 * i
            b.rect(36, y, 568, 49, r=7, fill=panel, stroke=None)
            label(48, y + 32, day, 17, accent)
            label(125, y + 32, zulu, 17)
            label(235, y + 32, band, 17)
            label(328, y + 32, name, 19)
        label(36, 385, "FICTIONAL SCHEDULE / WA4XAB", 15, muted)
    return fmt.encode(b.build())


def run():
    sheet = Image.new("RGB", (1340, 1685), "#0d181b")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf", 22)
    doc = ["# WP1 sample sheet", "", "![Four WP1 styles in dark and light](sample-sheet.png)", "",
           "Offline design studies, not assigned styles or conformance goldens. Each image is rendered from its linked editable SCRIBE file. No unapproved IDs, production integration, or transmission. SSTV is a still vector picture at 320×256 aspect, not audio; the station card is a compact layout study.", "",
           "FM airtime estimate: SCRIBE §33 mode 16, no suffix or parity, 2-symbol lead-in; "
           "80 bytes per frame. Count the file minus its 8-byte magic plus the one-byte suffix length. "
           "Seconds = (2 + 7 × frames) × 0.18, excluding station ID. Not QUILL airtime.", "",
           "| Catalog entry | Dark source / file bytes / FM estimate | Light source / file bytes / FM estimate |",
           "|---|---|---|"]
    draw.text((26, 18), "WP1 / STYLE AND FORM REGISTRY STUDIES", fill="#e9f5eb", font=font)
    for i, (name, (_, catalog)) in enumerate(titles.items()):
        y = 60 + i * 405
        links = []
        for j, (mode, palette) in enumerate(palettes.items()):
            raw = make(name, palette)
            path = OUT / f"{name}-{mode}.sbrd"
            path.write_bytes(raw)
            parsed = fmt.decode(raw)
            assert fmt.encode(parsed) == raw
            buf = BytesIO()
            info = {}
            render_png(parsed, info=info).write_to_png(buf)
            assert not info["incomplete"] and not info["warnings"], info
            im = Image.open(buf).convert("RGB")
            im.thumbnail((632, 355), Image.Resampling.LANCZOS)
            x = 24 + j * 660
            draw.text((x, y), f"{catalog} / {mode}", fill="#a6cbbb", font=font)
            sheet.paste(im, (x, y + 36))
            frames = (len(raw) - 7 + 79) // 80
            seconds = (2 + 7 * frames) * .18
            links.append(f"[{mode}]({path.name}) · {len(raw)} B · {seconds:.2f} s")
        doc.append(f"| {catalog} | {' | '.join(links)} |")
    sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT).save(OUT / "sample-sheet.png", optimize=True)
    (OUT / "README.md").write_text("\n".join(doc) + "\n")


if __name__ == "__main__":
    run()
