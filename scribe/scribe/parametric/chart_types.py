"""Geometry for statistical, mixed-series and impedance plots."""
from fractions import Fraction
from math import ceil, cos, log2, pi, sin
from ..render import ellipse_segs, rrect_segs


def draw(renderer, state, kind, pos, width, height, series, options):
    x,y=pos
    def line(points, ink=1):
        if points:
            renderer.shape(dict(state,stroke=ink),[("M",points[0])]+[("L",p) for p in points[1:]],fill=False)
    def polygon(points, ink):
        renderer.shape(dict(state,fill=ink),[("M",points[0])]+[("L",p) for p in points[1:]]+[("Z",)],stroke=False)
    def rect(left,top,w,h,ink):
        renderer.shape(dict(state,fill=ink),rrect_segs(left,top,w,h,0),stroke=False)
    vals=series[0][1]
    if kind==7:
        n=min(256,max(1,options.get("heat",(0,0,0,0))[1] or ceil(log2(len(vals)))+1))
        counts=[0]*n
        lo,hi=min(vals),max(vals)
        for v in vals:
            counts[min(n-1,(v-lo)*n//(hi-lo or 1))]+=1
        for i,c in enumerate(counts):
            h=height*c/max(counts)
            rect(x+i*width/n,y+height-h,width/n,h,2)
        return True
    if kind==8:
        all_vals=[v for _,values in series for v in values]
        lo,hi=min(all_vals),max(all_vals)
        def scale(v):
            return y+height*(hi-v)/(hi-lo or 1)
        for i,(_,v) in enumerate(series):
            a=sorted(v)
            def quartile(p):
                j=Fraction((len(a)-1)*p,4)
                k=int(j)
                return float(a[k]+(j-k)*(a[min(k+1,len(a)-1)]-a[k]))
            q1,q2,q3=(quartile(j) for j in (1,2,3))
            spread=(q3-q1)*1.5
            inner=[vv for vv in a if q1-spread<=vv<=q3+spread]
            cx=x+(i+.5)*width/len(series)
            half=width/(4*len(series))
            line([(cx,scale(min(inner))),(cx,scale(max(inner)))])
            rect(cx-half,scale(q3),half*2,scale(q1)-scale(q3),2+i%6)
            line([(cx-half,scale(q2)),(cx+half,scale(q2))])
            for vv in a:
                if vv<q1-spread or vv>q3+spread:
                    renderer.shape(state,ellipse_segs(cx,scale(vv),1,1))
        return True
    if kind==16:
        radius=min(width,height)*.45
        cx,cy=x+width/2,y+height/2
        def impedance(r,reactance):
            z=complex(r,reactance)
            if abs(z+1)<1e-12:
                return (cx,cy)
            gamma=(z-1)/(z+1)
            return (cx+radius*gamma.real,cy-radius*gamma.imag)
        renderer.shape(state,ellipse_segs(cx,cy,radius,radius),fill=False)
        for v in (.2,.5,1,2,5):
            renderer.shape(state,ellipse_segs(cx+radius*v/(1+v),cy,radius/(1+v),radius/(1+v)),fill=False)
            for sign in (-1,1):
                line([impedance((j/(64.01-j))**2,v*sign) for j in range(65)])
        if len(series)>1:
            line([impedance(r/50,im/50) for r,im in zip(vals,series[1][1])],2)
        return True
    if kind==11:
        series_total=[0]
        for v in vals[:256]:
            series_total.append(series_total[-1]+v)
        lo,hi=min(series_total),max(series_total)
        bw=width/(len(series_total)-1)
        for i,(a,b) in enumerate(zip(series_total,series_total[1:])):
            rect(x+i*bw,y+height*(hi-max(a,b))/(hi-lo or 1),bw*.8,height*abs(a-b)/(hi-lo or 1),3 if a<=b else 5)
        return True
    if kind in (2,14):
        all_vals=[0]+[v for _,values in series for v in values]
        lo,hi=min(all_vals),max(all_vals)
        base=y+height*hi/(hi-lo or 1)
        for i,(_,values) in enumerate(series):
            pts=[(x+j*width/max(1,len(values)-1),y+height*(hi-v)/(hi-lo or 1)) for j,v in enumerate(values)]
            if kind==2:
                polygon([(x,base),*pts,(pts[-1][0],base)],2+i%6)
            elif i==0:
                bw=width/len(values)
                for j,(_,yy) in enumerate(pts):
                    rect(x+j*bw,min(yy,base),bw*.8,abs(base-yy),2)
            else:
                line(pts,2+i%6)
        return True
    return False
