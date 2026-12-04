from .wire import register, write, read

OPTIONS = ((1,"size","u"), (3,"tag","t"), (4,"width","u"), (5,"fallback","t"))


def put(w,args):
    anchor,options,payload = args
    flags = int(options.get("display",False)) | (4 if options.get("numbered") else 0)
    for bit,key,_ in OPTIONS:
        if key in options:
            flags |= 1<<bit
    write(w,"bp",(flags,anchor))
    for bit,key,t in OPTIONS:
        if flags & 1<<bit:
            write(w,t,options[key])
    if len(payload)>4096 or len(options.get("fallback","").encode())>1024:
        raise ValueError("oversize math")
    w.raw(payload)


def get(r):
    flags,anchor = read(r,"bp")
    options = {}
    if flags&1:
        options["display"]=True
    if flags&4:
        options["numbered"]=True
    for bit,key,t in OPTIONS:
        if flags&1<<bit:
            options[key]=read(r,t)
    if len(options.get("fallback","").encode())>1024:
        raise ValueError("oversize math fallback")
    return anchor,options,r.raw(min(4097,r.end-r.p))


register(0x6d,"MATH",put,get)


def draw(renderer,st,anchor,opts,payload):
    from . import mathkit as m
    x,y=anchor
    size=opts.get("size",st["tsize"])
    scale=size/(21*m.FU)
    try:
        if renderer.math_ops>=256 or not scale:
            raise ValueError("math op limit or zero size")
        renderer.math_ops+=1
        root=m.decode(payload)
        if opts.get("numbered") and root[0]!="align":
            root=("align",[(1,[root])])
        box,counter=m.layout_math(root,opts.get("display",False),renderer.math_counter,
                                  round(opts["width"]/scale) if "width" in opts else None,opts.get("tag"))
        if renderer.math_strokes+len(box.items)>20000:
            raise ValueError("math stroke limit")
    except (ValueError,IndexError,KeyError,TypeError,ArithmeticError) as exc:
        renderer.warnings.append(f"Math fallback: {exc}")
        renderer.text(st,x,y,opts.get("fallback","[equation]"))
        return
    renderer.math_counter=counter
    renderer.math_strokes+=len(box.items)
    if opts.get("display"):
        x-=box.w*scale/2
    for kind,points,style in box.items:
        pts=[(x+px*scale,y-py*scale) for px,py in points]
        segs=[("M",pts[0])]
        if kind=="Q":
            a,b,c=pts
            segs.append(("C",tuple((a[i]+2*b[i])/3 for i in (0,1)),tuple((c[i]+2*b[i])/3 for i in (0,1)),c))
        else:
            segs.extend(("L",p) for p in pts[1:])
        renderer.shape(dict(st,stroke=st["tcolor"],width=max(1,2*size/21*(1,1,.85,.75)[style])),segs,fill=False)
