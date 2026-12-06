"""Offline interactive-card research VM. No production decoder, I/O or TX.

Only trusted Python functions implement frozen candidate blocks. Card input
is inert data. This process has no production dispatch hooks. All identifiers,
cost encodings and limits here are experiments, not format allocations.
"""
from dataclasses import dataclass
from hashlib import sha256
from html import escape

I32 = 2**31 - 1
SHAPES = ("rect", "line", "circle", "text", "polyline", "group")
OPS = {
    "add": 2, "sub": 2, "mul": 2, "div": 2, "eq": 2, "lt": 2, "select": 3,
    "and": 2, "or": 2, "not": 1, "min": 2, "max": 2, "lookup": 2,
    "count": 1, "timer": 1, "random": 2, "at": 2, "put": 3,
}
WIDGETS = {
    "text": {"text"}, "number": {"num"}, "slider": {"num"}, "toggle": {"bool"},
    "button": {"bool"}, "selector": {"enum"}, "date": {"time"},
    "tap": {"bool", "enum"}, "drag-point": {"num"}, "drag-path": {"num"},
    "hover": {"bool"}, "reveal": {"bool"},
}
PROPERTIES = {"text", "values", "x", "y", "position", "color", "scale", "rotation", "path", "visible"}
TRIGGERS = {"tap", "value", "timer", "condition"}
NUMERIC = {"num", "enum", "time"}


class Reject(ValueError):
    pass


@dataclass(frozen=True)
class Limits:
    tags: int = 32
    blocks: int = 64
    binds: int = 64
    elements: int = 64
    states: int = 16
    transitions: int = 48
    steps: int = 128
    events_per_tick: int = 8
    local_cells: int = 256
    timelines: int = 8
    max_tick: int = 36_000
    inline_table: int = 32
    properties: int = 9
    widgets: int = 32
    replies: int = 32


def uint(n):
    if type(n) is not int or not 0 <= n <= I32:
        raise Reject("outside lab varint range")
    b = bytearray()
    while n >= 128:
        b.append((n & 127) | 128)
        n >>= 7
    b.append(n)
    return bytes(b)


def utf(s):
    b = s.encode("utf-8")
    if len(b) > 120:
        raise Reject("text bound")
    return uint(len(b)) + b


def datum(v):
    # Self-sized typed constant used for declarations, not compact replies.
    if v is None:
        return b"\x00"
    if type(v) is bool:
        return bytes([1+v])
    if type(v) is int:
        if not -(2**30) <= v < 2**30:
            raise Reject("constant range")
        return b"\x03" + uint(v*2 if v >= 0 else -v*2-1)
    if type(v) is str:
        if v.startswith(("$", "#")) and len(v) > 1 and v[1:].isascii() and v[1:].isdigit():
            return bytes([6 if v[0] == "$" else 7]) + uint(int(v[1:]))
        return b"\x04" + utf(v)
    if type(v) is tuple and len(v) <= 64:
        return b"\x05" + uint(len(v)) + b"".join(datum(x) for x in v)
    raise Reject("unbounded constant")


def sized(b):
    return uint(len(b)) + b


def stream(body):
    # Lab-only length accounting: 3 B container, tag and length, 2 B placeholder
    # local-range carrier ID, body, 2 B checksum budget. Never load as SCRIBE.
    return b"LC1" + b"~" + sized(b"!!"+body) + b"??"


@dataclass(frozen=True)
class Tag:
    name: str
    kind: str
    start: object
    lo: int = 0
    hi: int = 255
    unit: str = ""
    required: bool = False
    readonly: bool = False

    def validate(self, v):
        if self.kind == "bool":
            ok = type(v) is bool
        elif self.kind in NUMERIC:
            ok = type(v) is int and self.lo <= v <= self.hi
        elif self.kind == "text":
            ok = type(v) is str and len(v.encode("utf-8")) <= self.hi and (not self.required or bool(v))
        elif self.kind == "grid":
            ok = type(v) is tuple and len(v) == self.lo and all(type(x) is int and 0 <= x <= self.hi for x in v)
        else:
            ok = False
        if not ok:
            raise Reject("tag type/range/membership")
        return v


