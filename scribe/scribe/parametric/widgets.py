"""PRIM local drawing frames and sticky TFX text effects."""
import math
from .wire import Array, Mask, masked, read, register, write

SCHEMAS = {
    1: dict(unit="u", segments="u", dual="b"), 2: dict(style="b"),
    3: dict(points="b", ring="b", labels="b", magnetic="s"),
    4: dict(grid="b", step="u", minor="u", major_style="u", minor_style="u"),
    5: dict(preset="u", value="s", minimum="s", maximum="s", ticks="uu",
            zones=Array("ssu", 16), unit="u", style="b", speed="s"),
    6: dict(style="b", time="u", seconds="b", numerals="b", speed="s"),
    8: dict(style="b", code="u"), 9: dict(temp="s", dew="s", wind="uu", sky="b", pressure="u", tendency="b", weather="b", visibility="u"),
    10: dict(code="t"), 11: dict(shape="b", tail="ss", text="t", radius="u"),
    12: dict(text="t", icon="u", role="b"), 13: dict(symbology="b", module="u", text="t"),
    14: dict(style="b", value="s", segments="u", thresholds=Array("su",16)),
    15: dict(style="b", date="u", position="ss"), 16: dict(form="b",count="u",major="u",lengths="uu",start="s",sweep="s"),
    19: dict(align="b", text="t", valign="b"), 20: dict(start="s",sweep="s",text="t",side="b"),
    21: dict(entries=Array("but",32)), 22: dict(style="b", worked="u", confirmed="u"),
}
RECTANGULAR = {4,7,9,11,12,13,14,15,19,21,22}


def schema(kind):
    return Mask(size="uu" if kind in RECTANGULAR else "u", rot="s", **SCHEMAS.get(kind, {}))


def put(w, args):
    kind, anchor, opts = args
    write(w, "up", (kind, anchor))
    schema(kind).put(w, opts)


def get(r):
    kind, anchor = read(r, "up")
    return kind, anchor, schema(kind).get(r)


register(0x6c, "PRIM", put, get)
masked(0x1e, "TFX", "", Mask(outline="uu", shadow="ssub", halo="uu", spacing="s", line="b", slant="s"))


def draw(r, st, kind, anchor, opts):
    from ..render import ellipse_segs, rrect_segs, mul
    size = opts.get("size", 64)
    w,h = size if isinstance(size, (tuple,list)) else (size,size)
    a = opts.get("rot",0)*math.tau/1024
    c,s = math.cos(a),math.sin(a)
    st = dict(st,m=mul(st["m"],(c,s,-s,c,*anchor)))
    def line(*pts):
        r.shape(st,[("M",pts[0])]+[("L",p) for p in pts[1:]],fill=False)
    def polar(angle, radius):
        return (w/2+math.sin(angle)*radius,h/2-math.cos(angle)*radius)
    def label(x,y,text):
        r.text(st,x,y,str(text),talign=1,size=max(1,min(st["tsize"],h/4)))
    if kind in (2,3,5,6):
        radius=min(w,h)/2
        r.shape(st,ellipse_segs(w/2,h/2,radius,radius),fill=False)
        count=min(64,max(1,opts.get("points",12 if kind==6 else 16)))
        for i in range(count):
            t=i*math.tau/count
            line(polar(t,radius*.85),polar(t,radius))
        if kind==6:
            minutes=opts.get("time",0)
            line((w/2,h/2),polar(minutes*math.tau/720,radius*.55))
            line((w/2,h/2),polar(minutes*math.tau/60,radius*.8))
        elif kind==5:
            lo,hi=opts.get("minimum",0),opts.get("maximum",100)
            t=max(0,min(1,(opts.get("value",lo)-lo)/(hi-lo or 1)))
            line((w/2,h/2),polar((t-.5)*math.pi,radius*.85))
        else:
            line(polar(math.pi,radius*.7),polar(0,radius*.85),polar(math.pi*.8,radius*.4))
            label(w/2,0,"N")
    elif kind in (1,4,16):
        count=min(64,max(1,opts.get("segments",opts.get("count",w//max(1,opts.get("step",10))))))
        line((0,h),(w,h))
        for i in range(int(count)+1):
            x=i*w/count
            line((x,h),(x,0 if kind==4 else h*.8))
            if kind==4:
                line((0,h*i/count),(w,h*i/count))
    elif kind==21:
        for i,(_,paint,text) in enumerate(opts.get("entries",[])):
            y=(i+1)*st["tsize"]
            r.shape(dict(st,fill=paint),rrect_segs(0,y-6,6,6,0))
            r.text(st,9,y,text)
    else:
        r.shape(st,rrect_segs(0,0,w,h,opts.get("radius",0)),fill=False)
        if kind==14:
            r.shape(st,rrect_segs(0,0,w*max(0,min(100,opts.get("value",0)))/100,h,0))
        elif kind==11 and "tail" in opts:
            line((w*.3,h),opts["tail"],(w*.6,h))
        elif kind==12 and opts.get("icon"):
            r.exec_ops([("USE",opts["icon"],(0,0),16)],dict(st))
        label(w/2,h*.65,opts.get("text",opts.get("code",f"PRIM {kind}")))
