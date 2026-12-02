#!/usr/bin/env bash
set -eu
lib="${P6_SUITE:-/tmp/p6-suite}/usr/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$lib:$lib/blas:$lib/lapack:${LD_LIBRARY_PATH:-}"
export P6_BUILD="${P6_BUILD:-/tmp/p6-final}"
for rep in 1 2 3; do
    for d in gcd aes; do
        SCAN_THREADS=4 taskset -c 32-35 bash phase6/src/run.sh chol "$d" "$rep"
    done
done
