"""Count native op incidence and observed field/value frequency on fictional corpus."""
import argparse
from collections import Counter
import json
from pathlib import Path
from scribe import format as F
from drawing.benchmark import corpus

ROOT = Path(__file__).resolve().parent


def walk(ops):
    for op in ops:
        yield op
        for arg in op[1:]:
            if isinstance(arg, list) and arg and all(isinstance(x, tuple) and x
                                                    and isinstance(x[0], str) for x in arg):
                yield from walk(arg)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    drawing = json.loads((ROOT / "drawing/vectors.json").read_text())
    forms = json.loads((ROOT / "forms/results.json").read_text())["form_vectors"]
    global_op, incidence, paths, values, cardinality = (Counter() for _ in range(5))
    rows = {}
    for name, native in sorted(corpus()):
        wire = F.encode(native, file=True)
        if name in drawing:
            assert wire.hex() == drawing[name]["native_file_hex"], name
        doc = F.decode(wire)
        result = Counter(op[0] for c in doc for op in walk(c.ops))
        rows[name] = dict(result.most_common())
        global_op.update(result)
        incidence.update(result.keys())
    for name, v in sorted(forms.items()):
        doc = F.decode(bytes.fromhex(v["flat_SCRIBE"]))
        chunk = next(c for c in doc if c.type == "F")
        fields = chunk.values
        names = v["content_paths"]
        assert len(fields) == len(names), (name, len(fields), len(names))
        for path, field in zip(names, fields):
            paths[path] += 1
            values[str(field)] += 1
        cardinality[len(fields)] += 1
    result = {"scope": "stock native chunks in fictional drawing suite plus legacy T/F positional values; "
                      "not measured usage telemetry, not keyed-slot occupancy, no allocation proposed",
              "scene_count": len(rows), "form_count": len(forms), "per_scene_operation_count": rows,
              "op_count": dict(global_op.most_common()), "scene_incidence": dict(incidence.most_common()),
              "positional_field_paths": dict(paths.most_common()), "fictional_field_values": dict(values.most_common()),
              "form_field_count_distribution": dict(cardinality.most_common())}
    out = json.dumps(result, indent=2) + "\n"
    if args.write:
        (ROOT / "census.json").write_text(out)
    else:
        assert json.loads((ROOT / "census.json").read_text()) == json.loads(out)
        print(f"{len(rows)} drawing scenes, {len(forms)} forms: census matches checked-in answers.")


if __name__ == "__main__":
    main()
