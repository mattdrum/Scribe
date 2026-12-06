"""Independent, offline WP1 proposal vectors; never imported by SCRIBE."""
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def u(n):
    if not 0 <= n <= (1 << 64) - 1:
        raise ValueError("u64")
    out = []
    while n >= 128:
        out.append((n & 127) | 128)
        n >>= 7
    return bytes(out + [n])


def blob(b):
    return u(len(b)) + b


def encode(kind, val):
    if kind == "rsv":
        a, b, c = val // 100, val // 10 % 10, val % 10
        if not (1 <= a <= 5 and 1 <= b <= 9 and 1 <= c <= 5):
            raise ValueError("RSV")
        return u(val)
    if kind == "calls":
        if not 1 <= len(val) <= 32:
            raise ValueError("call count")
        if any(not re.fullmatch(r"[A-Z0-9/]{1,16}", c) for c in val):
            raise ValueError("callsign alphabet/length")
        return blob(u(len(val)) + b"".join(blob(c.encode()) for c in val))
    if kind == "flags":
        return u(val)
    if kind == "states":
        if not 1 <= len(val) <= 64:
            raise ValueError("state count")
        prev = 0
        for item, state in val:
            if not prev < item <= 255:
                raise ValueError("item order/range")
            prev = item
        return blob(u(len(val)) + b"".join(u(i) + u(s) for i,s in val))
    if kind == "drill":
        if val not in (1,2,3):
            raise ValueError("unknown: do not author as real")
        return u(199 << 2) + u(val)
    if kind == "art":
        slot, art_kind, ref = val
        if not 223 <= slot <= 230 or not 1 <= art_kind <= 4:
            raise ValueError("art slot/kind")
        if art_kind == 4:
            ref = bytes.fromhex(ref)
            if len(ref) != 8:
                raise ValueError("art hash")
        else:
            if not 0 <= ref <= 65535:
                raise ValueError("art reference")
            ref = u(ref)
        return u((slot << 2) | 2) + blob(u(art_kind) + ref)
    if kind in ("frame","date"):
        if val not in (1,2,3,4):
            raise ValueError("switch selection")
        return u(15 if kind == "frame" else 12) + u(val)
    if kind == "net_flags":
        if not 0 <= val <= 31:
            raise ValueError("net flags reserved")
        return bytes([val])
    raise ValueError("test type")


class Reader:
    def __init__(self, b):
        self.b = b
        self.i = 0

    def take(self, n):
        if n > len(self.b)-self.i:
            raise ValueError("truncated")
        r = self.b[self.i:self.i+n]
        self.i += n
        return r

    def uint(self):
        start = self.i
        val = 0
        for i in range(10):
            byte = self.take(1)[0]
            val |= (byte & 127) << (7*i)
            if byte < 128:
                if u(val) != self.b[start:self.i]:
                    raise ValueError("nonminimal proposal writer")
                return val
        raise ValueError("overflow")

    def done(self):
        if self.i != len(self.b):
            raise ValueError("trailing")


def decode(kind, b):
    r = Reader(b)
    if kind in ("rsv", "flags"):
        val = r.uint()
    elif kind in ("calls", "states"):
        inner = Reader(r.take(r.uint()))
        n = inner.uint()
        if not 1 <= n <= (32 if kind=="calls" else 64):
            raise ValueError("count")
        val = [inner.take(inner.uint()).decode("ascii") if kind=="calls"
               else [inner.uint(),inner.uint()] for _ in range(n)]
        inner.done()
    elif kind == "art":
        key = r.uint()
        if key % 4 != 2:
            raise ValueError("art class")
        inner = Reader(r.take(r.uint()))
        ik = inner.uint()
        val = [key >> 2, ik, inner.take(8).hex() if ik==4 else inner.uint()]
        inner.done()
    elif kind in ("drill","date","frame"):
        key, val = r.uint(), r.uint()
        if key != {"drill":199 << 2,"date":12,"frame":15}[kind]:
            raise ValueError("key")
    elif kind == "net_flags":
        val = r.take(1)[0] & 31
    else:
        raise ValueError("kind")
    r.done()
    encode(kind, val)  # validate bounded domain independently of framing
    return val


def alias_check():
    adr=(ROOT/"docs/adr/0013-template-registry-v1.md").read_text()
    aliases=adr.split("### 5.3",1)[1].split("**How the split",1)[0]
    sets=adr.split("### 7.1",1)[1].split("**Rules for styles:",1)[0]
    by_set={}
    for line in sets.splitlines():
        if line.startswith("| ") and re.search(r"\| 1 [a-z]",line):
            _, name, styles, *_ = [v.strip() for v in line.split("|")]
            by_set[name] = {int(m[1]):m[2] for m in re.finditer(r"(\d+) ([^,]+)",styles)}
    expected=json.loads((HERE/"aliases.json").read_text())
    fix={11:3,12:3,13:4,21:11,22:12,23:9,24:10}
    visited = set()
    for row in re.finditer(r"^\| (\d+) \| ([^|]+) \| (\d+) [^|]+\| (\d+) ",aliases,re.M):
        i, alias, template, old=row.groups()
        i,template,old=int(i),int(template),int(old)
        assert i not in visited
        visited.add(i)
        e=expected[str(i)]
        assert e[:2]==[alias.strip(),template],(i,e)
        assert by_set[e[2]][fix.get(i,old)]==e[3],(i,e)
    assert visited == set(range(1, 27)) and len(expected)==26


def run():
    data=json.loads((HERE/"vectors.json").read_text())
    assert data["provisional"] is True
    for case in data["positive"]:
        kind, val, hexbytes=case
        raw=bytes.fromhex(hexbytes)
        assert encode(kind,val)==raw,case
        assert decode(kind,raw)==val,case
        for n in range(len(raw)):
            try:
                decode(kind,raw[:n])
            except ValueError:
                continue
            raise AssertionError((case,n))
    for kind, hexbytes in data["negative"]:
        try:
            decode(kind,bytes.fromhex(hexbytes))
        except ValueError:
            continue
        raise AssertionError((kind,hexbytes))
    assert decode("net_flags",b"\xe5")==5
    alias_check()
    print(f"WP1 provisional: {len(data['positive'])} round trips + all truncations, "
          f"{len(data['negative'])} rejection cases, 26 alias-name expectations")


if __name__ == "__main__":
    run()