@dataclass(frozen=True)
class Card:
    name: str
    tags: tuple
    widgets: tuple = ()            # (ordinary L1 anchor index, behavior, tag index)
    blocks: tuple = ()             # (op, declared refs/literals)
    binds: tuple = ()              # (element index, property, ref/literal)
    transitions: tuple = ()        # (from, event class, trigger ID, guard, to, assignments)
    states: int = 1
    elements: int = 1
    keyframes: tuple = ()          # (state, duration in 100 ms ticks)
    reply_tags: tuple = ()
    telem: tuple = ()              # (station ident, schema id, field mask routing tuple)
    alt: str = "Interactive exercise"
    shapes: tuple = ()             # ordinary L1 elements: (kind, geometry, label)

    def parts(self):
        kinds = ("num", "bool", "enum", "time", "grid", "text")
        tags = tuple((t.name, kinds.index(t.kind), t.start, t.lo, t.hi,
                      t.unit, t.required, t.readonly) for t in self.tags)
        widgets = tuple((n, tuple(WIDGETS).index(w), tag, 0) for n,w,tag in self.widgets)
        blocks = tuple((tuple(OPS).index(op), args) for op, args in self.blocks)
        binds = tuple((n, tuple(sorted(PROPERTIES)).index(prop), v, 0) for n, prop, v in self.binds)
        transitions = tuple((a, tuple(sorted(TRIGGERS)).index(e), trig, guard, b, edits)
                            for a, e, trig, guard, b, edits in self.transitions)
        base = datum(tuple((SHAPES.index(k), geometry, label) for k, geometry, label in self.shapes))
        # One logic record (index zero); each optional modifier names it.
        # lab cost excludes future wire IDs: sized(base), sized(logic), sized(modifiers).
        logic = datum((self.name, self.alt, tags, blocks, transitions,
                       self.states, self.keyframes, self.reply_tags, self.telem))
        modifiers = datum((widgets, binds, tuple((trig,0) for trig in
                           sorted({t[2] for t in self.transitions}))))
        return sized(base), sized(logic), sized(modifiers)

    def bytes(self):
        return stream(b"".join(self.parts()))

    def static_bytes(self):
        return stream(self.parts()[0])


@dataclass(frozen=True)
class Preview:
    parent: bytes
    values: tuple


