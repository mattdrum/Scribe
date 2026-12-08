"""Build the 0.2 starter Tunes and Music library (16 tunes, ids 1-16) from the checked seed catalog.

Reads the 253-tune seed built in the 0.2 study (/workspace/scribe-02/tunes/catalog) and keeps 16 entries,
renumbered 1-16. Ids 17+ are reserved for later tunes (append-only).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import libfile

SEED = os.environ.get("TUNES_SEED_DIR", "/workspace/scribe-02/tunes/catalog")

STARTER = [
    # (new id, seed title, category)
    (1, "Silent Night (Stille Nacht)", "Holiday"),
    (2, "Jingle Bells (chorus)", "Holiday"),
    (3, "O Come, All Ye Faithful (Adeste Fideles)", "Holiday"),
    (4, "Amazing Grace (New Britain)", "Melody (public domain)"),
    (5, "Auld Lang Syne", "Melody (public domain)"),
    (6, "Ode to Joy (Beethoven, Symphony No. 9)", "Melody (public domain)"),
    (7, "Taps", "Bugle call"),
    (8, "Happy Birthday to You", "Melody (public domain)"),
    (9, "CQ Fanfare", "Ham jingle"),
    (10, "73 Best Regards", "Ham jingle"),
    (11, "QSL Confirmed", "Ham jingle"),
    (12, "Morse CQ (CW)", "CW signature"),
    (13, "Morse 73 (CW)", "CW signature"),
    (14, "Two-Tone Alert", "Alert / notification chime"),
    (15, "Message Received Beep", "Alert / notification chime"),
    (16, "Rising Chime", "Alert / notification chime"),
]


def main():
    seed_lib = libfile.parse(open(os.path.join(SEED, "tunes-library-v1.stlb"), "rb").read())
    seed_cat = json.load(open(os.path.join(SEED, "tunes-seed-catalog.json")))
    by_title_lib = {e["title"]: (i, e) for i, e in seed_lib["entries"].items()}
    by_title_cat = {e["title"]: e for e in seed_cat["entries"]}
    groups = []
    entries = []
    catalog = []
    for nid, title, cat in STARTER:
        sid, le = by_title_lib[title]
        ce = by_title_cat[title]
        if cat not in groups:
            groups.append(cat)
        e = dict(le)
        e["id"] = nid
        e["group"] = cat
        entries.append(e)
        catalog.append(dict(id=nid, title=title, category=cat, seed_id=sid, text_fallback=le["text_fallback"],
                            tempo=le["tempo"], tpq=le["tpq"], program=le["program"], bars=len(le["bar_ticks"]),
                            music=le["music"], source=ce.get("source"), license=ce.get("license")))
    blob = libfile.build(entries, groups, library_id=14, library_version=1)
    back = libfile.parse(blob)
    assert sorted(back["entries"]) == list(range(1, 17))
    for e in entries:
        b = back["entries"][e["id"]]
        assert b["ops_bytes"] == e["ops_bytes"] and b["title"] == e["title"]
    out = os.path.join(HERE, "..", "library")
    open(os.path.join(out, "tunes-starter-v1.stlb"), "wb").write(blob)
    json.dump(dict(library="tunes", library_id=14, library_version=1,
                   id_rules=dict(reserved=[0], starter="1-16", reserved_for_later="17 and up (append-only, never reused)"),
                   entries=catalog), open(os.path.join(out, "tunes-starter-catalog.json"), "w"), indent=1,
              ensure_ascii=False)
    print("starter entries", len(entries), "library bytes", len(blob))


if __name__ == "__main__":
    main()
