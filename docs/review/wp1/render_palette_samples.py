"""Draw four policy studies as native SCRIBE; illustrate every palette pair."""
from io import BytesIO
import importlib.util
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from scribe import format as fmt
from scribe.builder import Builder
from scribe.render import render_png

HERE = Path(__file__).resolve().parent
OUT = HERE / "palette"
ROOT = HERE.parents[2]
variants = json.loads((HERE/"palettes.json").read_text())["palettes"]
examples = {
    "island": ("Tropical / Island","QSL-R2-01","curated","lagoon"),
    "summit": ("Mountains / Summit","QSL-R2-02","curated","summit"),
    "vintage": ("Vintage QSL","QSL-R2-10","fixed","letterpress"),
    "modern": ("Minimal / Modern","QSL-R2-11","any","clean"),
}


def native(name, palette, appearance):
    bg, panel, fg, accent, secondary = variants[palette][appearance]
    b=Builder(640, 408, bg=bg)

    def lab(x,y,t,sz,c=fg):
        b.text(x,y,t,size=sz,tcolor=c,width=2)

    b.rect(24,24,592,360,12,fill=panel,stroke=None)
    lab(46,64,examples[name][0],25,accent)
    b.line(46,81,594,81,stroke=accent,width=4)
    if name=="island":
        b.circle(506,145,29,fill=secondary,stroke=None)
        b.polygon([(317,233),(390,154),(430,189),(473,180),(555,233),(577,239),
                   (307,239)],fill=accent,stroke=None)
        b.line(300,251,585,251,stroke=accent,width=4)
        b.line(347,267,562,267,stroke=secondary,width=3)
        lab(46,152,"WA4XAB",50)
        lab(46,204,"CRESCENT CAY",24,secondary)
        lab(46,240,"IOTA STUDY",14)
    elif name=="summit":
        b.polyline([(285,248),(348,213),(377,225),(447,134),(481,191),(510,176),
                    (577,248)],stroke=accent,width=8)
        b.circle(447,134,9,fill=secondary,stroke=None)
        lab(46,152,"KA0XTT",46)
        lab(46,204,"ALDER PEAK",24,secondary)
        lab(46,241,"SUMMIT CONTACT",17)
    elif name=="vintage":
        b.rect(44,102,552,174,6,stroke=accent,fill=None,width=3)
        lab(72,163,"RADIO CONFIRMATION",24,secondary)
        lab(72,239,"W1QTH",63)
        lab(389,227,"TNX QSO",19,accent)
    else:
        lab(46,162,"WA4XAB",53)
        lab(46,221,"TO KA0XTT",31,accent)
        lab(46,260,"QSO CONFIRMED",19,secondary)
    b.line(46,290,594,290,stroke=accent,width=4)
    lab(46,325,"06 DEC 2026 / 14:30Z / 20 M CW",17)
    lab(46,360,"WP1 STUDY  /  NO STYLE ID",15,secondary)
    return fmt.encode(b.build())


def run():
    spec=importlib.util.spec_from_file_location("check_palette",ROOT/"conformance/wp1-provisional/check_palette.py")
    verifier=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    results=verifier.run()
    sheet=Image.new("RGB",(1280,1560),"#18252a")
    d=ImageDraw.Draw(sheet)
    font=ImageFont.truetype("DejaVuSans.ttf",20)
    d.text((22,12),"WP1 PALETTE POLICIES / DARK AND LIGHT",fill="#f0f3e9",font=font)
    md=["# WP1 palette checkpoint","",
        "![Four native palette-policy examples](sample-sheet.png)","",
        "Research-only layouts rendered from the linked sources. No registry IDs, synthetic screenshot, "
        "or production palette picker. This sheet illustrates the three policies; the swatches below "
        "include **every proposed palette pair**, not only the ones in these four layouts.","",
        "Airtime is the §33 FM mode 16 estimate (80 bytes/frame, two lead symbols, no parity or suffix, "
        "excludes station ID). File bytes minus 8 plus one suffix-length byte enter the frame count. "
        "No TX, not a QUILL estimate.","",
        "| Family / policy / palette | Dark source · file · FM | Light source · file · FM |","|---|---|---|"]
    for i,(name,(title,key,policy,palette)) in enumerate(examples.items()):
        y=42+i*376
        cols=[]
        for j,appearance in enumerate(("dark","light")):
            raw=native(name,palette,appearance)
            path=OUT/f"{name}-{appearance}.sbrd"
            path.write_bytes(raw)
            buf=BytesIO()
            doc=fmt.decode(raw)
            assert fmt.encode(doc)==raw
            info={}
            render_png(doc,info=info).write_to_png(buf)
            assert not info["incomplete"] and not info["warnings"],info
            im=Image.open(buf).convert("RGB")
            im.thumbnail((605,340),Image.Resampling.LANCZOS)
            x=22+j*630
            d.text((x,y),f"{title} / {policy} / {appearance}",fill="#b8d7cf",font=font)
            sheet.paste(im,(x,y+27))
            seconds=(2+7*((len(raw)+72)//80))*.18
            cols.append(f"[{appearance}]({path.name}) · {len(raw)} B · {seconds:.2f} s")
        md.append(f"| {key} {title} / {policy} / {palette} | {' | '.join(cols)} |")
    sheet.quantize(colors=256).save(OUT/"sample-sheet.png",optimize=True)
    sw=Image.new("RGB",(880,784),"#eeeee4")
    d=ImageDraw.Draw(sw)
    d.text((14,10),"PALETTE ROLES / DARK                                PALETTE ROLES / LIGHT",fill="#18353b",font=font)
    for i,(name,dark,light) in enumerate(results):
        y=45+i*55
        for j,appearance in enumerate(("dark","light")):
            x=14+j*438
            c=variants[name][appearance]
            d.rectangle((x,y,x+415,y+50), fill=c[0])
            d.rectangle((x+7,y+9,x+272,y+40), fill=c[1])
            d.text((x+16,y+13),f"{name} / {dark if j==0 else light}",fill=c[2],font=font)
            d.line((x+289,y+25,x+346,y+25),fill=c[3],width=6)
            d.ellipse((x+362,y+15,x+382,y+35),fill=c[4])
    sw.quantize(colors=192).save(OUT/"swatches.png",optimize=True)
    md+=["","## Contrast evidence","","![All 13 palette pairs](swatches.png)","",
         "Each minimum is from all six text/accent/secondary × canvas/surface combinations in that appearance; "
         "each of those foreground/background combinations also exceeds the 3:1 non-text threshold. "
         "The canvas/surface fills alone are not relied on to identify controls. Arbitrary artwork and all "
         "future generator placements still need per-style composited tests.","",
         "| Palette | Dark minimum | Light minimum |","|---|---:|---:|"]
    md+=["| "+" | ".join(row)+" |" for row in results]
    (OUT/"README.md").write_text("\n".join(md)+"\n")


if __name__=="__main__":
    run()
