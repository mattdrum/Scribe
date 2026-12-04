"""ADR 0017 section H: example diagrams, byte costs and conformance vectors for the GRAPH op. Generic ICS roles, fictional stations, W1AW only."""
import json
import graphkit as gk, mathkit as mk
N = lambda label, shape=None, **kw: dict(label=label, shape=shape, **kw)
E = lambda a, b, label=None, **kw: dict(dict(a=a, b=b), **({"label": label} if label else {}), **kw)
EXAMPLES = []
def add(eid, title, g, note=""): EXAMPLES.append((eid, title, g, note))
add("flow", "Flowchart: inbound message handling", gk.Graph(1, [N("Message\nreceived", 1), N("Valid\nformat?", 2), N("Request\nrepeat"), N("Log message", 5), N("Priority?", 2), N("Relay now"), N("Queue for\nnext net"), N("Confirm\ndelivery", 3), N("Done", 1)],
    [E(0, 1), E(1, 3, "yes"), E(1, 2, "no"), E(2, 0), E(3, 4), E(4, 5, "urgent"), E(4, 6, "routine"), E(5, 7), E(6, 7), E(7, 8)], title="Inbound message"))
add("ics", "ICS organization chart", gk.Graph(2, [N("Incident\nCommander"), N("Safety\nOfficer"), N("Public Info\nOfficer"), N("Liaison\nOfficer"), N("Operations\nSection Chief"), N("Planning\nSection Chief"), N("Logistics\nSection Chief"), N("Finance/Admin\nSection Chief"),
    N("Comms Unit\nLeader"), N("Staging Area\nManager"), N("Resources Unit\nLeader"), N("Radio Operators\n(group)")],
    [E(0, 1), E(0, 2), E(0, 3), E(0, 4), E(0, 5), E(0, 6), E(0, 7), E(4, 9), E(5, 10), E(6, 8), E(8, 11)], title="Incident organization"))
add("net", "Net topology (star with simplex links)", gk.Graph(3, [N("Net Control\nW1AW", 16), N("Repeater R1", 17), N("STN-1", 16), N("STN-2", 16), N("STN-3", 16), N("STN-4", 16), N("Logger", 25)],
    [E(0, 1, ends=2), E(0, 2, ends=2), E(0, 3, ends=2), E(0, 4, ends=2), E(0, 5, ends=2), E(0, 6, ends=2), E(2, 3, "simplex", ends=2, lstyle=64), E(4, 5, "simplex", ends=2, lstyle=64)], hub=True, title="Evening net"))
add("station", "Station block diagram", gk.Graph(4, [N("Microphone", 24), N("Power supply\n13.8 V", 28), N("Computer", 25), N("Transceiver", 16), N("Amplifier", 18), N("SWR meter", 0), N("Lightning\narrestor", 0), N("Antenna", 17), N("Speaker", 23)],
    [E(0, 3), E(1, 3, lstyle=86), E(2, 3, ends=2, lstyle=0), E(3, 4), E(4, 5), E(5, 6), E(6, 7), E(3, 8, lstyle=0)], title="Home station"))
add("chain", "Signal chain: superheterodyne receiver", gk.Graph(5, [N("Antenna", 17), N("Preselector", 20), N("LNA", 18), N("Mixer", 19), N("LO", 21), N("IF filter", 20), N("IF amp", 18), N("Detector", 0), N("AF amp", 18), N("Speaker", 23)],
    [E(0, 1), E(1, 2, "-1 dB"), E(2, 3, "+20 dB"), E(4, 3), E(3, 5, "-6 dB"), E(5, 6), E(6, 7, "+40 dB"), E(7, 8), E(8, 9, "+30 dB")], title="Receiver"))
add("state", "State machine: net session", gk.Graph(6, [N("", 14), N("Idle"), N("Calling"), N("Connected"), N("Closing"), N("", 15)],
    [E(0, 1), E(1, 2, "call"), E(2, 3, "ack"), E(2, 1, "timeout"), E(3, 3, "data / ack"), E(3, 4, "end"), E(4, 1, "closed"), E(4, 5, "power off")], title="Net session"))
DEMO = lambda **kw: gk.Graph(0, [N("A"), N("B"), N("C"), N("D"), N("E"), N("F"), N("G")], [E(0, 1), E(0, 2), E(1, 3), E(2, 3), E(0, 4), E(3, 5), E(4, 5), E(5, 6)], **kw)

def hand_bytes(g, G):
    """the same drawing as ordinary ops: each node shape and each edge as POLYLINEs (op + count + 2 B per point; arrowhead 8 B), every label as a TEXT op"""
    tot = 0
    for i, nd in enumerate(G["nodes"]):
        for pts, closed, f in gk.shape_paths(g.node_shape(i), nd["cx"], nd["cy"], nd["w"], nd["h"]): tot += 2 + 2 * (len(pts) + (1 if closed else 0))
        lab = g.nodes[i].get("label")
        if lab:
            for ln in lab.split("\n"): tot += 1 + 2 + 1 + len(ln.encode())
    for k, ed in enumerate(g.edges):
        tot += 2 + 2 * len(G["routes"][k]) + 8
        if ed.get("label"): tot += 1 + 2 + 1 + len(ed["label"].encode())
    return tot
