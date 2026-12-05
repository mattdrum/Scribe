"""Assert F03's GPX application semantics where bytes actually leave the app."""
import argparse
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

F03 = Path(__file__).with_name("f03-route.json")
NS = "{http://www.topografix.com/GPX/1/1}"
WAYPOINTS = {"Gate": (-0.41010, -142.50020), "Pond": (-0.41120, -142.49030),
             "Grove": (-0.41230, -142.48040), "Finish": (-0.41340, -142.47050),
             "Spare": (-0.39000, -142.51000)}


def check(path, schema=None):
    if schema:
        if shutil.which("xmllint"):
            subprocess.run(["xmllint", "--nonet", "--noout", "--schema", schema, path],
                           check=True)
        else:
            from lxml import etree
            parser = etree.XMLParser(no_network=True, resolve_entities=False)
            validator = etree.XMLSchema(etree.parse(schema, parser))
            validator.assertValid(etree.parse(path, parser))
    root = ET.parse(path).getroot()
    assert root.tag == NS + "gpx"
    assert root.attrib.get("version") == "1.1"

    def name(point):
        return point.findtext(NS + "name", default="")

    def coords(point):
        return (float(point.attrib["lat"]), float(point.attrib["lon"]))

    points = root.findall(NS + "wpt")
    assert len(points) == len(WAYPOINTS)
    assert {name(p): coords(p) for p in points} == WAYPOINTS
    gate = next(p for p in points if name(p) == "Gate")
    assert gate.findtext(NS + "cmt") == "Head & tail"
    assert float(gate.findtext(NS + "ele")) == 3.2

    routes = root.findall(NS + "rte")
    assert len(routes) == 2
    routes = {name(r): [(name(p), coords(p)) for p in r.findall(NS + "rtept")] for r in routes}
    assert routes == {
        "Trial & return": [(n, WAYPOINTS[n]) for n in ("Gate", "Pond", "Grove", "Finish")],
        "Branch": [("Grove", WAYPOINTS["Grove"]), ("", (-0.41920, -142.44440)),
                   ("Gate", WAYPOINTS["Gate"])],
    }
    tracks = root.findall(NS + "trk")
    assert [name(t) for t in tracks] == ["Two legs"]
    assert [[(coords(p), float(p.findtext(NS + "ele"))) for p in s.findall(NS + "trkpt")]
            for s in tracks[0].findall(NS + "trkseg")] == [
                [((-0.41, -142.51), 4.0), ((-0.42, -142.49), 6.3)],
                [((-0.44, -142.42), 11.4)],
            ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="a downloaded GPX path, '-', or 'reference'")
    parser.add_argument("--schema", help="path to the official GPX 1.1 XSD")
    args = parser.parse_args()
    if args.input not in ("-", "reference"):
        check(args.input, args.schema)
        return
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "route.gpx"
        if args.input == "reference":
            card = Path(folder) / "route.sbrd"
            card.write_bytes(bytes.fromhex(json.loads(F03.read_text())["hex"]))
            subprocess.run([sys.executable, "-m", "scribe.cli", "sbrd2gpx", card, out], check=True)
        else:
            out.write_bytes(sys.stdin.buffer.read())
        check(out, args.schema)


if __name__ == "__main__":
    main()
