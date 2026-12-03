fn main() {
    let host = std::env::var("HOST").unwrap_or_default();
    let target = std::env::var("TARGET").unwrap_or_default();
    let mut build = cc::Build::new();
    build
        .cpp(true)
        .std("c++17")
        .file("cpp/modem_api.cc")
        .include("vendor/rattlegram")
        .define("NDEBUG", None)
        .flag_if_supported("-O2")
        .flag_if_supported("/O2")
        .flag_if_supported("-Wno-unused-parameter")
        .flag_if_supported("-Wno-unused-function")
        .flag_if_supported("-Wno-unused-variable")
        .flag_if_supported("-Wno-implicit-fallthrough")
        .flag_if_supported("-Wno-reorder");
    // Host clang invoked as `c++` with `--target=` misses the libstdc++ headers.
    // The Android NDK clang (a cross build) has its own sysroot and must be left alone.
    if host == target && host.contains("linux") {
        build.compiler("g++");
    }
    build.compile("scribe_fm_modem");
    if host == target && host.contains("linux") {
        if let Ok(out) = std::process::Command::new("g++").arg("-print-file-name=libstdc++.so").output() {
            let path = String::from_utf8_lossy(&out.stdout);
            if let Some(dir) = std::path::Path::new(path.trim()).parent() {
                println!("cargo:rustc-link-search=native={}", dir.display());
            }
        }
    }

    println!("cargo:rerun-if-changed=cpp/modem_api.cc");
    println!("cargo:rerun-if-changed=vendor/rattlegram");
    println!("cargo:rerun-if-changed=harness/rg.cpp");

    // The harness is a host test tool. The Windows app build has no g++ on PATH,
    // and it does not run these tests.
    if host == target && !host.contains("windows") {
        let bin = build_harness();
        println!("cargo:rustc-env=RG_HARNESS={}", bin.display());
    } else {
        println!("cargo:rustc-env=RG_HARNESS=");
    }
}

fn build_harness() -> std::path::PathBuf {
    let cxx = ["g++", "clang++", "c++"]
        .iter()
        .find(|c| std::process::Command::new(c).arg("--version").output().is_ok())
        .copied()
        .expect("a C++ compiler for the Rattlegram harness");
    let out_dir = std::path::PathBuf::from(std::env::var("OUT_DIR").unwrap());
    let bin = out_dir.join(if cfg!(windows) { "rg-harness.exe" } else { "rg-harness" });
    let out = std::process::Command::new(cxx)
        .args(["-O2", "-std=c++17", "-DNDEBUG", "-o"])
        .arg(&bin)
        .arg("harness/rg.cpp")
        .arg("-Ivendor/rattlegram")
        .output()
        .expect("run the C++ compiler");
    if !out.status.success() {
        panic!(
            "rg-harness failed to compile:\n{}{}",
            String::from_utf8_lossy(&out.stdout),
            String::from_utf8_lossy(&out.stderr)
        );
    }
    bin
}
