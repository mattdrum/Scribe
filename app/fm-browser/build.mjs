// Build the same transmit and receive modem used by the native app. Zig supplies a WASI C++ sysroot.
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("../../", import.meta.url));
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
    // One modem per worker. Cap linear memory including stack and heap at 8 MiB.
    "-Wl,--max-memory=8388608",
    "-Wl,--strip-all",
    ...[
      "scribe_fm_modem_new",
      "scribe_fm_modem_free",
      "scribe_fm_rx", "scribe_fm_tx", "scribe_fm_free_samples", "scribe_fm_listen_events",
      "malloc",
      "free",
    ].map((n) => "-Wl,--export=" + n),
    "-o",
    "app/web/radio/fm.wasm",
  ],
  { cwd: root, stdio: "inherit" },
);

if (process.argv.includes("--modem-only")) process.exit(0);

const manifest = "app/fm-browser/Cargo.toml";
execFileSync("cargo", ["build", "--locked", "--manifest-path", manifest, "--target", "wasm32-unknown-unknown", "--release"], {cwd: root, stdio: "inherit"});
execFileSync("wasm-bindgen", ["--target", "web", "--no-typescript", "--out-dir", "app/web/radio",
  "app/fm-browser/target/wasm32-unknown-unknown/release/bulletin.wasm"], {cwd: root, stdio: "inherit"});
