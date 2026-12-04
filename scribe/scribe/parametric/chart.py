from .wire import Array, Mask, masked
from math import cos, pi, sin

axis = Mask(scale="b", range="ss", ticks="buu", format="uu", unit="u", title="t", flags="b", cats="u")
series = Mask(kind="b", axis="b", paint="u", lstyle="u", marker="bu", alpha="b", smooth="b", hide="", unit="u")
titles = Mask(title="t", subtitle="t", x="t", y="t", y2="t", footnote="t")
fields = Mask(box="puu", data="u", kind="bb", xaxis=axis, yaxis=axis, y2axis=axis, text=titles,
              legend="bb", grid="b", series=Array(series, 16), theme="u", marks=Array("bsb", 16),
              heat="bbss", polar="ssus", motion="s")
masked(0x6b, "CHARTX", "u", fields)

# Indexed by template id in §A.8.
KINDS = (0,0,1,1,2,3,5,6,7,8,9,11,12,13,14,4,0,14,0,16,10,10,12,0,15,14,1,14,0,0,0,0,1,6,1,12,12,12,12,1,2,5,12,12)


def render(renderer, state, template, options):
    pos, width, height = options.get("box", ((renderer.w*.04, renderer.h*.04), renderer.w*.92, renderer.h*.92))
    data = options.get("data", 1)
    ds = renderer.datasets.get(data)
    if not ds or not ds[1]:
        return
    kind, group = options.get("kind", (KINDS[template] if 0 <= template < len(KINDS) else 0, 0))
    x, y = pos
    title = options.get("text", {}).get("title")
    if title:
        renderer.text(state, x+width/2, y, title, talign=1)
    if kind in (0, 1, 3, 13) or min(width, height) < 24:
        renderer.chart(state, pos, width, height, data, {1:1, 3:2}.get(kind, 0), axis=options.get("yaxis"))
        return
    from ..render import ellipse_segs, rrect_segs
    series = [(name, values[:4096]) for name, values in ds[1][:16] if values]
    if not series:
        return
    values = series[0][1][:256]
    radius = min(width, height)*.45
    cx, cy = x+width/2, y+height/2
    def polygon(points, color):
        if points:
            renderer.shape(dict(state, fill=color), [("M", points[0])]+[("L", p) for p in points[1:]]+[("Z",)], fill=True)
    def point(t, r):
        return cx+sin(t)*r, cy-cos(t)*r
    if kind in (5,6):
        total = sum(max(0, v) for v in values)
        angle = 0
        for i, v in enumerate(values):
            span = 2*pi*max(0,v)/(total or 1)
            steps = max(1, round(span*16))
            arc = [angle+span*j/steps for j in range(steps+1)]
            polygon([point(t,radius) for t in arc]+([point(t,radius*.5) for t in reversed(arc)] if kind==6 else [(cx,cy)]), 2+i%6)
            angle += span
    elif kind in (9,10):
        lo, hi = min(0,min(values)),max(values)
        polygon([point(2*pi*i/len(values),radius*(v-lo)/(hi-lo or 1)) for i,v in enumerate(values)], 2)
    elif kind in (12,15):
        for row, (_, vals) in enumerate(series):
            low, high = min(vals), max(vals)
            for col, v in enumerate(vals):
                w, h = width/len(vals), height/len(series)
                renderer.shape(dict(state,fill=2+round(5*(v-low)/(high-low or 1))), rrect_segs(x+col*w,y+row*h,w,h,0),fill=True)
    elif kind == 4 and len(series)>=3:
        xs,ys,sizes = [s for _,s in series[:3]]
        def norm(v,lo,hi):
            return (v-lo)/(hi-lo or 1)
        xr, yr, maximum = (min(xs),max(xs)), (min(ys),max(ys)), max(max(sizes),1)
        for xv,yv,sz in zip(xs,ys,sizes):
            r = radius*.12*(max(0,sz)/maximum)**.5
            renderer.shape(state, ellipse_segs(x+width*norm(xv,*xr),y+height*(1-norm(yv,*yr)),r,r),fill=True)
    else:
        from .chart_types import draw
        if draw(renderer,state,kind,pos,width,height,series,options):
            return
        for i, v in enumerate(values[:16]):
            renderer.text(state,x,y+(i+1)*height/17,str(v))
