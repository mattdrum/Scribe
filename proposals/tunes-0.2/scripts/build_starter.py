"""Build the 0.2 starter Tunes and Music library (library 14) from three sources:

* ids 1-16: unchanged from the first starter library (same bytes, same ids);
* new tunes transcribed by hand from the basic melody, or taken from the Nottingham Music Database
  (scripts/extra_tunes.py);
* original SCRIBE ham jingles copied from the 0.2 study seed.

Ids are append-only and never reused. Each catalog entry carries an `occasions` tag list.
"""
import json, os, sys
from fractions import Fraction as Fr
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import libfile
import libenc
import checkbars
import extra_tunes as X
import libupdate

OLD_LIB = os.environ.get("OLD_STARTER", "/tmp/committed_starter.stlb")  # committed 16-tune starter, for the append-only check
SEED = os.environ.get("TUNES_SEED_DIR", "/workspace/scribe-02/tunes/catalog")

# existing ids 1-16: occasions
EXISTING_OCCASIONS = {
    1: ["christmas"], 2: ["christmas"], 3: ["christmas"], 4: ["funeral"], 5: ["new-year"], 6: ["celebration"],
    7: ["memorial", "veterans", "funeral"], 8: ["birthday"], 9: ["contest"], 10: ["new-qso", "celebration"],
    11: ["new-qso"], 12: ["contest"], 13: ["new-qso"], 14: ["emcom", "skywarn"], 15: ["net"], 16: ["celebration"],
}

# order of new hand/NMD tunes (by title), then seed originals
ORDER = [
    # Christmas
    "Joy to the World (Antioch)", "Hark! The Herald Angels Sing (Mendelssohn)", "Deck the Halls",
    "O Christmas Tree (O Tannenbaum)", "We Wish You a Merry Christmas", "Good King Wenceslas",
    "God Rest Ye Merry, Gentlemen", "The First Noel", "Away in a Manger (Mueller)",
    "O Little Town of Bethlehem (St. Louis)", "Angels We Have Heard on High", "Up on the Housetop",
    "Jolly Old Saint Nicholas",
    # Patriotic and military
    "The Star-Spangled Banner", "America the Beautiful", "My Country, 'Tis of Thee", "Battle Hymn of the Republic",
    "Yankee Doodle", "The Stars and Stripes Forever (trio)", "Hail to the Chief", "Anchors Aweigh",
    "The Marines' Hymn", "Reveille (bugle call)", "Mess Call (bugle call)",
    # Folk and children
    "Oh! Susanna", "Camptown Races", "Home on the Range", "Red River Valley", "She'll Be Coming 'Round the Mountain",
    "Shenandoah", "When the Saints Go Marching In", "Turkey in the Straw", "Twinkle, Twinkle, Little Star",
    "Mary Had a Little Lamb", "Row, Row, Row Your Boat", "London Bridge Is Falling Down", "Frere Jacques",
    "Old MacDonald Had a Farm", "Take Me Out to the Ball Game", "For He's a Jolly Good Fellow",
    # Classical
    "Fur Elise (Beethoven)", "Canon in D (Pachelbel)", "William Tell Overture (finale)",
    "In the Hall of the Mountain King (Grieg)", "Brahms' Lullaby", "Wedding March (Mendelssohn)",
    "Bridal Chorus (Wagner)", "The Blue Danube (Strauss)", "Eine kleine Nachtmusik (Mozart)",
    "Pomp and Circumstance (Elgar)", "Morning Mood (Grieg)", "Hallelujah Chorus (Handel)",
    # Bluegrass and old-time
    "Wildwood Flower (I'll Twine 'Mid the Ringlets)", "Soldier's Joy", "Arkansas Traveler", "Cripple Creek",
    "Old Joe Clark", "Sally Goodin", "Bile Them Cabbage Down", "Sourwood Mountain", "Salt Creek (Salt River)",
    "John Henry", "Down in the Valley", "Wabash Cannonball (The Great Rock Island Route)",
    "Will the Circle Be Unbroken", "Keep on the Sunny Side", "Shall We Gather at the River", "Simple Gifts",
    # Occasions
    "Irish Washerwoman", "Londonderry Air (Danny Boy)", "Scotland the Brave",
    "We Gather Together", "Eternal Father, Strong to Save (Navy Hymn)", "Drunken Sailor",
    # Original ham jingles
    "Net Open", "Net Close", "QSL Thanks", "Weather Alert", "EMCOM Drill", "New QSO", "73 Cheers",
]
SEED_ORIGINALS = [  # (seed id, occasions)
    (242, ["contest"]), (46, ["field-day"]), (243, ["net"]),
]


