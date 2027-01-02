from types import SimpleNamespace

import pytest

from scribe import records
from scribe.schematic import spice


def test_vcard_escaping_and_structured_fields():
    text = records.vcard_text({"N": "Doe;Jane;;;", "ORG": "Radio;R&D", "ADR": ";;1 Ave;Town;;;",
                               "FN": "Doe, Jane", "CALL": "A;B", "NOTE": "a\\b\r\nnext\rline"})
    assert text.split("\r\n")[2:-2] == [
        r"FN:Doe\, Jane", "N:Doe;Jane;;;", "ORG:Radio;R&D", "ADR:;;1 Ave;Town;;;",
        r"NOTE:a\\b\nnext\nline", r"X-CALLSIGN:A\;B",
    ]


def test_vcard_control_characters_and_uri_delimiters():
    text = records.vcard_text({"URL": "https://example.org/a;b?x=1,2\r\n",
                               "NOTE": "a\u2028b\x00"})
    assert text.splitlines()[2:-1] == ["URL:https://example.org/a;b?x=1,2%0D%0A", r"NOTE:a\nb"]


def test_aprs_and_adif_text():
    assert records.aprs_text("A\x00", 0, 0, "/", "-", comment="ok\n\x7f\x85").endswith("-ok")
    assert records.adif_text({"COMMENT": "é日本"}) == "<COMMENT:8>é日本 <EOR>\n"


@pytest.mark.parametrize("field", ["ref", "net", "value", "title"])
def test_spice_export_tokens(field):
    part = SimpleNamespace(sym=SimpleNamespace(name="vsrc_ac", klass="part", prefix="V", unit="V"),
                           refname="V1", value="AC 1 90", pins=lambda: [("1",), ("2",)])
    schematic = SimpleNamespace(assign_refs=lambda: None, parts=[part], nets=[("+12V", [(0, 0)]), ("0", [(0, 1)])])
    assert "V1 +12V 0 AC 1 90\n" in spice.export(schematic)
    part.sym.name = "vsrc_pulse"
    part.value = "PULSE(0 5 0 1n 1n 1u 2u)"
    assert part.value in spice.export(schematic)
    invalid = "one\ntwo"
    if field == "ref":
        part.refname = invalid
    elif field == "net":
        schematic.nets[0] = (invalid, [(0, 0)])
    elif field == "value":
        part.value = invalid
    with pytest.raises(ValueError, match="SPICE"):
        spice.export(schematic, title=invalid if field == "title" else "ok")


def test_spice_duplicate_nodes_and_members():
    schematic = SimpleNamespace(assign_refs=lambda: None, parts=[], nets=[("Vcc", [(0, 0)]), ("VCC", [(1, 0)])])
    with pytest.raises(ValueError, match="duplicate SPICE node"):
        spice.export(schematic)
    schematic.nets[1] = ("Vin", [(0, 0)])
    with pytest.raises(ValueError, match="duplicate SPICE net pin"):
        spice.export(schematic)


def test_opamp_open_supply_pins():
    from scribe.schematic.schem import Schematic

    s = Schematic()
    s.add("opamp_pwr", 0, 0)
    s.net((0, 0), name="Vin")
    tokens = spice.export(s).splitlines()[1].split()
    assert "Vin" in tokens
    assert {"NC_U1_V+", "NC_U1_V-"} <= set(tokens)


@pytest.mark.parametrize("explicit,open_pin", [("n1", False), ("nc_R1_2", True)])
def test_generated_nodes_distinct_from_explicit(explicit, open_pin):
    from scribe.schematic.schem import Schematic

    s = Schematic()
    s.add("resistor", 0, 0)
    if open_pin:
        s.net((0, 0), name=explicit)
    else:
        s.net((0, 0))
        s.net((0, 1), name=explicit)
    nodes = spice.export(s).splitlines()[1].split()[1:3]
    assert explicit in nodes
    assert nodes[0].lower() != nodes[1].lower()
