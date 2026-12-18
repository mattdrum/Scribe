"""Linux resource measurements on six fixed, fictional conformance drawings."""

import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]
CASES = ("chart", "diagram", "map", "qsl", "schematic", "tree3d_anim")
FILE_LIMIT = 1024 * 1024


def reference(source, output):
    sys.path.insert(0, str(ROOT / "scribe"))
    from scribe.format import decode
    from scribe.render import render_png

    doc = decode(source.read_bytes(), policy="reject")
    info = {}
    render_png(doc, str(output), info=info)
    if (
        doc.undecodable
        or doc.warnings
        or info["incomplete"]
        or info["warnings"]
        or info["notices"]
    ):
        sys.exit(1)


def rasterize(source, output):
    import cairosvg

    cairosvg.svg2png(bytestring=source.read_bytes(), write_to=str(output))


def run(stage, command, output):
    # GNU timeout covers the process group. Each run gets fresh CPU, address
    # space and output limits. Only sizes and timings leave this directory.
    args = [
        "timeout",
        "--kill-after=2s",
        "30s",
        "prlimit",
        "--as=1073741824",
        "--cpu=20",
        "--core=0",
        f"--fsize={FILE_LIMIT}",
        "--",
        *command,
    ]
    env = dict(
        os.environ,
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        PYTHONDONTWRITEBYTECODE="1",
    )
    redirects = [
        (os.POSIX_SPAWN_OPEN, fd, os.devnull, os.O_RDWR, 0) for fd in (0, 1, 2)
    ]
    start = monotonic()
    pid = os.posix_spawnp("timeout", list(map(str, args)), env, file_actions=redirects)
    _, status, usage = os.wait4(pid, 0)
    elapsed = monotonic() - start
    if status or not output.exists() or not 0 < output.stat().st_size <= FILE_LIMIT:
        sys.exit(
            f"{stage} failed or exceeded a resource limit. Follow the controlled reporting process."
        )
    print(f"{stage} {output.stat().st_size} {usage.ru_maxrss} {elapsed:.3f}")


def dimensions(path):
    with path.open("rb") as stream:
        header = stream.read(24)
    if len(header) != 24 or header[:16] != b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR":
        sys.exit("Missing reviewed PNG header")
    if not all(int.from_bytes(header[i : i + 4], "big") for i in (16, 20)):
        sys.exit("Empty reviewed PNG")
    return header[16:24]


def measure():
    target = Path(os.environ.get("CARGO_TARGET_DIR", ROOT / "app/core/target"))
    cli = target / "debug/examples/render_cli"
    if not cli.is_file():
        sys.exit("Build the debug render_cli example before running the check.")
    print("case stage output_bytes peak_rss_KiB elapsed_seconds")
    for name in CASES:
        source = ROOT / f"conformance/valid/{name}.sbrd"
        if not 0 < source.stat().st_size <= 1024:
            sys.exit("Review the changed conformance case before measuring it.")
        expected = dimensions(source.with_suffix(".png"))
        with TemporaryDirectory() as directory:
            svg, native, python = (
                Path(directory) / f for f in ("core.svg", "native.png", "reference.png")
            )
            run(f"{name} Rust", [cli, source, svg], svg)
            run(
                f"{name} CairoSVG",
                [sys.executable, __file__, "svg", name, directory],
                native,
            )
            run(
                f"{name} Python",
                [sys.executable, __file__, "reference", name, directory],
                python,
            )
            if dimensions(native) != expected or dimensions(python) != expected:
                sys.exit(f"{name} dimensions differ from the reviewed drawing")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        measure()
    elif len(sys.argv) == 4 and sys.argv[2] in CASES:
        directory = Path(sys.argv[3])
        if sys.argv[1] == "svg":
            rasterize(directory / "core.svg", directory / "native.png")
        elif sys.argv[1] == "reference":
            reference(
                ROOT / f"conformance/valid/{sys.argv[2]}.sbrd",
                directory / "reference.png",
            )
        else:
            sys.exit("Unknown render stage")
    else:
        sys.exit("Run without arguments to measure the reviewed drawings.")
