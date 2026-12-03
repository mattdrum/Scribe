// Build the same receiver used by the native app. Zig supplies a WASI C++ sysroot.
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("../", import.meta.url));
execFileSync(
  process.env.ZIG || "zig",
  [
    "c++",
    "-target",
    "wasm32-wasi",
    "-mexec-model=reactor",
    "-std=c++17",
    "-O2",
    "-DNDEBUG",
    "-fno-exceptions",
    "-Iapp/fm/vendor/rattlegram",
    "app/fm/cpp/modem_api.cc",
    "-Wl,-z,stack-size=1048576",
    "-Wl,--strip-all",
    ...[
      "scribe_fm_modem_new",
      "scribe_fm_modem_free",
      "scribe_fm_rx",
      "malloc",
      "free",
    ].map((n) => "-Wl,--export=" + n),
    "-o",
    "web/dist/pkg/fm.wasm",
  ],
  { cwd: root, stdio: "inherit" },
);
