"""Run from the repo root with PYTHONPATH=scribe python research/shared-board/serve.py."""
import json
import sys
import subprocess
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from writer import build, joins, scenario, study_bundle

HERE = Path(__file__).resolve().parent
HOST = "127.0.0.1"
def clock_domain():
    # Python's monotonic clock is shared by processes on this desk. Its
    # boot identity lets us resume the same leases when the server restarts.
    if sys.platform.startswith("linux"):
        boot_id = Path("/proc/sys/kernel/random/boot_id")
        try:
            return str(uuid.UUID(boot_id.read_text().strip()))
        except (OSError, ValueError):
            pass
    if sys.platform == "darwin":
        try:
            value = subprocess.check_output(["sysctl", "-n", "kern.bootsessionuuid"], text=True)
            return str(uuid.UUID(value.strip()))
        except (OSError, ValueError, subprocess.CalledProcessError):
            pass
    return uuid.uuid4().hex


CLOCK_ID = clock_domain()
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8797
STATIC = {"": ("index.html", "text/html"), "index.html": ("index.html", "text/html"),
          "board.css": ("board.css", "text/css"), "relations.json": ("relations.json", "application/json"),
          "ops.json": ("ops.json", "application/json")}
for name in ("ui.mjs", "model.mjs", "session.mjs", "core.mjs"):
    STATIC[name] = (name, "text/javascript")
for name in ("document-session.mjs", "editor-model.mjs", "pages.mjs", "form-record.mjs", "receive-input.mjs",
             "scribe_core.wasm"):
    STATIC[name] = (HERE.parents[1] / "app/web" / name,
                    "application/wasm" if name.endswith("wasm") else "text/javascript")


class LocalBoard(BaseHTTPRequestHandler):
    def send_data(self, data, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.lstrip("/")
        if path == "samples":
            self.send_data(json.dumps({"clockId": CLOCK_ID, "monotonicMs": time.monotonic_ns() // 1_000_000,
                                       "p2p": scenario(False), "net": scenario(True), "bundle":study_bundle(),
                                       "joins": {"net": joins(True), "p2p": joins(False)}}).encode(), "application/json")
        elif path in STATIC:
            file, typ = STATIC[path]
            self.send_data((HERE / file).read_bytes(), typ)
        else:
            self.send_error(404)

    def do_POST(self):
        origin = f"http://{HOST}:{PORT}"
        if self.path != "/write" or self.headers.get("Origin") != origin or self.headers.get("Host") != f"{HOST}:{PORT}":
            return self.send_error(403)
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 65536:
                return self.send_error(413)
            result = build(json.loads(self.rfile.read(length)))
            self.send_data(json.dumps(result).encode(), "application/json")
        except (ValueError, TypeError, KeyError, IndexError, AssertionError, OverflowError):
            self.send_error(400, "Invalid board object or profile limit exceeded")


if __name__ == "__main__":
    print(f"Local board replay at http://{HOST}:{PORT}", flush=True)
    ThreadingHTTPServer((HOST, PORT), LocalBoard).serve_forever()
