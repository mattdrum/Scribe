"""Package the repository's QUILL receiver and integrity-pinned offline Python runtime."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TARGET = ROOT / "app/web/radio/quill-hf/runtime"

# These are the actual imports of quill.modem.ssb, including the originals
# shared with the file modem. Keep research data and plots out of the bundle.
MODULES = {
    "quill": "ldpc sim sim_fast",
    "quill/modem": "__init__ capture lanes phy ssb station",
    "quill/real": "quill_rx quill_phy sim_real",
    "quill/research/channel": "flutter heartbeat_rx lane_bank long_eq run watterson",
    "quill/research/drift": "crc_drift drift_sweep framing joint_frame",
    "quill/research/bandwidth": "measure",
    "quill/research/net": "discovery net_sim no_net transport",
}


def bundle():
    TARGET.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((HERE / "runtime.json").read_text())
    def asset(item):
        name, digest = item
        path = TARGET / name
        if path.is_file() and sha256(path.read_bytes()).hexdigest() == digest:
            return
        url = f"https://cdn.jsdelivr.net/pyodide/v{manifest['version']}/full/{name}"
        with tempfile.NamedTemporaryFile(dir=TARGET, delete=False) as out:
            tmp = Path(out.name)
        try:
            with urlopen(url, timeout=90) as response, tmp.open("wb") as out:
                shutil.copyfileobj(response, out)
            if sha256(tmp.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Unexpected SHA-256 for {name}")
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)

    with ThreadPoolExecutor(4) as threads:
        list(threads.map(asset, manifest["files"].items()))
    archive = TARGET / "quill.zip"
    sources = {f"{directory}/{name}.py": ROOT / directory / f"{name}.py"
               for directory, names in MODULES.items() for name in names.split()}
    sources["numba.py"] = HERE / "numba.py"
    with tempfile.NamedTemporaryFile(dir=TARGET, delete=False) as out:
        tmp = Path(out.name)
    try:
        with ZipFile(tmp, "w") as package:
            for name, source in sorted(sources.items()):
                package.writestr(ZipInfo(name), source.read_bytes(), compress_type=ZIP_DEFLATED)
        tmp.replace(archive)
        (TARGET / "status.json").write_text(json.dumps({
            "runtime": manifest["version"], "source": sha256(archive.read_bytes()).hexdigest(),
        }) + "\n")
    finally:
        tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    bundle()
