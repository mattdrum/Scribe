"""LBOX label boxes: payload bytes from the ADR, ignore rules, and what the reference renderer draws."""
import pytest

from scribe import format as F, lbox as L, render
from scribe.builder import Builder
from scribe.maps import MapBuilder

ADR = [
    (dict(ink=True), "13"),
    (dict(shape="rect"), "01"),
    (dict(shape="circle", ink=True), "15"),
    (dict(shape="rounded", pad=(5, 3), radius=6), "42185306"),
    (dict(shape="pill", minw=60), "43203c"),
    (dict(shape="rect", once=2, pointer="elbow", target=(-40, 30)), "610702" + "4f3c"),
    (dict(shape="rounded", once=1, pointer="tail", target=(30, 24)), "6205013c30"),
    (dict(shape="pill", icon=530), "4340a408"),
    (dict(shape="pill", anchor="c", nosym=True), "438021"),
    (dict(shape="rounded", pointer="leader", offset=(30, -24)), "428210" + "3c2f"),
]


@pytest.mark.parametrize("kw,hexs", ADR)
def test_adr_payloads(kw, hexs):
    assert L.encode(**kw).hex() == hexs
    assert L.decode(bytes.fromhex(hexs)) is not None


def test_numbering_does_not_clash():
    assert (F.LBOX_XOP_EXT, F.LBOX_NATIVE_02, F.LBOX_CAPABILITY_BIT) == (70, 0xD1, 1 << 20)
    assert F.LBOX_XOP_EXT != F.FLAG_XOP_EXT and F.LBOX_CAPABILITY_BIT != F.FLAG_CAPABILITY_BIT
    assert F.LBOX_NATIVE_02 not in (0xD0, 0x95, 0x96)


@pytest.mark.parametrize("bad", ["", "4218", "2100", "2111"])
def test_malformed_ignored_whole(bad):
    assert L.decode(bytes.fromhex(bad)) is None


def test_trailing_bytes_ignored():
    assert L.decode(bytes.fromhex("13ff")) == L.decode(bytes.fromhex("13"))


def test_auto_ink_boundary():
    assert L.ink_colour((149, 149, 149, 255)) == (255, 255, 255)
    assert L.ink_colour((150, 150, 150, 255)) == (0, 0, 0)
    assert L.ink_colour((0, 0, 0, 127)) is None


def _svg(b):
    from scribe import svgio
    out = svgio.to_svg(F.decode(F.encode(b.build())))
    return out[0] if isinstance(out, tuple) else out


def test_box_is_drawn_and_old_stream_is_just_text():
    b = Builder(200, 80, bg="white")
    b.style(fill="navy", stroke=None, tcolor="black", size=24)
    b.lbox(ink=True)
    b.text(100, 40, "W1AW", align="c-mid")
    boxed = _svg(b)
    assert "<path" in boxed and 'fill="#fff">W1AW' in boxed.replace("\n", "")
    plain = Builder(200, 80, bg="white")
    plain.style(fill="navy", stroke=None, tcolor="black", size=24)
    plain.text(100, 40, "W1AW", align="c-mid")
    assert "<path" not in _svg(plain)


def test_box_starts_off_in_each_chunk_and_pop_restores():
    b = Builder(200, 80, bg="white")
    b.style(fill="navy", stroke=None, tcolor="black", size=24)
    b.cur.add("PUSH")
    b.lbox()
    b.cur.add("POP")
    b.text(100, 40, "K2XYZ")
    assert "<path" not in _svg(b)


def test_one_shot_group_draws_one_box():
    b = Builder(240, 120, bg="white")
    b.style(fill="yellow", stroke="black", width=1, tcolor="black", size=16)
    b.lbox("rect", once=2)
    b.text(60, 40, "W1AW")
    b.text(60, 62, "Newington CT")
    svg = _svg(b)
    assert svg.count("<path") == 1


def test_map_label_box_and_nosym():
    b = Builder(400, 300, bg="white")
    b.mapview(10, 10, 380, 280, 41.9, -72.9, 41.6, -72.5, basemap="none")
    m = MapBuilder(b)
    m.waypoint(41.75, -72.7, "W1AW")
    b.lbox("pill", ink=True, anchor="c", nosym=True)
    b.style(fill="navy", stroke="white")
    m.draw_waypoints()
    svg = _svg(b)
    assert 'fill="#000080"' in svg


def test_box_with_defined_icon_renders_icon_and_text():
    b = Builder(200, 80, bg="white")
    b.symbol(530).rect(-8, -8, 16, 16, fill="red")
    b.lbox("pill", icon=530)
    b.text(100, 40, "W1AW")
    svg = _svg(b)
    assert "#f00" in svg and ">W1AW</text>" in svg


def test_tuple_text_extents():
    from types import SimpleNamespace
    from unittest.mock import MagicMock
    backend = render.CairoBackend()
    backend.ctx = MagicMock()
    backend.clips = []
    backend.ctx.text_extents.return_value = (0, 0, 14, 10, 18, 0)
    assert L._measure(SimpleNamespace(be=backend), {"font": 0, "tsize": 12}, "漢") == 18
    backend.utext("漢", 40, 20, 12, 1, None, (1, 0, 0, 1, 0, 0))
    backend.ctx.move_to.assert_called_once_with(31, 20)