def ticks(q, tpq):
    v = Fr(q) * tpq
    assert v.denominator == 1, f"off grid: {q} ql at tpq {tpq}"
    return int(v)


def hand_entry(t):
    probs = checkbars.problems(t["bars"], t["pickup"])
    assert not probs, (t["title"], probs)
    notes, starts = checkbars.build(t["bars"], t["pickup"])
    tpq = t.get("tpq", 4)
    ev, off = libenc.quantize(notes, tpq)
    assert off == 0, (t["title"], off)
    ops = libenc.notes_ops(ev, tempo=t["tempo"] if t["tempo"] != 120 else None,
                           program=t["program"] if t["program"] else None)
    return dict(title=t["title"], group=t["category"], tempo=t["tempo"], tpq=tpq, program=t["program"],
                bar_ticks=[ticks(s, tpq) for s in starts[:-1]], pickup=t["pickup"], music=True,
                text_fallback=t["text_fallback"], ops_bytes=libenc.ops_bytes(ops))


def main():
    old = libfile.parse(open(OLD_LIB, "rb").read())
    old_cat = json.load(open(os.environ.get("OLD_CATALOG", "/tmp/old_catalog.json")))
    old_cat_by_id = {e["id"]: e for e in old_cat["entries"]}
    by_title = {t["title"]: t for t in X.EXTRA}
    assert len(by_title) == len(X.EXTRA), "duplicate titles in extra_tunes"
    missing = [t for t in ORDER if t not in by_title]
    extra = [t for t in by_title if t not in ORDER]
    assert not missing and not extra, (missing, extra)

    groups, entries, catalog = [], [], []

    def add_group(g):
        if g not in groups:
            groups.append(g)

    for i in range(1, 17):
        e = dict(old["entries"][i])
        e["id"] = i
        add_group(e["group"])
        entries.append(e)
        c = dict(old_cat_by_id[i])
        c["occasions"] = EXISTING_OCCASIONS[i]
        catalog.append(c)

    nid = 17
    for title in ORDER:
        t = by_title[title]
        e = hand_entry(t)
        e["id"] = nid
        add_group(e["group"])
        entries.append(e)
        catalog.append(dict(id=nid, title=title, category=t["category"], occasions=t["occasions"],
                            text_fallback=t["text_fallback"], tempo=t["tempo"], tpq=e["tpq"], program=e["program"],
                            bars=len(e["bar_ticks"]), music=True, source=t["source"], license=t["license"]))
        nid += 1

    seed = libfile.parse(open(os.path.join(SEED, "tunes-library-v1.stlb"), "rb").read())
    seed_cat = {e["id"]: e for e in json.load(open(os.path.join(SEED, "tunes-seed-catalog.json")))["entries"]}
    for sid, occ in SEED_ORIGINALS:
        se = seed["entries"][sid]
        e = dict(se)
        e["id"] = nid
        e["group"] = "Ham jingle"
        add_group(e["group"])
        entries.append(e)
        catalog.append(dict(id=nid, title=se["title"], category="Ham jingle", occasions=occ, seed_id=sid,
                            text_fallback=se["text_fallback"], tempo=se["tempo"], tpq=se["tpq"], program=se["program"],
                            bars=len(se["bar_ticks"]), music=se["music"], source=seed_cat[sid].get("source"),
                            license=seed_cat[sid].get("license")))
        nid += 1

    blob = libfile.build(entries, groups, library_id=14, library_version=1)
    back = libfile.parse(blob)
    assert sorted(back["entries"]) == list(range(1, len(entries) + 1))
    for e in entries:
        b = back["entries"][e["id"]]
        assert b["ops_bytes"] == e["ops_bytes"] and b["title"] == e["title"]
    ok, probs = libupdate.check_update(old, back)
    assert ok, probs
    out = os.path.join(HERE, "..", "library")
    open(os.path.join(out, "tunes-starter-v1.stlb"), "wb").write(blob)
    n = len(entries)
    json.dump(dict(library="tunes", library_id=14, library_version=1,
                   id_rules=dict(reserved=[0], starter=f"1-{n}", reserved_for_later=f"{n + 1} and up (append-only, never reused)"),
                   entries=catalog), open(os.path.join(out, "tunes-starter-catalog.json"), "w"), indent=1,
              ensure_ascii=False)
    print("entries", n, "library bytes", len(blob))


if __name__ == "__main__":
    main()
