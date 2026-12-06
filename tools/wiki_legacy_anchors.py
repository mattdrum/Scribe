"""Preserve GitHub wiki fragments listed in the repository readiness report."""

from collections import defaultdict
from hashlib import sha256
import re

START = "<!-- wiki-legacy-anchors:start -->"
END = "<!-- wiki-legacy-anchors:end -->"
BLOCK = re.compile(r"\n<!-- wiki-legacy-generated:start -->\n.*?\n<!-- wiki-legacy-generated:end -->\n", re.S)
SLUG = r"[A-Za-z0-9][A-Za-z0-9-]*"
ANCHOR = r"[a-z0-9][a-z0-9-]*"
URL = rf"({SLUG})#({ANCHOR})"
ROW = re.compile(rf"\| `{URL}` \| \[`{URL}`\]\(\.\./wiki/({SLUG})\.md#({ANCHOR})\) \|")
ALIAS = re.compile(rf'<a name="({ANCHOR})"></a>')
# Sorted Page#fragment values from the 9d570f3 live-wiki audit.
BASELINE_COUNT = 201
BASELINE_SHA256 = "65acc155e16adc492e89bafe1db7da08cf739e8efe65e767b503d35bdf4adfbf"


def read_rows(report):
    _, section = report.split(START)
    table, _ = section.split(END)
    mapping = {}
    for line in table.strip().splitlines()[2:]:
        match = ROW.fullmatch(line)
        if not match:
            raise ValueError(f"invalid bookmark row: {line}")
        oldpage, oldfrag, page, frag, urlpage, urlfrag = match.groups()
        key = (oldpage, oldfrag)
        if key in mapping or (page, frag) != (urlpage, urlfrag):
            raise ValueError(f"duplicate old bookmark or mismatched destination in {line}")
        mapping[key] = (page, frag)
    names = "\n".join(f"{page}#{anchor}" for page, anchor in sorted(mapping))
    if len(mapping) != BASELINE_COUNT or sha256(names.encode()).hexdigest() != BASELINE_SHA256:
        raise ValueError("bookmark mapping no longer covers the exact 201 legacy URLs")
    return mapping


def strip_generated(text):
    return BLOCK.sub("", text)


def heading_positions(lines, slug):
    positions, headings = {}, {}
    for i, line in enumerate(lines):
        if match := re.fullmatch(r"#{1,6}\s+(.+)", line):
            base = slug(match[1])
            suffix = headings.get(base, 0)
            headings[base] = suffix + 1
            positions.setdefault(f"{base}-{suffix}" if suffix else base, i)
        elif match := ALIAS.fullmatch(line):
            # Gallery IDs sit just before their associated display headings.
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            positions.setdefault(match[1], j if j < len(lines) and lines[j].startswith("#") else i)
    return positions


def add_aliases(pages, mapping, slug):
    """Return proposed page text with aliases and visible moved-topic pointers."""
    core = {page: strip_generated(text) for page, text in pages.items()}
    lines = {page: text.splitlines(keepends=True) for page, text in core.items()}
    locations = {page: heading_positions([l.rstrip("\n") for l in rows], slug)
                 for page, rows in lines.items()}
    mirrors, tips = defaultdict(set), defaultdict(lambda: defaultdict(set))
    for (oldpage, oldfrag), (page, frag) in mapping.items():
        if oldpage not in locations:
            raise ValueError(f"missing legacy wiki page: {oldpage}")
        if page not in locations or frag not in locations[page]:
            raise ValueError(f"missing current wiki destination: {page}#{frag}")
        if oldpage == page:
            if oldfrag not in locations[page]:
                mirrors[page, oldfrag].add(frag)
        else:
            if oldfrag in locations[oldpage]:
                raise ValueError(f"legacy alias already has an unrelated heading: {oldpage}#{oldfrag}")
            tips[oldpage][page, frag].add(oldfrag)
            if oldfrag not in locations[page]:
                mirrors[page, oldfrag].add(frag)

    inserts = defaultdict(lambda: defaultdict(set))
    for (page, alias), anchors in mirrors.items():
        # An old URL includes the old page as well as the fragment. If two old
        # pages used the same generic name for different topics, keep both old
        # pointers but don't create an ambiguous duplicate ID on the new page.
        if len(anchors) == 1 and not any(alias in group for group in tips[page].values()):
            pos = locations[page][next(iter(anchors))]
            inserts[page][pos].add(alias)
        elif (page, alias) in mapping:
            dest_page, dest_frag = mapping[page, alias]
            if dest_page == page:
                inserts[page][locations[page][dest_frag]].add(alias)

    def block(content):
        return "\n<!-- wiki-legacy-generated:start -->\n" + content + "\n<!-- wiki-legacy-generated:end -->\n"

    def names(fragments):
        return "\n".join(f'<a name="{name}"></a>' for name in sorted(fragments))

    result = {}
    for page, rows in lines.items():
        built = "".join(line + (block(names(inserts[page][i])) if i in inserts[page] else "")
                        for i, line in enumerate(rows))
        if tips[page]:
            pointers = ["## Legacy section links"]
            for (dest, frag), aliases in sorted(tips[page].items()):
                pointers.extend([names(aliases), f"Continue at [{dest.replace('-', ' ')}: "
                                                 f"{frag.replace('-', ' ')}]({dest}#{frag})."])
            built += block("\n\n".join(pointers))
        result[page] = built
    return result
