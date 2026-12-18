//! Test-only transport for the two reviewed Python reference summaries.
use std::io::{self, Read};
use std::path::Path;
use std::process::{Command, Stdio};

// The admission cases allow 32 x 512 bytes. Hex consumes up to 32 KiB,
// leaving another 32 KiB for the two policy summaries and JSON structure.
const MAX_BYTES: usize = 64 * 1024;

pub(super) fn read_summary(reader: impl Read) -> io::Result<Vec<u8>> {
    // A file size rlimit does not apply to a pipe. Probe one extra byte so
    // an oversized result cannot pass by ending a valid JSON value at the cap.
    let mut bytes = Vec::new();
    reader
        .take(u64::try_from(MAX_BYTES + 1).unwrap())
        .read_to_end(&mut bytes)?;
    if bytes.len() > MAX_BYTES {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "reference summary exceeds 64 KiB",
        ));
    }
    Ok(bytes)
}

pub(super) fn run(script: &str, args: &[&str]) -> Vec<u8> {
    let python = std::env::var_os("SCRIBE_PYTHON").unwrap_or_else(|| "python3".into());
    let directory = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../conformance/security");
    let mut child = Command::new(python)
        .arg(directory.join(script))
        .args(args)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .expect("start reviewed reference");
    let result = read_summary(child.stdout.take().expect("piped reference output"));
    if result.is_err() {
        // The writer may still be running or may have exited on pipe close.
        let _ = child.kill();
    }
    let status = child.wait().expect("reap reviewed reference");
    let bytes = result.expect("read bounded reference summary");
    assert!(status.success(), "reviewed reference failed");
    bytes
}
