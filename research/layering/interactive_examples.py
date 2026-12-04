"""Fictional interactive SCRIBE card exercises, offline only."""
from collections import Counter
from dataclasses import replace
from html import escape
from pathlib import Path

from interactive_probe import Card, Limits, Preview, Session, Tag, inert_preview, stream, uint, utf

def l1(kind, label, g=(8,12,78,22)):
    return (kind,g,label)

def anchor(*items):
    return tuple(l1(k,label,(8+(i%4)*95,15+(i//4)*38,82,25))
                 for i,(k,label) in enumerate(items))

def card(name,tags,shapes,**other):
    return Card(name,tuple(tags),shapes=shapes,elements=len(shapes),**other)

def shapes(st):
    out=[]
    for k,(x,y,w,h),label in st:
        if k in ("rect","group"):
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="black"/>')
        elif k=="line":
            out.append(f'<line x1="{x}" y1="{y+h//2}" x2="{x+w}" y2="{y+h//2}" stroke="black"/>')
        elif k=="circle":
            out.append(f'<circle cx="{x+w//2}" cy="{y+h//2}" r="{min(w,h)//4}" fill="none" stroke="black"/>')
        elif k=="polyline":
            out.append(f'<polyline points="{x},{y+h} {x+w//2},{y+2} {x+w},{y+h}" fill="none" stroke="black"/>')
        out.append(f'<text x="{x+2}" y="{y+h-3}" font-size="10">{escape(label)}</text>')
    return '<svg xmlns="http://www.w3.org/2000/svg" width="390" height="250">' + "".join(out) + '</svg>\n'

def corpus():
    quiz=card("Quiz: net exercise", (Tag("answer","enum",0,0,2),Tag("score","num",0,0,10)),
              anchor(("rect","Choose answer"),("text","Score")),
              widgets=((0,"selector",0),),blocks=(("eq",("$0",2)),("count",("$1",))),
              binds=((1,"text","$1"),),transitions=((0,"value",0,"#0",1,((1,"#1"),)),),states=2)
    flash=card("Flashcards", (Tag("revealed","bool",False),),
               anchor(("rect","Flashcard"),("text","Answer")),widgets=((0,"reveal",0),),
               binds=((1,"visible","$0"),),transitions=((0,"tap",0,True,1,()),),states=2)
    story=card("Choose the trail", (Tag("branch","enum",0,0,2),),
               anchor(("rect","North"),("rect","South"),("text","Find a trail marker"),("text","Rest at the shelter")),
               widgets=((0,"tap",0),(1,"tap",0)),blocks=(("eq",("$0",1)),("eq",("$0",2))),
               binds=((2,"visible","#0"),(3,"visible","#1")),transitions=((0,"tap",1,"#0",1,()),(0,"tap",2,"#1",2,())),states=3)
    stepper=card("Tutorial stepper", (Tag("next","bool",False),Tag("step","num",0,0,3)),
                 anchor(("rect","Next"),("text","Step")),widgets=((0,"button",0),),
                 blocks=(("count",("$1",)),("timer",(2,))),
                 binds=((1,"rotation","$1"),),
                 transitions=((0,"tap",0,True,1,((1,"#0"),)),(1,"timer",0,"#1",2,((1,"#0"),))),
                 states=3,keyframes=((1,7),(2,5)))
    memory=card("Four-tile memory", (Tag("board","grid",(0,0,0,0),4,1),
                                    Tag("tile","enum",0,0,3),Tag("seed","num",7,0,255),
                                    Tag("score","num",0,0,4)),
                anchor(("rect","Tile A"),("rect","Tile B"),("rect","Tile C"),("rect","Tile D"),("text","Score")),
                widgets=tuple((i,"tap",1) for i in range(4)),
                blocks=(("random",("$2",2)),("add",("#0",2)),("eq",("$1","#0")),("eq",("$1","#1")),
                        ("put",("$0","$1",1)),("count",("$3",))),
                binds=((4,"text","$3"),),
                transitions=((0,"tap",0,"#2",1,((0,"#4"),)),
                             (1,"tap",0,"#3",2,((0,"#4"),(3,"#5")))),states=3)
    slider=card("Antenna length drawing", (Tag("length","num",50,10,100,"cm"),Tag("p","num",0,0,100)),
                anchor(("line","Slider track"),("circle","Thumb"),("line","Element"),("text","Length (cm)")),
                widgets=((1,"slider",0),(1,"drag-path",0),(2,"drag-point",1)),
                blocks=(("div",("$0",2)),("max",("$1",1))),binds=((1,"x","$0"),(2,"scale","#0"),
                            (2,"position","#1"),(3,"text","$0")))
    check=card("EmComm checklist (exercise)", (Tag("site ready","bool",False),Tag("note","text","",0,32),
                                         Tag("day offset","time",0,0,365,"d")),
               anchor(("rect","Ready?"),("text","Ready value"),("rect","Note box"),("text","Note"),
                      ("rect","Date box"),("text","Date value")),
               widgets=((0,"toggle",0),(2,"text",1),(4,"date",2)),
               binds=((1,"text","$0"),(3,"text","$1"),(5,"text","$2")),reply_tags=(0,1,2))
    dashboard=card("WX read-only dashboard", (Tag("temperature","num",200,-400,650,"0.1 °C",readonly=True),
                                        Tag("pressure","num",1010,800,1200,"hPa",readonly=True)),
                   anchor(("line","Thermometer"),("text","Pressure")),binds=((0,"scale","$0"),(1,"text","$1")),
                   telem=("N0SIM",72,(0,1)))
    survey=card("Shelter drill: damage, homes, supplies",
                (Tag("damage","enum",None,0,2,required=True),Tag("homes","num",None,0,50,required=True),
                 Tag("supplies","bool",None,required=True)),
                anchor(("rect","Damage selector"),("text","Damage"),("rect","Homes input"),
                       ("text","Homes"),("rect","Need supplies?"),("text","Supplies")),
                widgets=((0,"selector",0),(2,"number",1),(4,"toggle",2)),
                binds=((1,"text","$0"),(3,"text","$1"),(5,"text","$2")),reply_tags=(0,1,2))
    return quiz,flash,story,stepper,memory,slider,check,dashboard,survey

def read_u(data, i):
    v=0
    for j in range(5):
        if i>=len(data): raise ValueError("short")
        octet=data[i]
        i+=1
        v|=(octet&127)<<(j*7)
        if octet<128: return v,i
    raise ValueError("width")

class ViewerTally:
    """Local viewer owns identities/dedup/tally; card cannot see this state."""
    def __init__(self,survey,parent,colliding=()):
        self.schema,self.parent=survey,parent
        self.pins=tuple(set((parent,*colliding)))
        self.seen=set()
        self.damage=Counter()
        self.homes=self.need=0
    def receive(self, station, packet):
        if station in self.seen or packet[:4]!=b"LC1~": return False
        try:
            n,i=read_u(packet,4)
            if i+n!=len(packet)-2 or packet[i:i+3]!=b"!!r": return False
            prefix=packet[i+3:i+11]
            if prefix!=self.parent[:8] or sum(p[:8]==prefix for p in self.pins)!=1: return False
            mask,i=read_u(packet,i+11)
            if mask!=7: return False
            out=[]
            for tag in self.schema.tags:
                v,i=read_u(packet,i)
                if tag.kind=="bool" and v not in (0,1): return False
                out.append(tag.validate(bool(v) if tag.kind=="bool" else v+tag.lo))
            if i!=len(packet)-2: return False
        except (ValueError,IndexError):
            return False
        d,h,n=out
        self.seen.add(station)
        self.damage[d]+=1
        self.homes+=h
        self.need+=int(n)
        return True

def survey_run(survey):
    sizes=[]
    phrases=[]
    compact=[]
    signals=[]
    parent=Session(survey).parent
    tally=ViewerTally(survey,parent)
    for i in range(20):
        s=Session(survey)
        assert s.preview() is None
        row=(i%3,1+i%7,i%4==0)
        for j,val in enumerate(row):
            s.event("value",j,j+1,(j,val))
        p=s.preview()
        assert len(p.values)==3 and p.parent==parent and s.confirm(p,clicked=False) is None
        packet=s.confirm(p,clicked=True)
        label=("none","minor","major")[row[0]]
        text=f"Damage: {label}; homes: {row[1]}; supplies: {'yes' if row[2] else 'no'}"
        # Equal reference + enclosure; compare both descriptive and a pre-shared text shorthand.
        prefix=b"t"+parent[:8]
        phrases.append(len(stream(prefix+utf(text))))
        compact.append(len(stream(prefix+utf(f"{row[0]},{row[1]},{int(row[2])}"))))
        sizes.append(len(packet))
        assert tally.receive(f"SIM-{i:02}",packet)
        assert not tally.receive(f"SIM-{i:02}",packet)
        signals.append(packet)
    assert tally.damage=={0:7,1:7,2:6} and tally.homes==77 and tally.need==5
    assert not ViewerTally(survey,parent,(parent[:8]+bytes(24),)).receive("SIM-21",signals[0])
    return sizes,phrases,compact,tally

def telem_run(dashboard,n=20):
    s=Session(dashboard)
    schema=72
    # Lab only: the typed payload includes identity, schema, sequence, mask and values.
    # Changes are relative to the last keyframe; missing delta may be skipped.
    base=(200,1010)
    base_packet=stream(b"k"+utf("N0SIM")+uint(schema)+uint(1)+uint(3)+uint(base[0])+uint(base[1]))
    assert not s.ingest("OTHER",schema,1,None,{0:base[0],1:base[1]})
    assert not s.ingest("N0SIM",73,1,None,{0:base[0],1:base[1]})
    assert s.ingest("N0SIM",schema,1,None,{0:base[0],1:base[1]})
    assert not s.ingest("N0SIM",schema,2,0,{0:210})
    deltas=[]
    standalone=[]
    for i in range(1,n+1):
        seq=i+1
        changed=200+i
        assert s.ingest("N0SIM",schema,seq,1,{0:changed})
        assert s.overlay==[changed,1010]
        delta=stream(b"d"+utf("N0SIM")+uint(schema)+uint(seq)+uint(1)+uint(1)+uint(changed-base[0]))
        deltas.append(len(delta))
        new=replace(dashboard,tags=(replace(dashboard.tags[0],start=changed),dashboard.tags[1]))
        standalone.append(len(new.bytes()))
    assert not s.ingest("N0SIM",schema,n+1,1,{0:220})
    assert s.snapshot==dashboard.bytes()
    return len(base_packet),deltas,standalone

def positive(cards):
    quiz,flash,story,step,memory,slider,check,dash,survey=cards
    a=Session(quiz); a.event("value",0,1,(0,2)); assert a.state==1 and a.view()[2][1]["text"]==1
    a=Session(flash); assert not a.view()[2][1]["visible"]; a.event("tap",0,1,(0,True)); assert a.view()[2][1]["visible"]
    a=Session(story); a.event("tap",1,1,(0,1)); assert a.state==1 and a.view()[2][2]["visible"]
    a=Session(story); a.event("tap",2,1,(0,2)); assert a.state==2 and a.view()[2][3]["visible"]
    a=Session(step); a.event("tap",0,1,(0,True)); assert a.keyframe==7
    a.event("timer",0,2); assert a.state==1
    a.event("timer",0,3); assert a.state==2 and a.keyframe==5
    a=Session(memory); b=Session(memory); i=a.eval()[0]; assert i==b.eval()[0]
    a.event("tap",0,1,(1,i)); a.event("tap",0,2,(1,i+2))
    assert a.overlay[0][i]==a.overlay[0][i+2]==1 and a.overlay[3]==1
    a=Session(slider); a.event("value",0,1,(0,70)); a.event("value",0,2,(1,3))
    assert a.view()[2][2]["scale"]==35 and a.view()[2][2]["position"]==3
    a=Session(check); a.event("value",0,1,(0,True)); a.event("value",1,2,(1,"Power checked"))
    a.event("value",2,3,(2,4))
    p=a.preview()
    assert p.values==((0,True),(1,"Power checked"),(2,4))
    assert not a.confirm(p,False)
    reply=a.confirm(p,True)
    assert a.snapshot==check.bytes() and a.parent==Session(check).parent
    a.close(); assert a.overlay==[] and a.view()[0]=="static"
    return len(reply)

def boundary(cards):
    _,_,_,_,_,slider,check,_,survey=cards
    # Only synthetic, bounded, local negative-contract checks. No production decoder fed inputs.
    loop=replace(slider,blocks=(("add",("#0",1)),))
    assert Session(loop).view()[0]=="static"
    assert Session(slider,Limits(steps=1)).view()[0]=="static"
    assert Session(check,Limits(local_cells=1)).view()[0]=="static"
    wrong=replace(slider,binds=((2,"scale","$12"),))
    assert Session(wrong).view()[0]=="static"
    hidden=replace(check,binds=check.binds+((3,"visible",False),))
    a=Session(hidden); a.event("value",1,1,(1,"Not displayed")); assert a.preview() is None
    a=Session(check); a.event("value",0,1,(0,True)); p=a.preview()
    assert a.confirm(Preview(p.parent,((1,"Unshown"),)),True) is None
    a.event("value",1,2,(1,"Changed")); assert a.confirm(p,True) is None
    a=Session(slider,Limits(events_per_tick=2)); [a.event("value",0,1,(0,70)) for _ in range(3)]
    assert a.view()[0]=="static"
    a=Session(check); txt="Display <North & East> only"; a.event("value",1,1,(1,txt))
    assert a.overlay[1]==txt and "&lt;North &amp; East&gt;" in inert_preview(a.overlay[1])
    a.event("value",1,2,(1,"$0")); assert a.view()[2][3]["text"]=="$0"
    cannot_execute=replace(check,blocks=(("add",("$1",1)),))
    assert Session(cannot_execute).view()[0]=="static"
    a=Session(survey); a.event("value",1,1,(1,51)); assert a.view()[0]=="static"
    return 12

def widget_rows():
    # All controls are bounded behavioral modifiers on ordinary drawing.
    return (
        ("slider","slider","num",50,100,(("line","Track"),("circle","Thumb"),("text","Value"))),
        ("toggle","toggle","bool",False,1,(("rect","Track"),("circle","Thumb"))),
        ("checkbox","toggle","bool",False,1,(("rect","Box"),("polyline","Check"))),
        ("text-field","text","text","",24,(("rect","Box"),("text","Text"))),
        ("number","number","num",0,100,(("rect","Box"),("text","Number"))),
        ("button","button","bool",False,1,(("rect","Button"),("text","Label"))),
        ("selector","selector","enum",0,2,(("rect","Choice"),("text","Label"),("polyline","Arrow"))),
        ("date","date","time",0,365,(("rect","Date"),("text","Day"))),
        ("tap","tap","bool",False,1,(("circle","Tap"),)),
        ("drag-point","drag-point","num",10,100,(("circle","Point"),("line","Axis"))),
        ("drag-path","drag-path","num",10,100,(("polyline","Path"),("circle","Thumb"))),
        ("hover","hover","bool",False,1,(("rect","Target"),("text","Hint"))),
        ("reveal","reveal","bool",False,1,(("rect","Card"),("text","Hint"))),
    )

def widget_check(row):
    name,w,k,start,hi,parts=row
    props=((len(parts)-1,"visible","$0"),) if k=="bool" else ((len(parts)-1,"text","$0"),)
    c=card(name,(Tag("value",k,start,0,hi),),anchor(*parts),widgets=((0,w,0),),binds=props)
    a=Session(c)
    assert a.view()[0]=="interactive"
    v=not start if k=="bool" else "Exercise" if k=="text" else start+1
    a.event("value",0,1,(0,v))
    assert a.overlay[0]==v and a.view()[0]=="interactive"
    old_shapes=a.c.shapes
    after=replace(c,widgets=(),binds=())
    assert c.static_bytes()==after.static_bytes() and a.c.shapes==old_shapes
    n,l,m=map(len,c.parts())
    return name,len(c.static_bytes()),m,len(c.bytes())-len(c.static_bytes()),len(c.bytes())

def main(out=None):
    cards=corpus()
    for c in cards:
        assert Session(c).view()[0]=="interactive",c.name
        if out:
            out.mkdir(parents=True,exist_ok=True)
            (out/f"card-{cards.index(c)+1:02}.svg").write_text(shapes(c.shapes),encoding="utf-8")
        n,l,m=map(len,c.parts())
        print("CARD",c.name,len(c.static_bytes()),l,m,len(c.bytes()))
    print("BEHAVIOR | STATIC | MODIFIERS | ALL INCREMENT | TOTAL")
    for row in widget_rows(): print(*widget_check(row))
    checklist_reply=positive(cards)
    print("CHECKLIST reply / full card / saved",checklist_reply,len(cards[6].bytes()),len(cards[6].bytes())-checklist_reply)
    sizes,phrases,compact,stats=survey_run(cards[-1])
    s=len(cards[-1].bytes())
    print("SURVEY form",s,"reply",min(sizes),max(sizes),"responses",sum(sizes),"total",s+sum(sizes),
          "free text replies",sum(phrases),"with same card",s+sum(phrases),
          "coded text only",sum(compact),"with same card",s+sum(compact),
          "tally",dict(stats.damage),stats.homes,stats.need)
    key,deltas,redraw=telem_run(cards[-2])
    print("TELEM card",len(cards[-2].bytes()),"keyframe",key,"updates",len(deltas),sum(deltas),
          "total",len(cards[-2].bytes())+key+sum(deltas),"repeat cards",sum(redraw),
          "repeat including initial",len(cards[-2].bytes())+sum(redraw))
    print("BOUNDARY assertions:",boundary(cards))

if __name__=="__main__":
    import sys
    main(Path(sys.argv[1]) if len(sys.argv)>1 else None)
