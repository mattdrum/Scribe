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


PAIRS=(("ink","paper",7),("headink","head",4.5),("accent","panel",4.5),
       ("muted","paper",4.5),("ink","panel",4.5),("muted","panel",4.5),
       ("accent","paper",4.5))


def colors(roles, data):
    if not isinstance(data,dict) or set(data)!=set(roles):
        raise ValueError("expected the twelve starter roles")
    if not all(isinstance(x,str) and re.fullmatch(r"#[0-9a-f]{6}",x) for x in data.values()):
        raise ValueError("not canonical opaque #rrggbb")
    return data


def resolve_appearance(roles, theme, request):
    canonical=colors(roles,theme["colors"])
    ap=theme.get("appearances",{})
    if not isinstance(ap,dict) or set(ap)-{"dark","light"}:
        raise ValueError("unsupported appearance map")
    for item in ap.values():
        colors(roles,item)
    return (ap[request],False) if request in ap else (canonical,request is not None)


def run():
    import hashlib
    v=json.loads((HERE/"palette-vectors.json").read_text())
    legacy=json.loads((ROOT/"spec/starter/starter-pack-v1.json").read_text())
    p=json.loads((ROOT/"docs/review/wp1/resubmit/theme-candidates.json").read_text())
    assert v["provisional"] and p["provisional"]
    roles=legacy["roles"]
    assert p["roles"]==roles
    legacy_by_id={t["id"]: t for t in legacy["themes"]}
    assert list(legacy_by_id)==list(range(1,15))
    assert legacy_by_id[1]["key"]=="parchment"
    bases={theme["key"]:theme for theme in legacy["themes"]}
    assert not (set(bases)&set(p["candidates"]))
    for c in v["cases"]:
        assert select(c["policy"],c["default"],c["request"],v["known"])==c["expected"],c["name"]
    for c in v["contrast"]:
        assert abs(ratio(c["a"],c["b"])-c["ratio"])<1e-10,c
    for c in v["appearance"]:
        theme={**legacy_by_id[1]}
        base=theme["colors"]
        if c["map"]=="full":
            theme["appearances"]={"dark":{**base,"bg":"#101820"}}
        elif c["map"]=="partial":
            theme["appearances"]={"dark":{"bg":"#101820"}}
        elif c["map"]=="extra":
            theme["appearances"]={"dark":{**base,"brand":"#101820"}}
        elif c["map"]=="unknown":
            theme["appearances"]={"sepia":base}
        try:
            resolved,notice=resolve_appearance(roles,theme,c["request"])
        except ValueError:
            assert c["expected"] is None,c
        else:
            assert [resolved["bg"],notice]==c["expected"],c
    keys=v["hash_object"]
    canonical=json.dumps(keys,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
    assert hashlib.sha256(canonical).hexdigest()==v["sha256"]
    table=[]
    for name, candidate in p["candidates"].items():
        base=bases[candidate["extends"]]
        variants=candidate["appearances"]
        assert set(variants)=={"dark","light"} and candidate["canonical"] in variants
        assert "id" not in candidate and set(candidate)=={"extends","canonical","appearances"}
        original={k:base[k] for k in ("fonts","weights","bg","frame","ornament","accent")}
        theme={**base,"colors":variants[candidate["canonical"]],"appearances":variants}
        assert {k:theme[k] for k in original}==original
        row=[name,base["key"]]
        for appearance in ("dark","light"):
            palette,notice=resolve_appearance(roles,theme,appearance)
            assert not notice
            scores=[ratio(palette[f],palette[b]) for f,b,_ in PAIRS]
            assert all(x>=definition[2] for x,definition in zip(scores,PAIRS)),(name,appearance,scores)
            row.append(f"{min(scores):.2f}:1")
        table.append(row)
    assert len(table)==19
    print(f"{len(v['cases'])} theme-policy, {len(v['appearance'])} appearance cases; {len(table)} candidate themes "
          f"× 2 appearances × {len(PAIRS)} role/background combinations passed.")
    return table


if __name__ == "__main__":
    for row in run():
        print("| " + " | ".join(row) + " |")