class Session:
    def __init__(self, card, limits=Limits()):
        self.c, self.limits = card, limits
        self.state = self.tick = self.events = 0
        self.frame_start = self.keyframe = 0
        self.failed = False
        self.snapshot = self.parent = b""
        self.overlay = []
        self.telemetry_base = self.telemetry_last = None
        try:
            self.check()
            self.overlay = [t.start for t in card.tags]
            self.snapshot = card.bytes()
            # Toy framed object only; not a normative SCRIBE test stream.
            self.parent = sha256(b"SCRIBE-ID1" + self.snapshot[:-2]).digest()
            self.view()
        except (Reject, ValueError, IndexError, TypeError):
            self.failed = True

    def index(self, n, count, message="out-of-scope index"):
        if type(n) is not int or not 0 <= n < count:
            raise Reject(message)
        return n

    def ref(self, v, earlier, for_logic=False):
        if not isinstance(v, str) or not v.startswith(("$", "#")):
            if for_logic and isinstance(v, str):
                raise Reject("text is not logic")
            if type(v) is tuple and len(v) > self.limits.inline_table:
                raise Reject("lookup table bound")
            return
        if not v[1:].isascii() or not v[1:].isdigit() or len(v) > 5:
            raise Reject("reference syntax")
        i = int(v[1:])
        if v[0] == "$":
            t = self.c.tags[self.index(i, len(self.c.tags))]
            if for_logic and t.kind == "text":
                raise Reject("text is not logic")
        else:
            self.index(i, earlier, "non-DAG block reference")

    def check(self):
        c, lim = self.c, self.limits
        if not (0 < c.states <= lim.states and 0 < c.elements <= lim.elements):
            raise Reject("state/element cap")
        items = (len(c.tags), len(c.blocks), len(c.binds), len(c.transitions),
                 len(c.keyframes), len(c.widgets), len(c.reply_tags))
        if any(a > b for a,b in zip(items,(lim.tags,lim.blocks,lim.binds,lim.transitions,
                                           lim.timelines,lim.widgets,lim.replies))):
            raise Reject("declaration cap")
        cost = 0
        for t in c.tags:
            if t.start is not None:
                t.validate(t.start)
            cost += t.lo if t.kind == "grid" else t.hi if t.kind == "text" else 1
        if cost > lim.local_cells:
            raise Reject("local storage cap")
        if len(c.shapes)!=c.elements or any(k not in SHAPES for k,_,_ in c.shapes):
            raise Reject("modifier must attach to an ordinary L1 element")
        for n,w,i in c.widgets:
            self.index(n,c.elements)
            t = c.tags[self.index(i,len(c.tags))]
            if t.readonly or t.kind not in WIDGETS.get(w, ()):
                raise Reject("widget type or authority")
        for i,(op,args) in enumerate(c.blocks):
            if len(args) != OPS.get(op):
                raise Reject("unknown block/arity")
            for v in args:
                self.ref(v,i,True)
        for n,prop,v in c.binds:
            self.index(n,c.elements)
            if prop not in PROPERTIES:
                raise Reject("unknown presentation property")
            self.ref(v,len(c.blocks))
            if prop != "text" and type(v) is str and v.startswith("$"):
                if c.tags[int(v[1:])].kind == "text":
                    raise Reject("display-only text cannot drive properties")
        occurrences = set()
        for a,e,trig,guard,b,edits in c.transitions:
            self.index(a,c.states)
            self.index(b,c.states)
            if e not in TRIGGERS or type(trig) is not int or not 0 <= trig <= 127 or (a,e,trig) in occurrences:
                raise Reject("unknown/ambiguous event")
            occurrences.add((a,e,trig))
            self.ref(guard,len(c.blocks),True)
            if len(edits) > lim.tags or len({i for i,_ in edits}) != len(edits):
                raise Reject("duplicate or too many edits")
            for i,v in edits:
                t=c.tags[self.index(i,len(c.tags))]
                if t.readonly or t.kind == "text":
                    raise Reject("state logic cannot write to this tag")
                self.ref(v,len(c.blocks),True)
        for st,duration in c.keyframes:
            self.index(st,c.states)
            if type(duration) is not int or not 1<=duration<=lim.max_tick:
                raise Reject("timeline bound")
        for i in c.reply_tags:
            self.index(i,len(c.tags))
        if c.telem:
            station,schema,fields = c.telem
            utf(station)
            uint(schema)
            if len(set(fields)) != len(fields):
                raise Reject("ambiguous telemetry routing")
            for i in fields:
                if not c.tags[self.index(i,len(c.tags))].readonly:
                    raise Reject("telemetry needs read-only tag")

    def value(self,v,blocks):
        if type(v) is str and v.startswith(("$","#")):
            return (self.overlay if v[0]=="$" else blocks)[int(v[1:])]
        return v

    def eval(self):
        if len(self.c.blocks)+len(self.c.binds)+max((len(t[-1])+1 for t in self.c.transitions),default=0) > self.limits.steps:
            raise Reject("evaluation budget")
        out=[]
        for op,args in self.c.blocks:
            a=tuple(self.value(x,out) for x in args)
            kind=lambda x: type(x) is int
            if op in {"add","sub","mul","div","min","max","lt","random","count","timer"} and not all(map(kind,a)):
                raise Reject("numeric block type")
            elif op in {"and","or","not"} and not all(type(x) is bool for x in a):
                raise Reject("boolean block type")
            if op=="add": v=a[0]+a[1]
            elif op=="sub": v=a[0]-a[1]
            elif op=="mul": v=a[0]*a[1]
            elif op=="div":
                if a[1] == 0: raise Reject("division by zero")
                v=a[0]//a[1]
            elif op=="eq": v=type(a[0]) is type(a[1]) and a[0]==a[1]
            elif op=="lt": v=a[0]<a[1]
            elif op=="select":
                if type(a[0]) is not bool: raise Reject("select needs bool")
                v=a[1 if a[0] else 2]
            elif op=="and": v=a[0] and a[1]
            elif op=="or": v=a[0] or a[1]
            elif op=="not": v=not a[0]
            elif op=="min": v=min(a)
            elif op=="max": v=max(a)
            elif op in {"lookup","at","put"}:
                if type(a[0]) is not tuple: raise Reject("bounded local table required")
                i=self.index(a[1],len(a[0]))
                v=a[0][i] if op!="put" else a[0][:i]+(a[2],)+a[0][i+1:]
            elif op=="count": v=a[0]+1
            elif op=="timer": v=self.tick-self.frame_start >= a[0]
            elif op=="random":
                if a[1]<1: raise Reject("random bound")
                v=(((a[0] & 0xffffffff)*1664525+1013904223)&0xffffffff)%a[1]
            else:
                raise Reject("block not in frozen candidate set")
            if type(v) is int and not -I32<=v<=I32:
                raise Reject("integer overflow")
            out.append(v)
        return out

    def project(self,blocks):
        elements=[{} for _ in range(self.c.elements)]
        for n,prop,x in self.c.binds:
            v=self.value(x,blocks)
            if prop=="visible" and type(v) is not bool:
                raise Reject("visibility must be boolean")
            elements[n][prop]=v
        return elements

    def view(self):
        if not self.failed:
            try:
                elements=self.project(self.eval())
                return "interactive", self.state, elements, self.frame_start, self.keyframe
            except (Reject, ValueError, TypeError, IndexError):
                self.failed=True
        return "static", self.c.shapes, tuple((t.name,t.start) for t in self.c.tags)

    def close(self):
        # Starts fresh if re-opened. No persistent storage is touched.
        self.overlay.clear()
        self.telemetry_base=self.telemetry_last=None
        self.telemetry_snapshot=None
        self.failed=True

    def event(self, source, trigger, tick, user=None):
        if self.failed: return
        try:
            if type(tick) is not int or not self.tick<=tick<=self.limits.max_tick:
                raise Reject("invalid relative time")
            self.events = self.events+1 if tick==self.tick else 1
            self.tick=tick
            if self.events>self.limits.events_per_tick:
                raise Reject("event flood")
            if user is not None:
                i,val=user
                tag=self.c.tags[self.index(i,len(self.c.tags))]
                if tag.readonly or not any(n==i for _,_,n in self.c.widgets):
                    raise Reject("outside local typed input")
                self.overlay[i]=tag.validate(val)
            blocks=self.eval()
            for a,e,trig,guard,b,edits in self.c.transitions:
                if (a,e,trig)!=(self.state,source,trigger): continue
                match=self.value(guard,blocks)
                if type(match) is not bool: raise Reject("transition guard must be boolean")
                if not match: break
                new=[(i,self.c.tags[i].validate(self.value(v,blocks))) for i,v in edits]
                for i,v in new: self.overlay[i]=v
                if self.state!=b:
                    self.state=b
                    self.frame_start=self.tick
                    self.keyframe=next((k for state,k in self.c.keyframes if state==b),0)
                break     # one transition per external event; never chase cycles
            self.view()
        except (Reject, ValueError, TypeError, IndexError):
            self.failed=True

    def ingest(self, station, schema, seq, base, deltas):
        # Called by trusted viewer. Card language cannot send, query or subscribe.
        if self.failed or not self.c.telem or (station,schema)!=self.c.telem[:2]:
            return False
        if type(seq) is not int or not 0<=seq<=65535 or (self.telemetry_last is not None and seq<=self.telemetry_last):
            return False    # intentionally no rollover policy in lab
        if base is not None and base!=self.telemetry_base:
            return False
        if base is not None and self.telemetry_snapshot is not None:
            expected = dict(self.telemetry_snapshot)
        else:
            expected = {}
        try:
            for key,val in deltas.items():
                i=self.c.telem[2][self.index(key,len(self.c.telem[2]))]
                expected[i]=self.c.tags[i].validate(val)
            if base is None and set(expected)!=set(self.c.telem[2]):
                return False
        except (Reject, IndexError):
            return False
        if base is None:
            self.telemetry_base=seq
            self.telemetry_snapshot=tuple(expected.items())
        self.telemetry_last=seq
        for i,val in expected.items(): self.overlay[i]=val
        self.view()
        return not self.failed

    def preview(self):
        v=self.view()
        if self.failed or v[0]!="interactive":
            return None
        displayed={
            int(ref[1:]) for n,prop,ref in self.c.binds
            if prop=="text" and type(ref) is str and ref.startswith("$")
            and v[2][n].get("visible",True)
        }
        values=[]
        for i in self.c.reply_tags:
            spec=self.c.tags[i]
            if spec.required and self.overlay[i] is None:
                return None
            if self.overlay[i]!=spec.start:
                if i not in displayed:
                    return None
                values.append((i,spec.validate(self.overlay[i])))
        return Preview(self.parent,tuple(values))

    def confirm(self, preview, clicked=False):
        # Immutable candidate bytes only; this method cannot transmit.
        if not clicked or preview is None or preview!=self.preview():
            return None
        return encode_reply(self.c,preview)


def encode_reply(card,preview):
    mask=sum(1<<i for i,_ in preview.values)
    values=[]
    for i,v in preview.values:
        t=card.tags[i]
        if t.kind in NUMERIC: values.append(uint(v-t.lo))
        elif t.kind=="bool": values.append(bytes([int(v)]))
        elif t.kind=="text": values.append(utf(v))
        else: raise Reject("grid replies not in this probe")
    # 8-byte reference selector, non-authoritative. Collector checks full ID
    # against trusted local context and rejects a missing/colliding match.
    return stream(b"r"+preview.parent[:8]+uint(mask)+b"".join(values))


def inert_preview(text):
    return "<text>"+escape(text)+"</text>"
