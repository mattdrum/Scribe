"""Publish the costs of the shipped starter cards in the spec, wiki and library review."""
import json
from pathlib import Path

import build_wiki

ROOT = Path(__file__).resolve().parents[1]


def render_cost_section(rows, themes, templates):
    filled = sum(r["filled"] for r in rows) // len(rows)
    ref = sum(r["ref"] for r in rows) // len(rows)
    lines = [
        "### 31.8 Byte cost", "",
        "File-form sizes for the fictional starter examples are generated from the shipped cards. "
        "See `spec/starter/COSTS.md` for the full tables.", "",
        "| id | template | size | filled-in (B) | by reference (B) | slots only (B) |",
        "|---:|---|---|---:|---:|---:|",
    ]
    for row in rows:
        t = templates[row["key"]]
        w, h = t["size"]
        lines.append(f"| {t['id']} | `{t['key']}` | {w}×{h} | {row['filled']} | {row['ref']} | {row['slots_only']} |")
    lines.extend([
        "", f"The {len(rows)} default-theme examples average **{filled} B filled-in and {ref} B by reference**.",
        "The reference file includes the canvas and any map, QR or equipment chunks. "
        "The slots-only column counts the extension-67 payload. A non-default theme adds its varint ID.",
        f"The filled-in examples average {themes['mono']['filled_avg']} B in Minimal mono and "
        f"{themes['nautical']['filled_avg']:,} B in Nautical.",
    ])
    return "\n".join(lines) + "\n\n"


def sync(check=False):
    starter = ROOT / "spec/starter"
    costs = json.loads((starter / "costs.json").read_text())
    rows = costs["templates"]
    templates = {t["key"]: t for t in json.loads((starter / "starter-pack-v1.json").read_text())["templates"]}
    section = render_cost_section(rows, costs["themes"], templates)
    stale = []

    def publish(path, content):
        if path.read_text() != content:
            if check:
                stale.append(str(path.relative_to(ROOT)))
            else:
                path.write_text(content)

    for name in ("scribe/SPEC.md", "spec/scribe-1.0.md"):
        path = ROOT / name
        old = path.read_text()
        a = old.index("### 31.8 Byte cost")
        b = old.index("### 31.9 ", a)
        publish(path, old[:a] + section + old[b:])

    wiki = "Starter-Pack"
    wiki_path = build_wiki.WIKI / f"{wiki}.md"
    # The repository wiki can replace this generated page with a redirect.
    # Only refresh the legacy article if it still owns a byte-cost section.
    if wiki_path.exists() and "### 31.8 Byte cost" in wiki_path.read_text():
        sections = [build_wiki._take(path, prefix).strip() for path, prefix in build_wiki.PAGES[wiki]]
        sections.append(build_wiki._starter_examples().strip())
        publish(wiki_path, build_wiki._page(wiki, "\n\n".join(sections)))

    path = ROOT / "docs/review/first-library.md"
    old = path.read_text()
    a = old.index("For the 26 starter examples,")
    b = old.index(" Extra artwork", a)
    filled = sum(r["filled"] for r in rows) // len(rows)
    ref = sum(r["ref"] for r in rows) // len(rows)
    smallest = min(rows, key=lambda r: r["ref"])
    publish(path, old[:a] + f"For the 26 starter examples, the published measurements average {ref} bytes by "
            f"reference versus {filled} bytes expanded. The smallest reference, `{smallest['key']}`, "
            f"uses {smallest['ref']} bytes." + old[b:])
    if stale:
        raise ValueError("Stale starter costs in " + ", ".join(stale))