def cost(eid):
    e = next(x for x in EXAMPLES if x[0] == eid); g = e[2]; G = gk.layout(g); pay = gk.encode(g); op = gk.op_size(g) + 2          # + 2 B anchor
    ft = gk.fallback_text(g)
    return dict(id=eid, title=e[1], nodes=len(g.nodes), edges=len(g.edges), payload_bytes=len(pay), op_bytes=op, text_bytes=len(ft.encode()), text_op_bytes=len(ft.encode()) + 4, hand_bytes=hand_bytes(g, G), W=G["W"], H=G["H"], crossings=G["crossings"], layers=G["layers"])
def geometry_json(g, G):
    return dict(nodes=[[nd["cx"], nd["cy"], nd["w"], nd["h"]] for nd in G["nodes"]], routes=[[list(p) for p in r] for r in G["routes"]], labels=[list(p) for p in G["labels"]], size=[G["W"], G["H"]], crossings=G["crossings"], layers=G["layers"], reversed=G["reversed"])
def vectors():
    out = []; seen = set()
    def add_v(name, g, note=""):
        if name in seen: return
        seen.add(name); G = gk.layout(g); pay = gk.encode(g); back = gk.decode(pay); assert gk.encode(back) == pay, name
        out.append(dict(name=name, note=note, payload=pay.hex(), bytes=len(pay), description=gk.describe(g, G), fallback=gk.fallback_text(g), geometry=geometry_json(g, G)))
    for eid, title, g, note in EXAMPLES: add_v("example_" + eid, g)
    for d in (0, 1, 2, 3): add_v("demo_layered_%s" % gk.DIRS[d], DEMO(algo=0, dir=d))
    add_v("demo_tree", DEMO(algo=1)); add_v("demo_grid", DEMO(algo=2, cols=3)); add_v("demo_grid_colmajor", DEMO(algo=2, dir=1, cols=3)); add_v("demo_circle", DEMO(algo=4)); add_v("demo_circle_hub", DEMO(algo=4, hub=True))
    add_v("demo_straight", DEMO(algo=0, route=1)); add_v("demo_curved", DEMO(algo=0, route=2))
    pos = gk.Graph(0, [dict(label="A", pos=(0, 0)), dict(label="B", pos=(40, 0)), dict(label="C", pos=(20, 25)), dict(label="D")], [E(0, 1), E(0, 2), E(1, 2), E(2, 3)], algo=3)
    add_v("explicit_pinned_and_free", pos); add_v("explicit_orthogonal", gk.Graph(0, [dict(label="A", pos=(0, 0)), dict(label="B", pos=(30, 20))], [E(0, 1)], algo=3))
    L = lambda n, ed, **kw: gk.Graph(0, [N(chr(65 + i)) for i in range(n)], ed, **kw)
    add_v("chain3", L(3, [E(0, 1), E(1, 2)])); add_v("single", L(1, [])); add_v("two_components", L(4, [E(0, 1), E(2, 3)])); add_v("self_loop", L(2, [E(0, 0), E(0, 1)])); add_v("cycle3", L(3, [E(0, 1), E(1, 2), E(2, 0)]))
    add_v("multi_edge", L(2, [E(0, 1), E(0, 1, "again")])); add_v("long_edge", L(4, [E(0, 1), E(1, 2), E(2, 3), E(0, 3)])); add_v("crossing", L(4, [E(0, 3), E(1, 2), E(0, 2), E(1, 3)]))
    add_v("diamond", L(4, [E(0, 1), E(0, 2), E(1, 3), E(2, 3)])); add_v("wide_fan", L(6, [E(0, i) for i in range(1, 6)])); add_v("tree_forest", L(5, [E(0, 1), E(0, 2), E(3, 4)], algo=1)); add_v("tree_cross_link", L(4, [E(0, 1), E(0, 2), E(1, 3), E(2, 3)], algo=1))
    add_v("circle5", L(5, [E(i, (i + 1) % 5) for i in range(5)], algo=4)); add_v("grid_2x3", L(6, [E(0, 1), E(1, 2), E(3, 4), E(0, 3)], algo=2, cols=3))
    add_v("labels_utf8", gk.Graph(0, [N("Étude"), N("Ωmega")], [E(0, 1, "→")]))
    return out
def pav_vectors():
    cases = [([0, 0, 0], [10, 10]), ([5, 3, 4], [10, 10]), ([0, 100, 20], [10, 10]), ([7], []), ([30, 0], [20])]
    return [dict(desired=d, spacing=s, result=gk.pav(d, s)) for d, s in cases]
if __name__ == "__main__":
    for e in EXAMPLES:
        c = cost(e[0]); print("%-8s nodes %2d edges %2d payload %3d op %3d text %4d hand %5d  %dx%d cross %s layers %s" % (c["id"], c["nodes"], c["edges"], c["payload_bytes"], c["op_bytes"], c["text_bytes"], c["hand_bytes"], c["W"], c["H"], c["crossings"], c["layers"]))
    v = vectors(); print(len(v), "vectors", pav_vectors())
