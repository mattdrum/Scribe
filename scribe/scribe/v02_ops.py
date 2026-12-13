"""Canonical opcode and symbol spellings for grammar 2."""
from . import v02_tables as tables

CLASS = 0x5A
USEG = 0x5B


def global_id(symbol):
    if not 0 <= symbol < 1 << 64:
        raise ValueError("USE id out of range")
    if symbol in tables.GLOBAL_OF_LEGACY:
        return tables.GLOBAL_OF_LEGACY[symbol]
    if tables.UNDEFINED_LO <= symbol < tables.UNDEFINED_HI:
        return symbol + tables.UNDEFINED_BASE
    if alpha_id(symbol) != symbol:
        raise ValueError(f"USE id {symbol} cannot be represented in grammar 2 without aliasing another symbol")
    return symbol


def alpha_id(symbol):
    if symbol in tables.LEGACY_OF_GLOBAL:
        return tables.LEGACY_OF_GLOBAL[symbol]
    legacy = symbol - tables.UNDEFINED_BASE
    if tables.UNDEFINED_LO <= legacy < tables.UNDEFINED_HI:
        return legacy
    return symbol


def _uleb_len(n):
    return max(1, (n.bit_length() + 6) // 7)


def class_pages(ops):
    """Choose one destination page per USE, starting on page zero."""
    symbols = [global_id(op[1]) for op in ops if op[0] == "USE"]
    pages = sorted({g >> 7 for g in symbols} | {0})
    if len(pages) == 1:
        return ()
    if len(pages) * len(symbols) > 1 << 25:  # Rust's authoring budget
        raise ValueError("authoring work budget exhausted")
    switch_costs = [1 + _uleb_len(p) for p in pages]
    costs = [0] + [float("inf")] * (len(pages) - 1)
    history = []
    for g in symbols:
        # For every destination the cheapest switch has the same source.
        # Ascending page order resolves ties between those sources.
        source = costs.index(min(costs))
        prior = costs[source]
        switched = bytearray(len(pages))
        for i, page in enumerate(pages):
            switch = prior + switch_costs[i]
            switched[i] = switch < costs[i]  # stay on ties
            offset = g - 128 * page
            costs[i] = min(costs[i], switch) + _uleb_len(g if offset < 0 else offset)
        history.append((source, switched))

    dest = costs.index(min(costs))
    for i in reversed(range(len(symbols))):
        symbols[i] = pages[dest]
        source, switched = history[i]
        if switched[dest]:
            dest = source
    return symbols


# First matching prefix wins, longest first and then lowest opcode.
_FUSIONS = {}
for _code, _names in sorted(tables.FUSED.items(), key=lambda entry: (-len(entry[1]), entry[0])):
    _FUSIONS.setdefault(_names[0], []).append((_code, _names))


def fusion(ops, pos):
    for code, names in _FUSIONS.get(ops[pos][0], ()):
        if pos + len(names) <= len(ops) and all(
            ops[pos + i][0] == name for i, name in enumerate(names)
        ):
            return code, len(names)
    return None, 1
