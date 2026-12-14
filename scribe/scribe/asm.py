"""SCRIBE assembly language: a text form of the bytecode with an exact round trip.

    assemble(disassemble(stream)) == stream      (for any valid stream)

Syntax (one op per line, ';' starts a comment):

    .scribe {'caps': 1, 'libset': 1}      ; stream header: version, caps, libset (omit for bare chunks);
                                          ; add 'form': 'file' for the 8-byte file magic
    .chunk H {'w': 320, 'h': 256, 'bg': 2}
    COLOR 16, 255, 204, 0                 ; #ffcc00
    .chunk D {'pass_': 0}
    FILL 17
    RECT (10, 20), 100, 50
    SYMDEF 1, {                           ; nested op list: last argument, closed by '}'
      CIRCLE (0, 0), 8
    }

Grammar 2 adds 'grammar': 2 to .scribe, with optional 'nocrc': True and
'lite': True flags. A .msg directive carries the message fields as a Python
dict, including unknown entries as {'tag': N, 'hex': '...'} (the framed entry
bytes after the tag). Put .msg before .canvas or any chunks.

    .scribe {'version': 2, 'grammar': 2, 'caps': 0, 'libset': 1, 'nocrc': True}
    .msg {'to': [{'call': 'W1AW'}], 'from': 'K2XYZ', 'unknown': [{'tag': 10, 'hex': 'ab'}]}
    .canvas 320 256 2                     ; width, height, background
      COLOR 16, 255, 204, 0               ; palette op count comes from this list
    .chunk D {'pass_': 0}
    SSTYLE 1, {'kind': 9, 'params': {'PS': 12, 'PP': 40}}
    LSTYLE 16320
    RECT (10, 20), 100, 50

Arguments are Python literals: integers, (x, y) points (absolute coordinates; the
encoder makes them relative), lists, 'strings', hex'0a1b' bytes. Record fields can
use names: META [('TITLE', 'QSL'), ...]. A string written {'raw': '...'} is sent
uncompressed even if the STX1 coder would make it shorter."""
from __future__ import annotations
import ast
import re

from . import format as F
from . import records as RC

KV_TABLES = {"META": RC.META, "VCARD": RC.VCARD, "QSO": RC.QSO, "GEO": RC.GEOX, "APRS": RC.APRSX,
             "SCHED": RC.SCHED, "DATASET": RC.DATA}
CHUNK_FIELDS = {"H": ("w", "h", "bg"), "D": ("pass_",), "T": ("tid", "w", "h", "bg"),
                "F": ("tid", "tcrc", "values"), "G": ("page", "title"), "X": ("ext_id", "data"),
                "x": ("ext_id", "data"), "p": ("data",)}


# ------------------------------------------------------------------ disassembler
def _lit(v):
    if isinstance(v, F.RawStr):
        return "{'raw': %r}" % str(v)
    if isinstance(v, (bytes, bytearray)):
        return "hex'%s'" % bytes(v).hex()
    if isinstance(v, str):
        return repr(v)
    if isinstance(v, tuple):
        return "(" + ", ".join(_lit(x) for x in v) + ("," if len(v) == 1 else "") + ")"
    if isinstance(v, list):
        return "[" + ", ".join(_lit(x) for x in v) + "]"
    return repr(v)


def _kv_named(op_name, items):
    tab = KV_TABLES.get(op_name)
    if not tab:
        return items
    return [(tab[1].get(k, k), v) for k, v in items]


def _comment(op):
    n = op[0]
    if n in ("COLOR",):
        return "  ; #%02x%02x%02x" % tuple(op[2:5])
    if n == "XOP" and op[1] == 64:
        from . import dims
        return "  ; " + dims.describe(op[2])
    return ""


def dis_ops(ops, indent=""):
    lines = []
    for op in ops:
        name = op[0]
        code, fields = F.BY_NAME[name]
        args = list(op[1:])
        if name == "HATCH" and len(args) == 7:
            fields = [*fields, "s"]
        nested = None
        if fields and fields[-1] == "ops":
            nested = args.pop()
        parts = []
        if fields == ["!"]:                      # registered length-prefixed op: args are literals
            fields = []
            parts = [_lit(a) for a in args]
        for f, a in zip(fields, args):
            if f == "kv":
                a = _kv_named(name, a)
            elif f == "rows":
                a = [_kv_named(name, r) for r in a]
            parts.append(_lit(a))
        line = indent + name + (" " + ", ".join(parts) if parts else "")
        if nested is not None:
            lines.append(line + (", {" if parts else " {"))
            lines += dis_ops(nested, indent + "  ")
            lines.append(indent + "}")
        else:
            lines.append(line + _comment(op))
    return lines


