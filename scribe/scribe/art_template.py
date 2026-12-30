"""Field-map display expressions for the bundled Art Studio library."""
import re


FIELD = re.compile(r"\{(\w+)(?:\[(\d+)\])?\}")
# Split the template before substitution so punctuation in supplied values survives.
SLASH = re.compile(r"(?:(?<!\S)|(?<=\}))/(?=\{|\s|$)")
INLINE_CONNECTOR = re.compile(
    r"(\s*(?:&|(?<![\w{-])(?:DE|TO)\b(?!\}):?|(?:(?<!\S)|(?<=\}))[|:-](?=\{|\s|$))\s*)",
    re.I,
)
DISPLAY_FIELD = re.compile(
    r"\(\{\w+\}\)|\{\w+(?:\[\d+\])?\}(?: (?:MHz|UTC|dB|W)\b)?", re.I
)


def render_template(template_str, slots_dict, *, used=None):
    """Omit empty optional components, including their labels, units and separators."""
    def value(match):
        slot, index = match.groups()
        raw = slots_dict.get(slot)
        if slot == "ant" and raw is None:
            raw = slots_dict.get("antenna")
        result = "" if raw is None else str(raw).strip()
        if index is not None:
            start = int(index)
            return result[start:start + 1]
        return result

    if FIELD.search(template_str) and not any(value(m) for m in FIELD.finditer(template_str)):
        return ""

    def with_units(match):
        token = FIELD.search(match[0])
        supplied = value(token)
        if used is not None and supplied.strip():
            used.add(token[1])
        return match[0].replace(token[0], supplied) if supplied else ""

    groups = []
    for group in template_str.split("·"):
        terms = []
        for term in SLASH.split(group):
            parts = INLINE_CONNECTOR.split(term)
            pieces = [
                DISPLAY_FIELD.sub(with_units, part).strip()
                if not FIELD.search(part) or any(value(m) for m in FIELD.finditer(part))
                else ""
                for part in parts[::2]
            ]
            rendered = []
            for index, piece in enumerate(pieces):
                if not piece:
                    continue
                if rendered:
                    rendered.append(parts[2 * index - 1] if pieces[index - 1] else " ")
                rendered.append(piece)
            if rendered:
                terms.append("".join(rendered))
        if terms:
            groups.append(" / ".join(terms))
    return " · ".join(groups)


# The ADR vectors also use these equivalent starter fields. Prefer a value
# supplied under the field map's own name when both are present.
SLOT_NAMES = {
    "ant": ("antenna", "ant_text"), "rig": ("rig", "rig_text"),
    "power": ("power", "power_w"), "park": ("park", "park_ref"),
    "summit": ("summit", "summit_ref"),
}
