"""Offline policy and contrast vectors for S1, not a runtime palette loader."""
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def ratio(a, b):
    def luminance(rgb):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", rgb):
            raise ValueError("RGB")
        cs = [int(rgb[i:i+2],16)/255 for i in (1,3,5)]
        rs = [c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in cs]
        return sum(c*w for c,w in zip(rs,(.2126,.7152,.0722)))
    low, high = sorted((luminance(a),luminance(b)))
    return (high + .05)/(low + .05)


def select(policy, default, request, known):
    policy = {"kind":"any"} if policy is None else policy
    kind = policy.get("kind")
    ids = policy.get("ids")
    if kind=="any" and set(policy)=={"kind"}:
        ids=known
    elif (set(policy)=={"kind","ids"} and isinstance(ids,list)
          and all(type(i) is int and 1 <= i <= 16383 for i in ids)
          and sorted(set(ids))==ids
          and ((kind=="fixed" and len(ids)==1) or (kind=="curated" and 2<=len(ids)<=8))):
        if default not in ids:
            return [None,True]
    else:
        return [None,True]
    if request is not None and request in ids and request in known:
        return [request,False]
    if default in ids and default in known:
        return [default,request is not None]
    return [None,True]


def run():
    v=json.loads((HERE/"palette-vectors.json").read_text())
    p=json.loads((ROOT/"docs/review/wp1/palettes.json").read_text())
    assert v["provisional"] and p["provisional"]
    assert p["roles"]==["canvas","surface","text","accent","secondary"]
    for c in v["cases"]:
        assert select(c["policy"],c["default"],c["request"],v["known"])==c["expected"],c["name"]
    for c in v["contrast"]:
        assert abs(ratio(c["a"],c["b"])-c["ratio"])<1e-10,c
    table=[]
    for name, variants in p["palettes"].items():
        assert set(variants)=={"dark","light"}
        row=[name]
        for appearance in ("dark","light"):
            colors=variants[appearance]
            assert len(colors)==5
            scores=[ratio(bg,fg) for bg in colors[:2] for fg in colors[2:]]
            assert min(scores)>=4.5,(name,appearance,scores)
            row.append(f"{min(scores):.2f}:1")
        table.append(row)
    assert len(table)==13
    print(f"{len(v['cases'])} palette selection cases; {len(table)} pair palettes "
          f"× 2 appearances × 6 foreground/background combinations passed.")
    return table


if __name__ == "__main__":
    for row in run():
        print("| " + " | ".join(row) + " |")