def disassemble(b: bytes, header=True) -> str:
    doc = F.decode(b, header=header, policy="best-effort")
    out = ["; SCRIBE assembly (%d bytes)" % len(b)]
    if header:
        hd = {"version": doc.version, "caps": doc.caps, "libset": doc.libset}
        if getattr(doc, "grammar", None) == 2:
            hd["grammar"] = doc.grammar
            for flag in ("nocrc", "lite"):
                if getattr(doc, flag):
                    hd[flag] = True
        if doc.form == "file":
            hd["form"] = "file"
        if doc.libset == 0:
            hd["libs"] = list(doc.libs)
        names = [n for n, (bit, _) in F.CAPS.items() if doc.caps & bit]
        out.append(".scribe " + "{" + ", ".join(f"'{k}': {_lit(v)}" for k, v in hd.items()) + "}"
                   + "  ; caps: " + (" ".join(names) or "none"))
        if hasattr(doc, "msg"):
            out.append(f".msg {doc.msg!r}")
        if hasattr(doc, "canvas"):
            canvas = doc.canvas
            out.append(f".canvas {canvas['w']} {canvas['h']} {canvas['bg']}")
            out += dis_ops(canvas["ops"], "  ")
    for c in doc:
        hdr = {k: getattr(c, k) for k in CHUNK_FIELDS.get(c.type, ())}
        if c.type not in F.CHUNK_TYPES:
            hdr = {"data": c.data}
        if c.type == "F":
            hdr["tcrc"] = c.tcrc
        if getattr(c, "cmode", 0):
            hdr["cmode"] = c.cmode
            if c.cmode == 2:
                hdr["dict_version"] = c.dict_version
        note = ""
        if c.type == "p":
            from . import refs as _refs
            ents, ok = _refs.decode_entries(c.data)
            note = "  ; REF: " + "; ".join(str(e) for e in ents) + ("" if ok else " (truncated)")
        out.append(".chunk %s %s%s" % (c.type, "{" + ", ".join(f"'{k}': {_lit(v)}" for k, v in hdr.items()) + "}", note))
        out += dis_ops(c.ops, "")
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ assembler
_HEX = re.compile(r"hex'([0-9a-fA-F]*)'")


def _eval(src):
    src = _HEX.sub(lambda m: repr(bytes.fromhex(m.group(1))), src)
    return ast.literal_eval(src)


def _fix(v):
    """{'raw': s} -> RawStr; lists of lists stay lists; tuples stay tuples"""
    if isinstance(v, dict) and set(v) == {"raw"}:
        return F.RawStr(v["raw"])
    if isinstance(v, list):
        return [_fix(x) for x in v]
    if isinstance(v, tuple):
        return tuple(_fix(x) for x in v)
    return v


def _strip_comment(line):
    out, q = [], None
    escaped = False
    for ch in line:
        if q:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == q:
                q = None
        elif ch in "'\"":
            q = ch; out.append(ch)
        elif ch == ";":
            break
        else:
            out.append(ch)
    return "".join(out).rstrip()


def _parse_op(text):
    name, _, rest = text.strip().partition(" ")
    name = name.upper()
    if name not in F.BY_NAME:
        raise SyntaxError(f"unknown op {name}")
    code, fields = F.BY_NAME[name]
    vals = list(_fix(_eval("(" + rest + ",)"))) if rest.strip() else []
    for i, f in enumerate(fields[:len(vals)]):
        if f == "kv" and name in KV_TABLES:
            vals[i] = [(KV_TABLES[name][0][k] if isinstance(k, str) else k, v) for k, v in vals[i]]
        elif f == "rows" and name in KV_TABLES:
            vals[i] = [[(KV_TABLES[name][0][k] if isinstance(k, str) else k, v) for k, v in r] for r in vals[i]]
        elif f in ("PL", "L") or f.startswith("P3") or f in ("LC3", "LQ2", "LS2"):
            pass
    return name, vals


def assemble(text: str) -> bytes:
    doc, header = F.Doc(), False
    stack = []            # (ops list, pending (name, vals))
    cur = None
    for raw in text.splitlines():
        line = _strip_comment(raw).strip()
        if not line:
            continue
        if line.startswith(".scribe"):
            header = True
            rest = line[7:].strip()
            if rest:
                for k, v in _fix(_eval(rest)).items():
                    setattr(doc, k, tuple(tuple(x) for x in v) if k == "libs" else v)
            continue
        directive, _, rest = line.partition(" ")
        if directive in (".msg", ".canvas"):
            if not header or getattr(doc, "grammar", None) != 2 or cur is not None:
                raise SyntaxError(f"{directive} must follow a grammar-2 .scribe header and precede chunk or palette ops")
            if directive == ".msg":
                doc.msg = ast.literal_eval(rest)
            else:
                w, h, bg = map(int, rest.split())
                cur = []
                doc.canvas = dict(w=w, h=h, bg=bg, ops=cur)
            continue
        if line.startswith(".chunk"):
            _, t, rest = line.split(" ", 2) if line.count(" ") >= 2 else (*line.split(" "), "{}")
            hdr = _fix(_eval(rest))
            c = F.Chunk(t)
            for k, v in hdr.items():
                setattr(c, k, v)
            doc.append(c)
            cur = c.ops
            continue
        if line == "}":
            ops, name, vals = stack.pop()
            ops.append(tuple([name] + vals + [cur]))
            cur = ops
            continue
        if line.endswith("{"):
            body = line[:-1].rstrip().rstrip(",")
            name, vals = _parse_op(body)
            stack.append((cur, name, vals))
            cur = []
            continue
        name, vals = _parse_op(line)
        cur.append(tuple([name] + vals))
    _normalise(doc)
    compress = None
    if getattr(doc, "grammar", None) == 2:
        # Grammar-2 encoding is raw unless asked. A listing that records zstd chunks was disassembled from
        # a compressed card, so choose per chunk between raw and zstd as the Python tools do (robust).
        modes = {getattr(c, "cmode", 0) for c in doc}
        compress = "dict" if 2 in modes else "robust" if 1 in modes else None
    return F.encode(doc, header=header, compress=compress)


def _normalise(doc):
    """literal_eval gives lists where the IR uses tuples (and vice versa) in a few fields;
    the encoder accepts both, so nothing to do except chunk-level byte fields."""
    for c in doc:
        if isinstance(c.data, list):
            c.data = bytes(c.data)
