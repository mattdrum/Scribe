"""Apply Test 9 toy type encoding to each fictional Phase 1c semantic scene.

No application wire format is defined. Tests only the subset represented by this
probe; refuses precision loss. The lab receiver knows Core types but not any
scene labels, registries or rendering callbacks.
"""
from fractions import Fraction
from core_probe import Kind, TAGS, LOCAL_SCHEMA, NONE, UNITS, encode, inspect_old_core
from semantics import samples, render


units = {name: code for code, name in UNITS.items()}
units.update({name: code for code, name in enumerate(
    ("count", "Hz", "°", "%", "hPa", "kt", "sm", "inHg", "ft", "mm", "W", "A", "Wh", "dB", "°F"),
    32,
)})


def finite_decimal(value):
    q = Fraction(value)
    for i in range(10):
        x = q * 10**i
        if x.denominator == 1:
            return x.numerator, -i
    raise ValueError("not exactly representable in lab")


def field(val):
    v = val.data
    if val.kind == "number":
        value, unit = v
        if unit not in units and not isinstance(unit, int):
            units[unit] = 64 + len(units)
        return Kind.NUMBER, (*finite_decimal(value), unit if isinstance(unit, int) else units[unit])
    if val.kind == "position":
        a, b, grid = v
        axes = tuple(Fraction(x) * 100000 for x in (a,b))
        if any(z.denominator != 1 for z in axes):
            raise ValueError("position exceeds lab precision")
        pos = (Kind.POSITION, tuple(z.numerator for z in axes))
        return (Kind.TABLE, ((pos, (Kind.IDENT, grid)),)) if grid else pos
    if val.kind == "table":
        return Kind.TABLE, tuple(tuple(field(c) for c in row) for row in v)
    if val.kind == "list":
        return Kind.TABLE, tuple((field(c),) for c in v)
    tags = {"text":Kind.TEXT, "ident":Kind.IDENT, "time":Kind.TIME,
            "duration":Kind.DURATION, "enum":Kind.ENUM, "reference":Kind.REFERENCE}
    return tags[val.kind], v


def check():
    totals = [0, 0, 0]
    for i, scene in enumerate(samples(), 200):
        before = [tuple(field(value) for _, value in scene.fields)]
        fallback = render(scene, known_semantics=False)
        full = render(scene, scene.requires)
        assert fallback[0] == 3 and full[0] == 1
        after = [tuple(field(value) for _, value in scene.fields)]
        mode_bytes = tuple(encode(i, before, mode) for mode in (NONE, TAGS, LOCAL_SCHEMA))
        assert mode_bytes == tuple(encode(i, after, mode) for mode in (NONE, TAGS, LOCAL_SCHEMA))
        notices, tags, schema = tuple(map(inspect_old_core, mode_bytes))
        assert notices.rung == 6 and tags == schema and tags.rung == 3
        sizes = [len(x) for x in mode_bytes]
        totals = [a+b for a,b in zip(totals,sizes)]
        print(scene.key, *sizes)
    print("TOTAL (none/tags/local)", *totals)


if __name__ == "__main__":
    check()
