"""WP2 offline reference for a proposal, never imported by app code."""
import hashlib
from datetime import date
from dataclasses import dataclass
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def need(ok):
    if not ok:
        raise ValueError("provisional form admission")


def u(n):
    need(type(n) is int and 0 <= n < 2**64)
    out = bytearray()
    while n >= 128:
        out.append(n % 128 + 128)
        n //= 128
    return bytes(out + bytes((n,)))


def s(n):
    return u(2*n if n >= 0 else -2*n-1)


def counted(b):
    return u(len(b)) + b


MAX_STRING_BYTES = 8 * 1024
MAX_RECORD_BYTES = 64 * 1024


def txt(v):
    b = v.encode("utf-8")
    need(len(b) <= MAX_STRING_BYTES)
    return b


class R:
    def __init__(self, b):
        self.b = b
        self.i = 0

    def take(self, n):
        need(0 <= n <= len(self.b)-self.i)
        start = self.i
        self.i += n
        return self.b[start:self.i]

    def byte(self):
        return self.take(1)[0]

    def uint(self):
        start = self.i
        v = 0
        for i in range(10):
            b = self.byte()
            v |= (b & 127) << (7*i)
            if b < 128:
                need(u(v) == self.b[start:self.i])
                return v
        raise ValueError("bad varint")

    def sint(self):
        v = self.uint()
        return -(v//2)-1 if v & 1 else v//2

    def str(self):
        n = self.uint()
        need(n <= MAX_STRING_BYTES)
        return self.take(n).decode("utf-8")

    def end(self):
        need(self.i == len(self.b))


@dataclass
class TableBudget:
    """Admission counters shared by all tables in one record."""
    rows: int = 0
    cells: int = 0

    def charge_rows(self, n):
        self.rows += n
        need(self.rows <= 256)

    def charge_cells(self, n):
        self.cells += n
        need(self.cells <= 4096)


def pack_type(t, v, nested=False, budget=None):
    if t == 1:
        return txt(v)
    if t in (2,3,5):
        return s(v)
    if t == 4:
        need(0 <= v[0] <= 1439 and v[1] in (0,1,2))
        return u(v[0]) + bytes([v[1]])
    if t == 6:
        code, day = v
        need(10000101 <= day <= 99991231)
        date(day//10000, day//100%100, day%100)
        return u(code) + u(day)
    if t == 7:
        need(abs(v[0]) <= 9_000_000 and abs(v[1]) <= 18_000_000)
        return s(v[0])+s(v[1])
    if t == 8:
        need(not nested)
        budget.charge_rows(len(v))
        return u(len(v))+b"".join(pack_fields(row, 32, True, budget) for row in v)
    if t == 9:
        need(v in (0,1))
        return bytes([v])
    if t == 10:
        need(len(v) <= 64 and all(i > 0 for i in v) and sorted(set(v)) == v)
        return u(len(v))+b"".join(u(i) for i in v)
    if t == 11:
        name, position, stamp = v
        need(bool(name) and len(txt(name)) <= 128 and len(txt(position)) <= 128)
        return counted(txt(name))+counted(txt(position))+s(stamp)
    if t == 13:
        return u(v)
    need(t in (12, 14) or 15 <= t <= 255)
    return bytes.fromhex(v)


def pack_fields(items, limit, nested, budget):
    need(len(items)<=limit)
    if nested:
        budget.charge_cells(len(items))
    prev=0
    out=bytearray(u(len(items)))
    for f,t,v in items:
        need(f > prev)
        prev=f
        out.extend(u(f)+bytes([t])+counted(pack_type(t,v,nested,budget)))
    return bytes(out)


def unpack_type(t,b,nested,budget):
    r=R(b)
    if t==1:
        need(len(b)<=MAX_STRING_BYTES)
        return b.decode("utf-8")
    if t in (2,3,5):
        v=r.sint()
    elif t==4:
        v=[r.uint(), r.byte()]
    elif t==6:
        v=[r.uint(),r.uint()]
    elif t==7:
        v=[r.sint(),r.sint()]
    elif t==8:
        need(not nested)
        n=r.uint()
        need(n<=256 and n<=len(b)-r.i)
        budget.charge_rows(n)
        v=[unpack_fields(r, 32, True, budget) for _ in range(n)]
        # A cell with intact framing may deliberately be an opaque error sentinel.
        # Validate the table structurally without re-encoding its interpreted cells.
        r.end()
        return v
    elif t==9:
        v=r.byte()
    elif t==10:
        n=r.uint()
        need(n<=64 and n<=len(b)-r.i)
        v=[r.uint() for _ in range(n)]
    elif t==11:
        v=[r.str(),r.str(),r.sint()]
    elif t==13:
        v=r.uint()
    elif t in (12, 14) or 15<=t<=255:
        return b.hex()
    else:
        raise ValueError("invalid type")
    r.end()
    pack_type(t,v,nested,budget)
    return v


def unpack_fields(r,limit,nested,budget):
    n=r.uint()
    need(n<=limit and n<=(len(r.b)-r.i)//3)
    if nested:
        budget.charge_cells(n)
    prev=0
    result=[]
    for _ in range(n):
        f,t,ln=r.uint(),r.byte(),r.uint()
        need(f>prev)
        prev=f
        raw=r.take(ln)
        try:
            v=unpack_type(t,raw,nested,budget)
        except ValueError:
            v={"malformed":raw.hex()}
        result.append([f,t,v])
    return result


def check_binding(binding, form_id):
    if binding is None:
        need(1 <= form_id <= 255)
        return
    dictionary, version, digest = binding
    core = dictionary == 4 and version > 1 and 1 <= form_id <= 255
    third_party = dictionary >= 256 and version > 0 and form_id >= 256
    need((core or third_party) and len(bytes.fromhex(digest)) == 32)


def pack_record(rec):
    d=rec.get("dictionary")
    marker=rec.get("drill")
    out=bytearray([2, int(d is not None) | (2 if marker is not None else 0) | (4 if rec.get("fallback") else 0)])
    f=rec["form"]
    check_binding(d, f)
    if d is not None:
        out.extend(u(d[0])+u(d[1])+bytes.fromhex(d[2]))
    need(rec["edition"]>0)
    out.extend(u(f)+u(rec["edition"]))
    if marker is not None:
        need(marker in (1,2,3))
        out.append(marker)
    out.extend(pack_fields(rec["fields"],256,False,TableBudget()))
    need(len(out)<=MAX_RECORD_BYTES)
    return bytes(out)


def unpack_record(b):
    need(len(b)<=MAX_RECORD_BYTES)
    r=R(b)
    need(r.byte()==2)
    flags=r.byte()
    d=[r.uint(),r.uint(),r.take(32).hex()] if flags&1 else None
    f,e=r.uint(),r.uint()
    check_binding(d, f)
    need(e > 0)
    rec={"form":f,"edition":e}
    if d is not None:
        rec["dictionary"]=d
    if flags&2:
        rec["drill"]=r.byte()
    if flags&4:
        rec["fallback"]=True
    rec["fields"]=unpack_fields(r,256,False,TableBudget())
    r.end()
    return rec


def drill_state(rec, slot=None):
    marker = rec.get("drill")
    if marker not in (1, 2, 3) or slot is not None:
        return "unclassified"
    return ("real", "exercise", "test")[marker-1]


def enum_state(value, known_versions):
    code, edition = value
    return "label available" if code in known_versions.get(edition, ()) else "numeric only"


def header_state(rec, installed=None, installed_forms=()):
    """Check the fixture's tiny installed dictionary, not any registry policy."""
    binding = rec.get("dictionary")
    if binding:
        ns, version, digest = binding
        installed = installed or {}
        if (ns, version) not in installed:
            return "unknown form"
        if installed[ns, version] != digest:
            return "pin mismatch"
        if (ns, version, rec["form"], rec["edition"]) in installed_forms:
            return "known layout"
        return "unknown form"
    if rec["form"]!=1:
        return "unknown form"
    if rec["edition"]!=1:
        return "unknown edition"
    return "known layout"


def field_target(selector, records):
    form, edition, field = selector
    matched = [rec for rec in records if rec["form"] == form and rec["edition"] == edition]
    if len(matched) != 1:
        return "unresolved"
    item = next((x for x in matched[0]["fields"] if x[0] == field), None)
    return ("single field" if item is not None
            and item[1] in (1, 2, 3, 4, 5, 6, 7, 9, 11, 13)
            and not isinstance(item[2], dict) else "unresolved")


def ref(rel, identity, selector=None):
    n=len(identity)
    need(rel>=0 and n in (4,5,6,8))
    if rel in (7,8) or selector is not None:
        need(n==8)
    b=(min(rel,7)<<5)|({4:0,5:1,6:2,8:3}[n]<<3)|(2 if selector else 0)
    out=bytes([b])+(u(rel-7) if rel>=7 else b"")+identity
    if selector is not None:
        need(len(selector) == 3 and min(selector)>0)
        out+=counted(b"\x07"+b"".join(u(v) for v in selector))
    return out


def check_core_bindings():
    fixtures = json.loads((HERE.parent / "freeze/form-dictionary-bindings.json").read_bytes())
    for case in fixtures["cases"]:
        raw = bytes.fromhex(case["body_hex"])
        if raw[0] == 1:
            assert raw == bytes.fromhex("0100010107000857314157")
            continue
        rec = unpack_record(raw)
        assert pack_record(rec) == raw
        ns, version, digest = rec["dictionary"]
        data = fixtures["dictionary_files"][case["installed"]].encode()
        dictionary = json.loads(data)
        assert (ns, version) == (dictionary["id"], dictionary["version"]) == (4, 2)
        actual = hashlib.sha256(data).hexdigest()
        layouts = [(ns, version, f["id"], f["edition"]) for f in dictionary["forms"]]
        state = header_state(rec, {(ns, version): actual}, layouts)
        if actual != digest:
            assert state == "pin mismatch"
            assert case["expected"] == "rejected" and case["label"] is None
            continue
        assert state == "known layout"
        form, = (f for f in dictionary["forms"] if (f["id"], f["edition"]) == (rec["form"], rec["edition"]))
        field, = (f for f in form["fields"] if f["id"] == rec["fields"][0][0])
        assert (case["expected"], case["label"]) == ("accepted", field["label"])


def main():
    check_core_bindings()
    v=json.loads((HERE/"vectors.json").read_text())
    assert v["provisional"] is True
    for row in v["records"]:
        raw=bytes.fromhex(row["hex"])
        rec=row["record"]
        assert pack_record(rec)==raw,(row["name"],pack_record(rec).hex())
        assert unpack_record(raw)==rec,row["name"]
        assert header_state(rec)==row["view"],row["name"]
        for n in range(len(raw)):
            try:
                unpack_record(raw[:n])
            except ValueError:
                continue
            raise AssertionError((row["name"],n))
    for row in v["degraded"]:
        assert unpack_record(bytes.fromhex(row["hex"]))==row["expected"],row["name"]
    for raw in v["reject"]:
        try:
            unpack_record(bytes.fromhex(raw))
        except ValueError:
            continue
        raise AssertionError(raw)
    for row in v.get("views", []):
        rec=unpack_record(bytes.fromhex(row["hex"]))
        if "installed" in row:
            ns, version, digest = row["installed"]
            result=header_state(rec,{(ns, version):digest})
        elif "table_version" in row:
            result=enum_state(rec["fields"][0][2],{row["table_version"]:{7}})
        else:
            result=drill_state(rec,row.get("slot"))
        assert result==row["expected"],row["name"]
    for row in v["refs"]:
        raw=ref(row["relation"],bytes.fromhex(row["id"]),row.get("selector"))
        assert raw.hex()==row["hex"],(row["name"],raw.hex())
    for row in v["ref_selection"]:
        records = [unpack_record(bytes.fromhex(x)) for x in row["records"]]
        assert field_target(row["selector"],records)==row["expected"],row["name"]
    # No header or selector growth for an ordinary legacy 4-byte ACK.
    assert 3+1+1+len(ref(4,bytes(4)))+2==12
    base=pack_record({"form":1,"edition":1,"fields":[]})
    assert unpack_record(bytes([2,0xf8])+base[2:])==unpack_record(base)
    print(f"WP2 provisional: {len(v['records'])} exact record vectors and all prefix truncations; "
          f"{len(v['degraded'])} local degradations; {len(v['reject'])} record rejections; {len(v['refs'])} REF entries.")


if __name__=="__main__":
    main()
