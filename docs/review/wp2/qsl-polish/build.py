"""Build the five WP2 native card studies and stock-layout parchment control."""
from io import BytesIO

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from scribe import format as F, templates as T, themes as TH
from scribe.blocks import Ctx, text_width, map_pin
from scribe.render import render_png

import nature
import pcb

HERE = Path(__file__).resolve().parent
def ratio(a, b):
    def lum(rgb):
        x = [int(rgb[i:i+2],16)/255 for i in (1,3,5)]
        return sum(w*(c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4)
                   for c,w in zip(x,(.2126,.7152,.0722)))
    lo,hi = sorted((lum(a),lum(b)))
    return (hi+.05)/(lo+.05)


THEMES = json.loads((HERE/"theme-candidates.json").read_text())["candidates"]
ROWS = [
    ("parchment", "Classic Parchment / starter control", "QSL-01", "letterpress"),
    ("summit", "Summit / snowline and mast", "QSL-R2-02", "summit"),
    ("island", "Island / palm and reef", "QSL-R2-01", "lagoon"),
    ("vintage", "Vintage / letterpress", "QSL-R2-10", "letterpress"),
    ("traces-green", "PCB Traces / green ENIG", "QSL-R2-12", "pcb-green-enig"),
    ("traces-blue", "PCB Traces / blue HASL", "QSL-R2-12", "pcb-blue-hasl"),
    ("assembly-green", "PCB Assembly / green ENIG", "QSL-R2-13", "pcb-green-enig"),
    ("assembly-blue", "PCB Assembly / blue HASL", "QSL-R2-13", "pcb-blue-hasl"),
]
LABELS = {
    "summit": ("SUMMIT CONTACT", "ALDER PEAK  /  PORTABLE HF"),
    "island": ("ISLAND CONTACT", "CRESCENT CAY  /  ISLAND STUDY"),
    "vintage": ("RADIO CONFIRMATION", "RIVERBEND RADIO  /  TNX FOR QSO"),
    "traces": ("QSO CONFIRMATION", "RIVERBEND  /  USA"),
    "assembly": ("QSO CONFIRMATION", "RIVERBEND  /  USA"),
}


def render(raw):
    parsed = F.decode(raw)
    assert F.encode(parsed)==raw
    info={}
    buf=BytesIO()
    render_png(parsed,info=info).write_to_png(buf)
    assert not info["incomplete"] and not info["warnings"],info
    return Image.open(buf).convert("RGB")


def contrast(bg, box, fg):
    pixels=set(bg.crop(box).getdata())
    assert pixels
    return min(ratio("#"+"".join(f"{v:02x}" for v in p),fg) for p in pixels)


def vintage(cx):
    b,r=cx.b,cx.th["colors"]
    # Congruent corner plates turned from the same small engraving.
    b.rect(18,16,604,376,r=12,fill=None,stroke=r["accent"],width=1.3)
    b.rect(26,24,588,360,r=9,fill=None,stroke=r["line"],width=.7)
    for x,y,dx,dy in ((30,28,1,1),(610,28,-1,1),(610,380,-1,-1),(30,380,1,-1)):
        def pt(u,v):
            return x+dx*u,y+dy*v
        b.path(*pt(0,30),fill=None,stroke=r["accent"],width=1.3).cubic(
            pt(0,10),pt(10,0),pt(30,0)).cubic(pt(19,5),pt(18,16),pt(26,23)).cubic(
            pt(18,16),pt(10,18),pt(4,31)).end()
        b.circle(*pt(16,16),2,fill=r["accent2"],stroke=None)
    b.line(96,72,544,72,stroke=r["line"],width=.65,dash=(1,3))
    b.style(dash=())
    seal=b.symbol(51)
    seal.circle(0,0,22,fill=None,stroke=r["accent"],width=1.7)
    seal.circle(0,0,17,fill=None,stroke=r["line"],width=1)
    for i in range(3):
        seal.arc(0,0,6+5*i,22,298,stroke=r["accent2"],width=1)
    seal.path(-11,0,stroke=r["accent"],fill=None,width=1).quad((0,-17),(11,0)).quad((0,17),(-11,0)).end()
    b.use(51,58,350,1.2)
    b.use(51,582,350,1.2)
    b.line(95,350,545,350,stroke=r["line"],width=1,dash=(3,4),capjoin=5)
    g=b.lingrad(110,320,522,385,[(0,r["paper"]),(.5,r["panel"]),(1,r["paper"])])
    b.path(135,336,fill=g,stroke=r["line"],width=1).quad((320,318),(505,336)).line(505,370).quad((320,388),(135,370)).close().end()
    b.path(175,351,fill=None,stroke=r["accent"],width=1.5).cubic((211,315),(279,382),(316,349)).scubic((423,380),(467,347)).end()
    b.circle(320,349,4,fill=r["accent"],stroke=None)
    b.path(57,57,fill=None,stroke=r["accent"],width=1.3).cubic((108,31),(177,78),(266,49)).end()
    b.path(374,49,fill=None,stroke=r["accent"],width=1.3).cubic((463,78),(532,31),(583,57)).end()


