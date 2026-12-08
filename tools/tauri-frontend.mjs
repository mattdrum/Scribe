// beforeBuildCommand for app/src-tauri: build the website editor (web/dist) so the
// desktop, Android and iOS apps embed the same built editor the site ships.
// Locates the repo from this file, so the hook's working directory does not matter.
// Installs the pinned wasm-bindgen CLI 0.2.100 (checksum-verified) when it is missing.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { delimiter, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const VER = "0.2.100";
const assets = {
  "linux-x64": ["x86_64-unknown-linux-musl", "63d6a38deb65bd7023c02bdf382ab66b0d2c0241c8582fd3413b5a808b8aeb5b"],
  "darwin-arm64": ["aarch64-apple-darwin", "69f25cb910de7e19777b3f93347f5e62a64c8f81709b41ba7242d00a9543573c"],
  "darwin-x64": ["x86_64-apple-darwin", "72289c54f63d2a2723aacfb38e7b22044d6aebc849ddee40172cda0e74be4107"],
  "win32-x64": ["x86_64-pc-windows-msvc", "54a3fb947464388a468ade86d65ffa334d6d2c74b7982723b34ecf6ec8c213d8"],
};

function run(cmd, args, env = process.env) {
  const r = spawnSync(cmd, args, { stdio: "inherit", cwd: root, env });
  if (r.error || r.status !== 0) {
    console.error(`${cmd} ${args.join(" ")} failed${r.error ? ": " + r.error.message : ""}`);
    process.exit(r.status ?? 1);
  }
}

let env = { ...process.env };
const probe = spawnSync("wasm-bindgen", ["--version"], { encoding: "utf8" });
if (probe.status !== 0) {
  const key = `${process.platform}-${process.arch}`;
  const asset = assets[key];
  if (!asset) { console.error(`No pinned wasm-bindgen CLI for ${key}`); process.exit(1); }
  const dir = mkdtempSync(join(tmpdir(), "scribe-bindgen-"));
  const tgz = join(dir, "bindgen.tgz");
  const url = `https://github.com/wasm-bindgen/wasm-bindgen/releases/download/${VER}/wasm-bindgen-${VER}-${asset[0]}.tar.gz`;
  run("curl", ["--fail", "--location", "--retry", "3", "--silent", "--show-error", "-o", tgz, url]);
  const sha = createHash("sha256").update(readFileSync(tgz)).digest("hex");
  if (sha !== asset[1]) { console.error(`wasm-bindgen download checksum mismatch: ${sha}`); process.exit(1); }
  run("tar", ["-xzf", tgz, "-C", dir, "--strip-components=1"]);
  // Windows names it "Path"; reuse whatever key exists so PATH is not replaced.
  const pathKey = Object.keys(env).find(k => k.toUpperCase() === "PATH") || "PATH";
  env[pathKey] = dir + delimiter + (env[pathKey] || "");
} else if (!probe.stdout.includes(VER)) {
  console.warn(`wasm-bindgen ${probe.stdout.trim()} found; the site build pins ${VER}`);
}

const targets = spawnSync("rustup", ["target", "list", "--installed"], { encoding: "utf8" });
if (targets.status === 0 && !targets.stdout.includes("wasm32-unknown-unknown")) {
  run("rustup", ["target", "add", "wasm32-unknown-unknown"]);
}

run(process.execPath, [join(root, "web", "build.mjs"), "--skip-test"], env);
