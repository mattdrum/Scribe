#!/usr/bin/env bash
# Linux CI. Build first so the limits below apply only to each test and its
# reference subprocess. Never upload test output, inputs or core dumps.
set -euo pipefail
cd "$(dirname "$0")/.."
targets="$(cargo test --manifest-path app/core/Cargo.toml --locked --lib --test conformance_vectors \
    --no-run --message-format=json | jq -c 'select(.profile.test and .executable) | {name: .target.name, path: .executable}')"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
run_reviewed_check() {
    local runner
    runner="$(jq -er --arg name "$1" 'select(.name == $name) | .path' <<<"$targets")"
    test -x "$runner"
    # The Rust harness exits successfully on an empty filter too.
    "$runner" --list --exact "$2" | grep -Fx "$2: test" >/dev/null
    if ! timeout --kill-after=2s 30s prlimit --as=1073741824 --cpu=20 --core=0 --fsize=1048576 \
        "$runner" --exact "$2" --test-threads=1 --quiet; then
        echo "Reviewed parity check failed or exceeded a resource limit. Follow the controlled reporting process." >&2
        exit 1
    fi
}
run_reviewed_check conformance_vectors reviewed_python_rust_outcomes
run_reviewed_check scribe_core fuel::tests::reviewed_table_budget_outcomes