def labels(cx, family, plate, head_role):
    b,r=cx.b,cx.th["colors"]
    x,y,w,h=plate
    title,sub=LABELS[family]
    rows=[
        (x+28,y+28,title,"head",head_role,14,w-62),
        (x+18,y+99,"WA4XAB","title","ink",48,int(w*.59)-19),
        (x+int(w*.64),y+70,"TO STATION","body","muted",14,int(w*.32)),
        (x+int(w*.64),y+97,"KA0XTT","head","ink",22,int(w*.32)),
        (x+18,y+124,sub,"head","accent",16,w-40),
        (x+18,y+154,"06 DEC 2026 / 14:30Z / 20 M CW","body","ink",17,w-40),
        (x+18,y+177,"14.032 MHz / SENT 579 / RCVD 599","body","muted",16,w-40),
    ]
    bg=render(F.encode(b.build()))
    evidence=[]
    for xx,yy,s,kind,color,size,limit in rows:
        font=cx.th["fonts"][kind]
        mw=text_width(font,s,size)
        sz=min(size,int(size*limit/mw)) if mw>limit else size
        mw=text_width(font,s,sz)
        assert sz>=12 and mw<=limit,(family,s,mw,limit,sz)
        box=(xx-2,yy-sz-2,xx+round(mw)+3,yy+4)
        value=contrast(bg,box,r[color])
        assert value>=4.5,(family,s,value,box,color)
        cx.text(xx,yy,s,style=kind,color=color,size=sz)
        evidence.append({"text":s,"bounds":box,"contrast":round(value,3)})
    return evidence


def card(slug, mode, key):
    candidate=THEMES[key]
    legacy=TH.get(candidate["extends"])
    r=candidate["appearances"][mode]
    if slug=="parchment":
        doc=T.fill("classic-l",theme=1,overrides=None if mode=="light" else r, grid="EM73aa",their_grid="FN42aa",
                   call="WA4XAB",their_call="KA0XTT",date="2026-12-06",utc="1430",band="20 m",
                   mode="CW",freq="14.032",rst_s="579",rst_r="599",name="Demo Team",
                   qth="Riverbend",greeting="TNX FOR THE QSO")
        assert not doc.starter_warnings,doc.starter_warnings
        return F.encode(doc),[]
    th={**legacy,"colors":r}
    map_slots={"grid":"EM73aa","their_grid":"FN42aa","call":"EM73","their_call":"FN42"}
    cx=Ctx(640,408,th,slots=map_slots)
    b=cx.b
    TH.background(cx,th)
    family=slug.split("-")[0]
    if family in ("summit","island"):
        nature.draw(b,r,family)
        plate=(42,68,406,191) if family=="summit" else (73,39,496,192)
        if family=="summit":
            # Local art-study palette: dark navy dash against the pale receiver
            # land/sea compositing. Put locator text outside the viewport.
            inset_roles = {**r, "accent": "#123B71", "accent2": "#9A3219"}
            inset = Ctx(640,408,{**th,"colors":inset_roles},
                        slots={k:v for k,v in map_slots.items() if k in ("grid","their_grid")})
            inset.b = inset.c = b
            map_pin(inset,42,270,210,90)
            cx.text(46,370,"EM73 TO FN42",style="body",color="ink",size=7)
        else:
            map_pin(cx,235,247,166,85)
    elif family in ("traces","assembly"):
        pcb.draw(b,r,family=="assembly")
        plate=(111,101 if family=="assembly" else 119,418,199)
    else:
        vintage(cx)
        plate=(72,85,496,210)
    TH.frame(cx,th)
    if family in ("vintage","island"):
        TH.ornament(cx,th)
    x,y,w,h=plate
    b.rect(x+5,y+5,w,h,r=10,fill=r["shade"],stroke=None)
    b.rect(x,y,w,h,r=10,fill=r["panel"],stroke=r["line"],width=1.3)
    head_role=TH.header_shape(cx,th,(x+11,y+7,w-22,30))
    b.line(x+18,y+133,x+w-18,y+133,stroke=r["line"],width=1)
    if family=="vintage":
        b.rect(x+8,y+42,w-16,h-50,r=5,fill=None,stroke=r["line"],width=.65)
        b.line(x+int(w*.61),y+50,x+int(w*.61),y+106,stroke=r["line"],width=.65)
    metric=labels(cx,family,plate,head_role)
    return F.encode(b.build()),metric


