"""Append-only rule for tunes library updates (ADR 0019, 2.5).

An update is accepted only if every id in the previous library is still present and still the same tune:
same title, ops, tempo, tpq, program, group and bar table. The only allowed change to an existing entry is
marking it retired (retired is final). New ids may be appended. Anything else is rejected.
"""
from __future__ import annotations

CONTENT_KEYS = ("title", "ops_bytes", "tempo", "tpq", "program", "group", "bar_ticks", "pickup", "music",
                "text_fallback")


def check_update(old, new):
    """old, new: parsed libraries (libfile.parse). -> (ok, problems[list of str])"""
    problems = []
    for i, oe in old["entries"].items():
        ne = new["entries"].get(i)
        if ne is None:
            problems.append(f"id {i} ({oe['title']}) is missing from the update; ids are never dropped or reused")
            continue
        for k in CONTENT_KEYS:
            if oe.get(k) != ne.get(k):
                problems.append(f"id {i} changed {k}: the id would now name a different tune or content")
        if oe.get("retired") and not ne.get("retired"):
            problems.append(f"id {i} was retired; retired is final")
    if new.get("library_id") != old.get("library_id"):
        problems.append("library id changed")
    return (not problems), problems
