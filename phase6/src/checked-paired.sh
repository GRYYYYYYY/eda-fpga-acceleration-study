#!/usr/bin/env bash
set -eu
export P6_BUILD="${P6_BUILD:-/tmp/p6-checked}" SCAN_THREADS=4 P6_STEPS=10
lib="${P6_SUITE:-/tmp/p6-suite}/usr/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$lib:$lib/blas:$lib/lapack:${LD_LIBRARY_PATH:-}"
for rep in 1 2 3;do for d in gcd aes;do
 taskset -c 72-75 bash phase6/src/run.sh checked "$d" "paired$rep"
 taskset -c 72-75 bash phase6/src/run.sh indexed "$d" "checkedpair$rep"
done;done
