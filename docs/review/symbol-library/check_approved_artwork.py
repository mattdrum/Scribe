"""Verify the reviewed files and measure placement and library header costs."""

from hashlib import sha256
import json

from render_review import Builder, F, LIBRARIES, OUT, SIDE, libs, pixels

# SHA-256 of whole review files. These are independent of the hashes used
# to select installed libraries. Compare any change to the linked reviews.
REVIEWED = {
    "waypoints.sbrd": "c0bec2cce29b4405f9e1abcf946001c5abc4c01938a194cbda19a934534c5fdd",
    "waypoints.png": "984b5f2c2abb8a3695305a2929320be18fdd5f551550860e14e3a9479dfb6291",
    "small-symbols.sbrd": "4f2bfdfdc3f5e11b1aa85b9cad3d130f6cbc83106411fb5d5a71df10040585a6",
    "small-symbols.png": "6944ecfa8431c61ad386408961b99d58c2c773460f2a619c507024814903c0f2",
    "large-symbols.sbrd": "6bc167badc478c4ec44085f6bcac4656102d938f20c035f5ea2f1fcb3ae0ed7a",
    "large-symbols.png": "db5838460166fbd95368387913444e367515bfa0ab738f5d4df88208248e613c",
}


def check_files():
    assert {i: libs.lib_hash(i).hex() for i in LIBRARIES} == LIBRARIES
    for name, digest in REVIEWED.items():
        data = (OUT / name).read_bytes()
        assert sha256(data).hexdigest() == digest, f"Review file changed: {name}"
        if name.endswith(".sbrd"):
            doc = F.decode(data, policy="reject")
            assert (
                not doc.warnings and not doc.undecodable and not libs.check_libset(doc)
            )
            assert F.encode(doc, file=True) == data


def check_headers():
    path = OUT.parents[2] / "conformance/app/v1-symbols.json"
    cards = json.loads(path.read_text())["cards"]
    by_key = {
        (c["grammar"], c["theme"], c["libset"]): bytes.fromhex(c["hex"]) for c in cards
    }
    assert len(cards) == len(by_key) == 8
    for grammar, overhead in ((1, 17), (2, 18)):
        for theme in ("light", "dark"):
            explicit = by_key[grammar, theme, 0]
            implicit = by_key[grammar, theme, 1]
            doc = F.decode(explicit, policy="reject")
            assert doc.libset == 0
            assert doc.libs == tuple(
                (i, 1, libs.lib_hash(i)[:2]) for i in (1, 3, 5, 10)
            )
            # Prove the rest of the drawing is identical before subtracting.
            doc.libset, doc.libs = 1, ()
            assert F.encode(doc, file=True) == implicit
            assert len(explicit) - len(implicit) == overhead
            print(grammar, theme, "explicit header adds", overhead, "bytes")


def square(width, geographic):
    b = Builder(SIDE, SIDE)
    origin = -(width // 2)
    b.symbol(1).rect(origin, origin, width, width, fill="#ffffff", stroke=None)
    # A 63-unit view centres the 13 px cell at 31.5, all even cells at 32.
    side = SIDE - (width // 4) % 2
    if geographic:
        b.mapview(0, 0, side, side, 1, 0, 0, 1, basemap="none", frame=False)
        b.geomark(0.5, 0.5, sym=1)
    else:
        # Two half scales keep the same centre, even for the odd cell.
        with b.group(scale=0.5):
            b.use(1, side, side, 0.5)
    return pixels(b).getchannel("A")


def check_scale():
    for width, span in ((32, 8), (52, 13), (104, 26), (176, 44)):
        use = square(width, False)
        mark = square(width, True)
        assert use.tobytes() == mark.tobytes(), width
        start = (SIDE - span) // 2
        assert mark.getbbox() == (start, start, start + span, start + span)
        assert mark.histogram()[255] == span * span
        print(width, "local units at quarter scale cover", span, "pixels per side")


if __name__ == "__main__":
    check_files()
    check_headers()
    check_scale()
