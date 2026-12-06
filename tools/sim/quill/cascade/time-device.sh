#!/bin/sh
set -eu
platform=${1:?supply a platform label}
out=${2:-"$HOME/hf250-bench/$platform"}
mkdir -p "$out"
export OPENBLAS_NUM_THREADS=1
{
    git rev-parse HEAD
    uname -a
    python3 -c 'import sys,numpy,scipy,numba; print(sys.version, numpy.__version__, scipy.__version__, numba.__version__)'
} > "$out/system.txt"
script=tools/sim/quill/cascade/cost.py
python3 "$script" prepare "$out/iq" --platform "$platform"
for run in 1 2 3; do
    for action in first predicted idle idle-grant; do
        /usr/bin/time -v -o "$out/$run-peer-$action.time" python3 tools/sim/quill/cascade/peer_benchmark.py \
            "$action" --platform "$platform" > "$out/$run-peer-$action.csv"
    done
    for policy in stock marker dd cascade; do
        /usr/bin/time -v -o "$out/$run-$policy.time" python3 "$script" python "$out/iq" \
            --platform "$platform" --policy "$policy" > "$out/$run-$policy.csv"
    done
done
