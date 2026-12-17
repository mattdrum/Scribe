#!/usr/bin/env bash
# Linux CI. Build first so the limits below apply only to the test and its
# reference subprocess. Never upload test output, inputs or core dumps.
set -euo pipefail
cd "$(dirname "$0")/.."
runner="$(cargo test --manifest-path app/core/Cargo.toml --locked --test conformance_vectors \
    --no-run --message-format=json | jq -r 'select(.profile.test and .target.name == "conformance_vectors" and .executable) | .executable')"
test -x "$runner"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if ! timeout --kill-after=2s 30s prlimit --as=1073741824 --cpu=20 --core=0 --fsize=1048576 \
    "$runner" --exact reviewed_python_rust_outcomes --test-threads=1 --quiet; then
    echo "Reviewed parity check failed or exceeded a resource limit. Follow the controlled reporting process." >&2
    exit 1
fi
