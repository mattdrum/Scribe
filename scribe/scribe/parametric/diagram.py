from .wire import register, read, write


def put(w,args):
    anchor,payload=args
    write(w,"p",anchor)
    w.raw(payload)


def get(r):
    anchor=read(r,"p")
    # At most 1,280 labels of 256 bytes and bounded node/edge attributes.
    if r.end-r.p > 512*1024:
        raise ValueError("diagram record too large")
    return anchor,r.raw(r.end-r.p)


register(0x6e,"DIAGRAM",put,get)


def draw(renderer,st,anchor,payload):
    from . import graphkit as gk
    from .art import place
    graph=None
    try:
        if renderer.diagram_count>=64:
            raise ValueError("diagram count limit")
        renderer.diagram_count+=1
        graph=gk.decode(payload)
        if not graph.nodes:
            return
        geom=gk.layout(graph)
        k=st["tsize"]/21
        width,height=max(1,geom["W"]),max(1,geom["H"])
        if graph.box:
            k=min(k,graph.box[0]/width,graph.box[1]/height)
        content=gk.draw_graph(graph,geom,1)
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">{content}</svg>'
        place(renderer,st,svg,(k,0,0,k,*anchor))
    except (ValueError,KeyError,IndexError,ArithmeticError) as exc:
        renderer.warnings.append(f"Diagram fallback: {exc}")
        text=gk.fallback_text(graph) if graph and graph.nodes else "[diagram]"
        for i,line in enumerate(text.splitlines()[:16]):
            renderer.text(st,anchor[0],anchor[1]+(i+1)*st["tsize"],line)
