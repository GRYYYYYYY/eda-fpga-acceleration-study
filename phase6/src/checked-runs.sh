#!/usr/bin/env bash
set -eu
export P6_BUILD="${P6_BUILD:-/tmp/p6-checked}" SCAN_THREADS=4
lib="${P6_SUITE:-/tmp/p6-suite}/usr/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$lib:$lib/blas:$lib/lapack:${LD_LIBRARY_PATH:-}"
for r in 1 2 3;do for d in gcd aes;do
 taskset -c 28-31 bash phase6/src/run.sh checked "$d" "finala-$r"
done;done