def main():
    pairs=(("ink","paper",7),("headink","head",4.5),("accent","panel",4.5),
           ("muted","paper",4.5),("ink","panel",4.5),("muted","panel",4.5),
           ("accent","paper",4.5))
    role_table=[]
    for key, theme in THEMES.items():
        values=[]
        for appearance in ("dark","light"):
            roles=theme["appearances"][appearance]
            scores=[ratio(roles[a],roles[b]) for a,b,_ in pairs]
            assert all(v >= p[2] for v,p in zip(scores,pairs)),(key,appearance,scores)
            values.append(f"{min(scores):.2f}:1")
        role_table.append((key,theme["extends"],*values))
    font=ImageFont.truetype("DejaVuSans.ttf",20)
    measurements=[]
    md=["# WP2 polish: five starter-theme QSL studies","",
        "![Classic Parchment, Summit, Island and Vintage in dark and light](qsl-sheet.png)","",
        "![PCB Traces and PCB Assembly in two themes, dark and light](pcb-sheet.png)","",
        "Review this sheet for WP2 polish; [#91](https://github.com/mattdrum/Scribe/pull/91) "
        "holds the WP1 resubmission baseline and its coverage/stub inventory, not a second copy to approve. "
        "Neither sheet is the WP3 curation gallery. The map credit still painted by this baseline renderer is being removed in a separate renderer-only review.", "",
        "Editable native SCRIBE full-art studies using existing draw ops. The Classic Parchment control "
        "refills the existing classic-l layout with fictional data. Light uses exact starter colors; dark "
        "is an explicit local comparison override, not a change to starter theme 1. The original "
        "checked-in classic-l Parchment file is 855 B.","",
        "FM estimate: mode 16, 80 application bytes/frame, two lead symbols, no suffix or parity: "
        "(2 + 7 × ceil((file bytes − 7)/80)) × 0.18 s. Excludes station ID and retries. "
        "These are filled-in files, not by-reference sizes, a QUILL estimate, or a TX test.","",
        "The Classic, Summit and Island route insets show the great-circle path between the centers of "
        "fictional station locators EM73aa and FN42aa. The backdrop uses the receiver's existing land "
        "layer and graticule; it does not transmit imagery or promise national boundaries. No new wire "
        "format, registry entry, or style ID is introduced.","",
        "| Catalog / study | Dark source · B · FM s · measured contrast | Light source · B · FM s · measured contrast |",
        "|---|---|---|"]
    for section,rows in (("qsl",ROWS[:4]),("pcb",ROWS[4:])):
        sheet=Image.new("RGB",(1324,48+443*len(rows)),"#142024")
        draw=ImageDraw.Draw(sheet)
        draw.text((20,10),("STARTER THEME STUDIES" if section=="qsl" else "CIRCUIT BOARD STUDIES")+" / DARK AND LIGHT",fill="#e4ecde",font=font)
        for i,(slug,title,catalog,palette) in enumerate(rows):
            summary=[]
            for j,appearance in enumerate(("dark","light")):
                raw,metrics=card(slug,appearance,palette)
                im=render(raw)
                p=HERE/f"{slug}-{appearance}.sbrd"
                p.write_bytes(raw)
                x,y=14+j*652,44+i*443
                draw.text((x,y),f"{title} / {appearance}",fill="#b4c8bc",font=font)
                sheet.paste(im,(x,y+28))
                frames=(len(raw)+72)//80
                air=round((2+7*frames)*.18,2)
                score=f"{min(row['contrast'] for row in metrics):.2f}:1" if metrics else "legacy control"
                summary.append(f"[{appearance}]({p.name}) · {len(raw)} B · {air:.2f} s · {score}")
                measurements.append({"catalog":catalog,"file":p.name,"bytes":len(raw),"frames":frames,"fm_seconds":air,"text_boxes":metrics})
            md.append(f"| {catalog} {title} | {' | '.join(summary)} |")
        sheet.save(HERE/f"{section}-sheet.png",optimize=True)
    # Test the other proposed curated appearances without promoting them to
    # S1 deliverable designs. They remain study-only; no IDs or saved cards.
    extra=[
        ("summit","clean"),("island","palm"),("island","island-sunset"),
        *[(family+"-study", theme) for family in ("traces","assembly")
          for theme in ("pcb-purple-enig","pcb-black-enig","pcb-red","pcb-white-silk")],
    ]
    for slug,palette in extra:
        for appearance in ("dark","light"):
            raw,metrics=card(slug,appearance,palette)
            render(raw)
            measurements.append({"study_only":slug,"theme":palette,"appearance":appearance,
                                 "text_boxes":metrics})
    md += ["","### Contrast: all candidates, both appearances","",

           "Table: lowest of seven starter-role checks per candidate and appearance. The five new layouts "
           "also check the worst painted background pixel beneath each measured essential text box, not "
           "only the nominal palette. The eleven extra curated layout/theme pairs also pass in both appearances without exporting additional cards. PCB silkscreen details are illustrative and carry no required field. "
           "Variable-length corpus tests and Python/WASM appearance parity are WP3 qualification work.","",
           "| Proposed theme | Inherits existing starter treatment | Dark min | Light min |","|---|---|---:|---:|"]
    md += ["| "+" | ".join(r)+" |" for r in role_table]
    md += ["","[Twelve-role candidates](theme-candidates.json) · [Measured text boxes and sizes](measurements.json). "
           "Rebuild: `PYTHONPATH=scribe python docs/review/wp2/qsl-polish/build.py`. "
           "Earlier Minimal and other family studies remain parked, not part of this polish pass.",""]
    (HERE/"README.md").write_text("\n".join(md))
    (HERE/"measurements.json").write_text(json.dumps(measurements,indent=2)+"\n")


if __name__=="__main__":
    main()
